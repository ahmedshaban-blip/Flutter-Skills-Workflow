#!/usr/bin/env python3
"""fp - drive a running Flutter app through marionette at the lowest token cost.

The transport is LeanCode's `marionette` CLI (dart pub global activate
marionette_cli). This wrapper adds what an agent needs to spend few tokens:
stable refs instead of keys and bounds, one line per control with its label
folded in, and a delta instead of the whole screen after every action.

  fp use http://127.0.0.1:8181/AbC=/     remember the app (or: fp use -i iphone)
  fp snap                                 the screen, numbered
  fp tap #3                               act on a ref, get only what changed

Exit codes: 0 ok, 1 app or connection failure, 2 usage or bad ref.
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time

VERSION = "0.3.0"
DEFAULT_TIMEOUT = int(os.environ.get("FP_TIMEOUT", "40"))
MAX_TEXT = 60
MAX_ERROR = 200
MAX_FIND = 20
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOT_PACKAGE = os.path.join(APP_DIR, "packages", "pilot_flutter")


def pilot_package():
    """The pilot_flutter folder: in the repo, or copied into the installed skill."""
    for cand in (PILOT_PACKAGE,
                 os.path.join(os.path.dirname(APP_DIR), "packages", "pilot_flutter")):
        if os.path.isdir(os.path.join(cand, "lib")):
            return cand
    return PILOT_PACKAGE

# Widget types whose whole content is a glyph or nothing: no use to an agent.
ICON_TYPES = {
    "RichText", "Text", "Icon", "Image", "ImageIcon", "SvgPicture",
    "CustomPaint", "RawImage", "Placeholder", "ExcludeSemantics",
}

GLOBAL = ("uri", "i", "instance", "target", "timeout")


class Fail(Exception):
    def __init__(self, msg, code=1):
        Exception.__init__(self, msg)
        self.msg = msg
        self.code = code


def die(msg, code=2):
    raise Fail(msg, code)


# ---------------------------------------------------------------- state file

def state_path():
    p = os.environ.get("FP_STATE")
    if p:
        return os.path.abspath(os.path.expanduser(p))
    return os.path.join(os.path.expanduser("~"), ".flutter-pilot", "state.json")


def load_state():
    try:
        with open(state_path(), encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict):
            st.setdefault("targets", {})
            return st
    except (OSError, ValueError):
        pass
    return {"target": None, "targets": {}}


def save_state(st):
    p = state_path()
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False)
        os.replace(tmp, p)
    except OSError as e:
        die("cannot write state file %s: %s" % (p, e))


def session(st, tkey, create=False):
    if create:
        return st["targets"].setdefault(
            tkey, {"seq": 0, "els": [], "ts": 0, "last": "", "declared": 0})
    return st["targets"].get(tkey) or {"seq": 0, "els": [], "ts": 0, "last": ""}


# --------------------------------------------------------------------- args

class Args:
    """Tiny flag parser: the flags an agent types stay a single short line."""

    def __init__(self, argv, valued=(), boolean=(), multi=()):
        self.pos = []
        self.val = {}
        self.flag = set()
        self.multi = {}
        valued = tuple(valued) + GLOBAL
        i = 0
        while i < len(argv):
            a = argv[i]
            if a == "--":
                self.pos.extend(argv[i + 1:])
                break
            if a.startswith("-") and a != "-":
                name = a.lstrip("-")
                inline = None
                if "=" in name:
                    name, inline = name.split("=", 1)
                if name in boolean:
                    if inline is not None:
                        die("--%s takes no value" % name, 2)
                    self.flag.add(name)
                elif name in valued:
                    if inline is None:
                        i += 1
                        if i >= len(argv):
                            die("--%s needs a value" % name, 2)
                        inline = argv[i]
                    if name in multi:
                        self.multi.setdefault(name, []).append(inline)
                    else:
                        self.val[name] = inline
                else:
                    die("unknown flag %s (fp --help)" % a, 2)
            else:
                self.pos.append(a)
            i += 1

    def has(self, name):
        return name in self.flag

    def get(self, name, default=None):
        return self.val.get(name, default)

    def many(self, name):
        return self.multi.get(name, [])


def target_args(st, args):
    """Resolve the app to talk to: flag > env > saved target."""
    if args.get("uri"):
        return ["--uri", args.get("uri")], "uri:" + args.get("uri")
    if args.get("i") or args.get("instance"):
        name = args.get("i") or args.get("instance")
        return ["-i", name], "i:" + name
    if args.get("target"):
        return _target_from_value(args.get("target"))
    env = os.environ.get("FP_TARGET") or os.environ.get("MARIONETTE_TARGET")
    if env:
        return _target_from_value(env)
    saved = st.get("target")
    if isinstance(saved, dict) and saved.get("value"):
        return _target_from_value(saved["value"])
    die("no app selected. Run: fp use <vm-service-uri>   (or: fp use -i <instance>)", 2)


def _target_from_value(value):
    value = value.strip()
    if "://" in value or value.startswith("127.") or value.startswith("localhost"):
        return ["--uri", value], "uri:" + value
    return ["-i", value], "i:" + value


def timeout_of(args):
    raw = args.get("timeout")
    if raw is None:
        return DEFAULT_TIMEOUT
    try:
        return max(1, int(raw))
    except ValueError:
        die("--timeout must be a whole number of seconds", 2)


# ---------------------------------------------------------------- marionette

def marionette_argv(argv):
    """The marionette command line, Windows batch shims included."""
    binary = os.environ.get("FP_MARIONETTE", "marionette")
    found = shutil.which(binary) or binary
    if os.name == "nt" and found.lower().endswith((".bat", ".cmd")):
        return [os.environ.get("COMSPEC", "cmd.exe"), "/c", found] + list(argv)
    return [found] + list(argv)


# A tap that lands while a route is still animating can come back as a failed
# extension. That is worth one retry; a missing element is not.
RETRY_ON = re.compile(r"Extension .* failed|timed out|not hittable|hit test|Bad state", re.I)
RETRIES = [0]


def run_marionette(argv, timeout):
    code, out, err = run_marionette_once(argv, timeout)
    if code != 0 and RETRY_ON.search(err or out):
        time.sleep(0.3)
        code2, out2, err2 = run_marionette_once(argv, timeout)
        if code2 == 0:
            RETRIES[0] += 1
            return code2, out2, err2
    return code, out, err


def run_marionette_once(argv, timeout):
    cmd = marionette_argv(argv)
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout)
    except FileNotFoundError:
        die("marionette CLI not found. Install it: dart pub global activate marionette_cli"
            "  (or set FP_MARIONETTE)")
    except subprocess.TimeoutExpired:
        die("marionette timed out after %ss. Is the app paused at a breakpoint?" % timeout)
    except OSError as e:
        die("cannot run marionette: %s" % e)
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    return p.returncode, out, err


def condense(text, limit=MAX_ERROR):
    t = " ".join(text.split())
    return t[:limit] + ("..." if len(t) > limit else "")


def first_error(err, out=""):
    for line in err.splitlines():
        s = line.strip()
        if s:
            return condense(re.sub(r"^Error:\s*", "", s))
    return condense(out) or "marionette failed with no message"


def fetch_listing(targs, timeout, scopes=()):
    argv = list(targs) + ["--timeout", str(timeout), "get-interactive-elements",
                          "--compaction=compact"]
    for s in scopes:
        argv += ["--ancestor-keys", s]
    code, out, err = run_marionette(argv, timeout)
    m = re.search(r"^Found (\d+) interactive element", out, re.M)
    if code != 0 or m is None:
        raise Fail(first_error(err, out), 1)
    return int(m.group(1)), parse_listing(out), notfront(out)


def notfront(out):
    m = re.search(r"not in front \(lifecycle: (\w+)\)", out)
    return m.group(1) if m else None


# ------------------------------------------------------------ listing parser

def unescape(s):
    if "\\" not in s:
        return s
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            if n == "n":
                out.append("\n")
                i += 2
                continue
            if n == "r":
                out.append("\r")
                i += 2
                continue
            if n == "\\":
                out.append("\\")
                i += 2
                continue
        out.append(c)
        i += 1
    return "".join(out)


FIELD_START = re.compile(r", [A-Za-z_][A-Za-z0-9_]*: ")


def next_field(line, pos):
    """Index of the ', ' that starts the next `name: value` field, or len(line).

    The formatter does not escape quotes inside values, so a value ends
    where a field actually begins, not at the first comma or quote.
    """
    m = FIELD_START.search(line, pos)
    return m.start() if m else len(line)


def parse_line(line):
    """Parse `Type: X, Key: "k", Text: "t", bounds: {...}` into a dict.

    Values are unescaped strings, or parsed JSON for objects and lists.
    """
    el = {}
    i, n = 0, len(line)
    while i < n:
        j = line.find(": ", i)
        if j <= i:
            break
        name = line[i:j].strip().lower()
        k = j + 2
        if k > n:
            break
        ch = line[k] if k < n else ""
        if ch == '"':
            m = k + 1
            while True:
                q = line.find('"', m)
                if q < 0:
                    q = n
                    break
                if q + 1 >= n or FIELD_START.match(line, q + 1):
                    break
                m = q + 1
            el[name] = unescape(line[k + 1:q])
            i = q + 1
        elif ch in "{[":
            close = "}" if ch == "{" else "]"
            depth = 0
            q = k
            instr = False
            esc = False
            while q < n:
                c = line[q]
                if instr:
                    if esc:
                        esc = False
                    elif c == "\\":
                        esc = True
                    elif c == '"':
                        instr = False
                elif c == '"':
                    instr = True
                elif c == ch:
                    depth += 1
                elif c == close:
                    depth -= 1
                    if depth == 0:
                        q += 1
                        break
                q += 1
            raw = line[k:q]
            try:
                el[name] = json.loads(raw)
            except ValueError:
                el[name] = raw
            i = q
        else:
            e = next_field(line, k)
            el[name] = line[k:e].strip()
            i = e
        if i < n and line.startswith(", ", i):
            i += 2
        elif i < n and line[i] == ",":
            i += 1
        else:
            break
    return el


def parse_listing(text):
    elements = []
    for line in text.splitlines():
        line = line.rstrip("\r")
        if line.startswith("Type: "):
            elements.append(normalize(parse_line(line)))
    return elements


def normalize(el):
    b = el.get("bounds")
    props = {k: v for k, v in el.items()
             if k not in ("type", "key", "identifier", "text", "bounds")}
    return {
        "t": el.get("type") or "",
        "key": el.get("key"),
        "id": el.get("identifier"),
        "text": el.get("text"),
        "b": b if isinstance(b, dict) else None,
        "p": props,
        "pair": None,
    }


# ---------------------------------------------------------------- compaction

def bounds_sig(b):
    if not b:
        return None
    try:
        return (int(round(float(b.get("x", 0)))), int(round(float(b.get("y", 0)))),
                int(round(float(b.get("width", 0)))), int(round(float(b.get("height", 0)))))
    except (TypeError, ValueError):
        return None


def is_glyph(text):
    """True for no text at all, icon-font private-use glyphs, and blanks."""
    if not text:
        return True
    for c in text:
        o = ord(c)
        if 0xE000 <= o <= 0xF8FF or o in (0x200B, 0x200C, 0x200D, 0xFEFF) or c.isspace():
            continue
        return False
    return True


def compact(elements):
    """Keep what an agent can act on or read; drop the rest.

    Drops: glyph-only text and icons, and interactive wrappers that sit in
    exactly the box of an element already kept (a GestureDetector inside a
    button reports the same bounds and adds nothing).
    """
    out = []
    seen = set()
    for e in elements:
        text = e.get("text") or ""
        strong = bool(e["key"] or e["id"] or not is_glyph(text))
        sig = bounds_sig(e["b"])
        if not strong:
            if e["t"] in ICON_TYPES:
                continue
            if sig is not None and sig in seen:
                continue
        if sig is not None:
            seen.add(sig)
        out.append(e)
    return out


def contains(outer, inner):
    if not outer or not inner:
        return False
    ox, oy, ow, oh = outer
    ix, iy, iw, ih = inner
    return (ix >= ox - 1 and iy >= oy - 1
            and ix + iw <= ox + ow + 1 and iy + ih <= oy + oh + 1)


def pair_labels(elements):
    """Fold a bare label line into the control that owns it.

    `#17 Radio key=radio_1` plus `#18 Text "One"` becomes one line. Only a
    text line with no key, identifier or text of its own can be a label, and
    only a control that has no text of its own absorbs one, so nothing that
    carried meaning disappears.
    """
    sigs = [bounds_sig(e["b"]) for e in elements]
    taken = {}
    used = set()
    for i, e in enumerate(elements):
        text = e.get("text") or ""
        if e["key"] or e["id"] or is_glyph(text):
            continue
        best = None
        for j, c in enumerate(elements):
            if j == i or c["t"] in ICON_TYPES or j in taken:
                continue
            if not is_glyph(c.get("text") or ""):
                continue
            box = sigs[j]
            if not contains(box, sigs[i]):
                continue
            area = box[2] * box[3]
            if best is None or area < best[0]:
                best = (area, j)
        if best is not None:
            taken[best[1]] = text
            used.add(i)
    # A label beside an identified control (a radio and its text are
    # siblings, not parent and child) is the same story: fold it in, but only
    # into a control that carries a key or an identifier, so a screen title
    # sitting next to a back button is never mistaken for its label.
    for i, e in enumerate(elements):
        if i in used:
            continue
        text = e.get("text") or ""
        if e["key"] or e["id"] or is_glyph(text):
            continue
        tb = sigs[i]
        if not tb:
            continue
        best = None
        for j, c in enumerate(elements):
            if j == i or c["t"] in ICON_TYPES or j in taken:
                continue
            if not (c["key"] or c["id"]) or not is_glyph(c.get("text") or ""):
                continue
            cb = sigs[j]
            if not cb:
                continue
            overlap = min(tb[1] + tb[3], cb[1] + cb[3]) - max(tb[1], cb[1])
            if overlap < 0.6 * tb[3]:
                continue
            gap = tb[0] - (cb[0] + cb[2])
            if gap < -1 or gap > max(16, 0.35 * cb[2]):
                continue
            if tb[2] > 3 * max(1, cb[2]):
                continue
            key = (max(0, gap), cb[2] * cb[3])
            if best is None or key < best[0]:
                best = (key, j)
        if best is not None:
            taken[best[1]] = text
            used.add(i)

    out = []
    for i, e in enumerate(elements):
        if i in used:
            continue
        if i in taken:
            e = dict(e, pair=taken[i])
        out.append(e)
    return out


# --------------------------------------------------------------------- refs

def ident_base(e):
    if e["key"]:
        return "k:%s:%s" % (e["t"], e["key"])
    if e["id"]:
        return "i:%s" % e["id"]
    text = e.get("text") or ""
    if not is_glyph(text):
        return "t:%s:%s" % (e["t"], text)
    sig = bounds_sig(e["b"])
    if sig:
        return "b:%s:%s" % (e["t"], ",".join(str(x) for x in sig))
    return "x:%s" % e["t"]


def state_sig(r):
    return json.dumps([r.get("text"), r.get("pair"), r.get("p", {}).get("label"),
                       r.get("p", {}).get("enabled"), r.get("p", {}).get("visible"),
                       r.get("p", {}).get("value"), r.get("p", {}).get("selected")],
                      sort_keys=True)


def build_rows(prev, elements):
    """Number the elements, reusing the numbers the previous snapshot gave."""
    prev_by = {r["ident"]: r for r in prev}
    counts = {}
    rows = []
    for e in elements:
        base = ident_base(e)
        n = counts.get(base, 0)
        counts[base] = n + 1
        ident = "%s|%d" % (base, n)
        old = prev_by.get(ident)
        rows.append({"ident": ident, "ref": old["ref"] if old else None,
                     "t": e["t"], "key": e["key"], "id": e["id"],
                     "text": e["text"], "pair": e.get("pair"), "b": e["b"], "p": e["p"]})
    return rows


def row_to_element(r):
    """The element a stored row came from, for merging a scoped snap back in."""
    return {"t": r.get("t") or "", "key": r.get("key"), "id": r.get("id"),
            "text": r.get("text"), "b": r.get("b"), "p": r.get("p") or {},
            "pair": r.get("pair")}


def apply_snapshot(st, tkey, declared, elements):
    s = session(st, tkey, create=True)
    prev = s.get("els") or []
    prev_by = {r["ident"]: r for r in prev}
    rows = build_rows(prev, elements)
    seq = s.get("seq", 0)
    for r in rows:
        if r["ref"] is None:
            seq += 1
            r["ref"] = seq
    now = {r["ident"] for r in rows}
    plus = [r for r in rows if r["ident"] not in prev_by]
    minus = [r for r in prev if r["ident"] not in now]
    # A row that only changed its words looks like one gone and one new.
    # Pair those when they sit in the same box, so the ref survives and the
    # change reads as one line instead of two.
    used = set()
    for p in list(plus):
        for m in minus:
            if m["ident"] in used:
                continue
            if m["t"] == p["t"] and m.get("key") == p.get("key") \
                    and bounds_sig(m["b"]) == bounds_sig(p["b"]):
                used.add(m["ident"])
                p["ref"] = m["ref"]
                p["ident"] = m["ident"]
                plus.remove(p)
                minus.remove(m)
                break
    tilde = [r for r in rows
             if r["ident"] in prev_by and state_sig(r) != state_sig(prev_by[r["ident"]])]
    annotate_changes(tilde, prev_by)
    s["seq"] = seq
    s["els"] = rows
    s["ts"] = time.time()
    s["declared"] = declared
    save_state(st)
    return rows, plus, minus, tilde


def annotate_changes(tilde, prev_by):
    """Remember the old text and state of a changed row, for a one-line diff."""
    for r in tilde:
        old = prev_by.get(r["ident"]) or {}
        r["_was"] = {"text": old.get("text"), "pair": old.get("pair"),
                     "p": old.get("p") or {}}


def diff_against(baseline, rows):
    """Compare two snapshots of rows, ignoring how they were reached."""
    old = {r["ident"]: r for r in baseline}
    new = {r["ident"] for r in rows}
    plus = [r for r in rows if r["ident"] not in old]
    minus = [r for r in baseline if r["ident"] not in new]
    tilde = [r for r in rows if r["ident"] in old
             and state_sig(r) != state_sig(old[r["ident"]])]
    annotate_changes(tilde, old)
    return plus, minus, tilde


# ------------------------------------------------------------------ display

def shorten(text):
    t = " ".join(text.split())
    return t if len(t) <= MAX_TEXT else t[:MAX_TEXT - 1] + "\u2026"


def row_text(r):
    text = r.get("text") or ""
    if is_glyph(text):
        text = r.get("pair") or ""
    return text


def fmt(r, want_bounds=False):
    parts = ["#%d" % r["ref"], r["t"] or "?"]
    if r.get("key"):
        parts.append("key=%s" % (r["key"] if " " not in r["key"] else '"%s"' % r["key"]))
    if r.get("id"):
        parts.append("id=%s" % (r["id"] if " " not in r["id"] else '"%s"' % r["id"]))
    text = row_text(r)
    if not is_glyph(text):
        parts.append('"%s"' % shorten(text))
    elif r.get("p", {}).get("label"):
        parts.append("lbl=%s" % shorten(str(r["p"]["label"])))
    p = r.get("p") or {}
    if str(p.get("enabled", "")).lower() == "false":
        parts.append("off")
    if str(p.get("visible", "")).lower() == "false":
        parts.append("out")
    if str(p.get("value", "")).lower() == "true" or str(p.get("selected", "")).lower() == "true":
        parts.append("on")
    if want_bounds and r.get("b"):
        s = bounds_sig(r["b"])
        if s:
            parts.append("@%d,%d,%dx%d" % s)
    return " ".join(parts)


def row_by_ref(s, ref):
    for r in s.get("els") or []:
        if r["ref"] == ref:
            return r
    have = len(s.get("els") or [])
    die("no ref #%d (last snap had %d refs); run: fp snap" % (ref, have))


def parse_ref(token, s):
    m = re.match(r"^#?(\d+)$", token.strip())
    if not m:
        return None
    return row_by_ref(s, int(m.group(1)))


def center(r):
    s = bounds_sig(r.get("b"))
    if not s:
        return None
    x, y, w, h = s
    return x + w // 2, y + h // 2


def selector_for(r, s, allow_coords=True):
    if r.get("key"):
        return ["--key", r["key"]]
    if r.get("id"):
        return ["--identifier", r["id"]]
    text = row_text(r)
    if not is_glyph(text):
        same = [x for x in s["els"] if row_text(x) == text]
        if len(same) == 1:
            return ["--text", text]
    if allow_coords:
        c = center(r)
        if c:
            return ["--x", str(c[0]), "--y", str(c[1])]
    return None


def typed_selector(r, s):
    sel = selector_for(r, s, allow_coords=False)
    if sel:
        return sel
    die("ref #%d has no key, identifier or unique text, so it cannot be typed into; "
        "tap it first, then: fp type --focused \"...\"" % r["ref"])


def print_rows(rows, header, want_bounds=False):
    sys.stdout.write(header + "\n")
    for r in rows:
        sys.stdout.write(fmt(r, want_bounds) + "\n")


def fmt_tilde(r, want_bounds=False):
    """A changed row prints only what changed; the ref already carries the rest."""
    was = r.get("_was")
    if not was or want_bounds:
        return fmt(r, want_bounds)
    old = old_text(was)
    new = row_text(r)
    parts = ["#%d" % r["ref"]]
    if new != old:
        parts.append('"%s"' % shorten(new) if not is_glyph(new) else "-")
    oldp, p = was.get("p") or {}, r.get("p") or {}
    for name, label in (("enabled", "off"), ("visible", "out"), ("value", "on"),
                        ("selected", "on")):
        if str(p.get(name, "")).lower() != str(oldp.get(name, "")).lower():
            parts.append(label)
    return " ".join(parts) if len(parts) > 1 else fmt(r, want_bounds)


def old_text(was):
    t = was.get("text") or ""
    return t if not is_glyph(t) else (was.get("pair") or "")


def print_delta(rows, plus, minus, tilde, want_bounds=False):
    changed = len(plus) + len(minus) + len(tilde)
    if changed == 0:
        sys.stdout.write("=\n")
        return
    if changed * 2 > max(6, len(rows)):
        print_rows(rows, "full %d" % len(rows), want_bounds)
        return
    for r in minus:
        sys.stdout.write("- " + fmt(r, want_bounds) + "\n")
    for r in plus:
        sys.stdout.write("+ " + fmt(r, want_bounds) + "\n")
    for r in tilde:
        sys.stdout.write("~ " + fmt_tilde(r, want_bounds) + "\n")


def snap_header(n, declared):
    return "snap %d" % n if declared == n else "snap %d/%d" % (n, declared)


# --------------------------------------------------------------- refreshing

def refresh(st, tkey, targs, timeout, pair=True, scopes=()):
    declared, elements, nf = fetch_listing(targs, timeout, scopes)
    kept = compact(elements)
    if pair:
        kept = pair_labels(kept)
    rows, plus, minus, tilde = apply_snapshot(st, tkey, declared, kept)
    if nf:
        sys.stdout.write("! app not in front (%s)\n" % nf)
    return rows, plus, minus, tilde, declared


# ------------------------------------------------------------------- plans

def unquote(text):
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return text


def explicit_selector(args):
    out = []
    if args.get("key"):
        out += ["--key", args.get("key")]
    if args.get("id"):
        out += ["--identifier", args.get("id")]
    if args.get("text"):
        out += ["--text", args.get("text")]
    if args.get("type"):
        out += ["--type", args.get("type")]
    if args.get("x") or args.get("y"):
        if not (args.get("x") and args.get("y")):
            die("--x and --y go together", 2)
        out += ["--x", args.get("x"), "--y", args.get("y")]
    return out


def selector_label(sel):
    """A short name for a selector, for the ok line."""
    for flag in ("--key", "--identifier", "--text", "--type"):
        if flag in sel:
            return sel[sel.index(flag) + 1]
    if "--x" in sel:
        return "x,y"
    return "sel"


def with_ancestors(args, out):
    for k in args.many("ancestor"):
        out += ["--ancestor-keys", k]
    return out


def ref_row(token, s, word):
    row = parse_ref(token, s)
    if row is None:
        die("%s needs a ref like #3, or a selector flag" % word, 2)
    return row


def plan_tap(args, s):
    sel = explicit_selector(args)
    if sel:
        row = ref_row(args.pos[0], s, "tap") if args.pos else None
        quiet = "#%d" % row["ref"] if row else selector_label(sel)
        return [["tap"] + with_ancestors(args, sel)], quiet, "tap " + quiet, None
    if not args.pos:
        die("tap needs a ref from the last snap (fp snap) or a selector flag", 2)
    row = ref_row(args.pos[0], s, "tap")
    sel = selector_for(row, s)
    if sel is None:
        die("ref #%d has no key, identifier, text or bounds; run: fp snap" % row["ref"], 2)
    quiet = "#%d" % row["ref"]
    # A point is not an identity: keep what the point hit, so replay can say
    # the layout moved instead of tapping whatever is there now.
    meta = None
    if sel[0] == "--x":
        meta = {"at": {"t": row["t"], "text": row_text(row) or None}}
    return [["tap"] + with_ancestors(args, sel)], quiet, "tap " + quiet, meta


def plan_type(args, s):
    pos = list(args.pos)
    text = args.get("input")
    ref = pos.pop(0) if pos and re.match(r"^#?\d+$", pos[0]) else None
    if text is None:
        text = unquote(" ".join(pos))
    if not text:
        die("type needs text: fp type #4 \"hello\"", 2)
    sel = explicit_selector(args)
    if args.has("focused"):
        step, quiet = ["--focused"], "focused"
    elif ref is not None:
        row = ref_row(ref, s, "type")
        step, quiet = typed_selector(row, s), "#%d" % row["ref"]
    elif sel:
        step, quiet = sel, selector_label(sel)
    else:
        die("type needs a ref (fp type #4 \"text\"), --focused, or a selector flag", 2)
    steps = [["enter-text"] + with_ancestors(args, step + ["--input", text])]
    if args.has("submit"):
        steps.append(["press-key", "--key", "enter"])
    return steps, quiet, "type " + quiet, None


def swipe_offsets(row, direction, distance):
    """The drag a swipe turns into, as absolute points, for recording."""
    box = bounds_sig(row.get("b"))
    c = center(row)
    if not box or not c:
        return None
    # marionette drags from the element's centre by exactly `distance`
    try:
        step = max(1, int(float(distance)))
    except (TypeError, ValueError):
        step = 200
    x, y = c
    if direction == "left":
        return {"from": [x, y], "to": [x - step, y]}
    if direction == "right":
        return {"from": [x, y], "to": [x + step, y]}
    if direction == "up":
        return {"from": [x, y], "to": [x, y - step]}
    return {"from": [x, y], "to": [x, y + step]}


def plan_swipe(args, s):
    if len(args.pos) == 2 and "," in args.pos[0] and "," in args.pos[1]:
        a = [x.strip() for x in args.pos[0].split(",")]
        b = [x.strip() for x in args.pos[1].split(",")]
        if len(a) != 2 or len(b) != 2:
            die("coordinates go as x,y  x,y", 2)
        meta = {"from": [float(a[0]), float(a[1])], "to": [float(b[0]), float(b[1])]}
        return ([["swipe", "--start-x", a[0], "--start-y", a[1],
                  "--end-x", b[0], "--end-y", b[1]]], "coords", "swipe coords", meta)
    if not args.pos:
        die("swipe needs a ref and a direction: fp swipe #5 up 300", 2)
    direction = args.get("direction")
    distance = args.get("distance")
    rest = list(args.pos)
    if len(rest) > 1 and rest[1] in ("left", "right", "up", "down"):
        direction = rest[1]
        if len(rest) > 2:
            distance = rest[2]
    if direction not in ("left", "right", "up", "down"):
        die("swipe direction must be left, right, up or down", 2)
    row = ref_row(rest[0], s, "swipe")
    sel = selector_for(row, s, allow_coords=False)
    d = distance or "300"
    meta = swipe_offsets(row, direction, d)
    if sel:
        out = ["swipe"] + sel + ["--direction", direction, "--distance", d]
    else:
        if not meta:
            die("ref #%d has no bounds; run: fp snap" % row["ref"], 2)
        out = ["swipe",
               "--start-x", fmt_num(meta["from"][0]), "--start-y", fmt_num(meta["from"][1]),
               "--end-x", fmt_num(meta["to"][0]), "--end-y", fmt_num(meta["to"][1])]
    if args.get("hold"):
        out += ["--hold-duration", args.get("hold")]
    quiet = "#%d" % row["ref"]
    return [with_ancestors(args, out)], quiet, "swipe " + quiet, meta


def plan_back(args, s):
    return [["press-back-button"]], "back", "back", None


def plan_key(args, s):
    name = args.get("key") or (args.pos[0] if args.pos else None)
    if not name:
        die("key needs a key name: fp key enter", 2)
    out = ["press-key", "--key", name]
    if args.get("modifiers"):
        out += ["--modifiers", args.get("modifiers")]
    return [out], "key " + name, "key " + name, None


PLANS = {
    "tap": plan_tap,
    "type": plan_type,
    "swipe": plan_swipe,
    "back": plan_back,
    "key": plan_key,
}

SPECS = {
    "tap": dict(valued=("key", "id", "text", "type", "x", "y", "ancestor"),
                boolean=("bounds", "verbose"), multi=("ancestor",)),
    "type": dict(valued=("key", "id", "text", "type", "input", "ancestor"),
                 boolean=("focused", "submit", "bounds", "verbose"),
                 multi=("ancestor",)),
    "swipe": dict(valued=("direction", "distance", "hold", "ancestor"),
                  boolean=("bounds", "verbose"), multi=("ancestor",)),
    "back": dict(boolean=("bounds", "verbose")),
    "key": dict(valued=("key", "modifiers"), boolean=("bounds", "verbose")),
    "snap": dict(valued=("scope",), boolean=("bounds",), multi=("scope",)),
}


def execute(steps, targs, timeout):
    """Run the marionette calls of one action; return the last message."""
    last = ""
    for step in steps:
        argv = list(targs) + ["--timeout", str(timeout)] + step
        code, out, err = run_marionette(argv, timeout)
        if code != 0 or not out.strip():
            raise Fail(first_error(err, out), 1)
        last = out.strip().splitlines()[0]
    return last


def ok_line(args, quiet, full, message):
    line = "ok " + (full if args.has("verbose") else quiet)
    if args.has("verbose") and message:
        line += " (" + condense(message) + ")"
    return line


def act(st, args, plan):
    targs, tkey = target_args(st, args)
    timeout = timeout_of(args)
    s = session(st, tkey, create=True)
    steps, quiet, full, meta = plan(args, s)
    before = RETRIES[0]
    message = execute(steps, targs, timeout)
    line = ok_line(args, quiet, full, message)
    if RETRIES[0] > before:
        line += " (retry)"
    s["last"] = line
    save_state(st)
    sys.stdout.write(line + "\n")
    try:
        rows, plus, minus, tilde, _ = refresh(st, tkey, targs, timeout)
    except Fail as f:
        sys.stdout.write("? " + f.msg + "\n")
        return 0
    print_delta(rows, plus, minus, tilde, args.has("bounds"))
    if st.get("recording"):
        record_step(st, steps, meta, plus, tilde, rows)
    return 0


# ----------------------------------------------------------------- commands

def cmd_snap(st, args):
    targs, tkey = target_args(st, args)
    timeout = timeout_of(args)
    if args.has("raw"):
        code, out, err = run_marionette(list(targs) + ["--timeout", str(timeout),
                                                      "get-interactive-elements",
                                                      "--compaction=compact"], timeout)
        if code != 0 or "Found " not in out:
            raise Fail(first_error(err, out), 1)
        sys.stdout.write(out)
        return 0
    declared, elements, nf = fetch_listing(targs, timeout, args.many("scope"))
    kept = compact(elements)
    if not args.has("no-pair"):
        kept = pair_labels(kept)
    scopes = args.many("scope")
    if scopes:
        # A scoped snap refreshes one subtree. The rows outside it are kept as
        # they were, so refs taken before the scoped snap still resolve and the
        # next action prints a delta instead of the whole screen again.
        s = session(st, tkey, create=True)
        prev = s.get("els") or []
        scoped = {ident_base(e) for e in kept}
        out_of_scope = [row_to_element(r) for r in prev
                        if r["ident"].rsplit("|", 1)[0] not in scoped]
        merged = out_of_scope + kept
        rows, _, _, _ = apply_snapshot(st, tkey, declared, merged)
        # apply_snapshot keeps the input order, so the scoped rows are the tail.
        rows = rows[len(out_of_scope):]
        if nf:
            sys.stdout.write("! app not in front (%s)\n" % nf)
        print_rows(rows, "%s scope=%s" % (snap_header(len(rows), declared),
                                          ",".join(scopes)), args.has("bounds"))
        return 0
    rows, _, _, _ = apply_snapshot(st, tkey, declared, kept)
    if nf:
        sys.stdout.write("! app not in front (%s)\n" % nf)
    print_rows(rows, snap_header(len(rows), declared), args.has("bounds"))
    return 0


def cmd_find(st, args):
    targs, tkey = target_args(st, args)
    timeout = timeout_of(args)
    if not args.pos:
        die("find needs a query: fp find \"save\"", 2)
    q = " ".join(args.pos).lower()
    s = session(st, tkey)
    if args.has("fresh") or not s.get("els"):
        refresh(st, tkey, targs, timeout)
        s = session(st, tkey)
    rows = s.get("els") or []
    hits = []
    for r in rows:
        hay = " ".join(str(x) for x in (r.get("text"), r.get("pair"), r.get("key"),
                                        r.get("id"), r.get("t"),
                                        r.get("p", {}).get("label")) if x)
        if q in hay.lower():
            hits.append(r)
    if not hits:
        sys.stdout.write("none\n")
        return 0
    for r in hits[:MAX_FIND]:
        sys.stdout.write(fmt(r, args.has("bounds")) + "\n")
    if len(hits) > MAX_FIND:
        sys.stdout.write("+%d more\n" % (len(hits) - MAX_FIND))
    return 0


def cmd_state(st, args):
    targs, tkey = target_args(st, args)
    timeout = timeout_of(args)
    if args.has("check"):
        rows, plus, minus, tilde, _ = refresh(st, tkey, targs, timeout)
        sys.stdout.write("refs=%d changed=%d\n" % (len(rows), len(plus) + len(minus) + len(tilde)))
        return 0
    s = session(st, tkey)
    if not s.get("els"):
        sys.stdout.write("tgt=%s no snapshot; run: fp snap\n" % tkey)
        return 0
    age = max(0, int(time.time() - float(s.get("ts") or 0)))
    sys.stdout.write("tgt=%s refs=%d age=%s last=%s\n"
                     % (tkey, len(s["els"]), "%ds" % age if age < 600 else "%dm" % (age // 60),
                        s.get("last") or "-"))
    return 0


def cmd_tap(st, args):
    return act(st, args, plan_tap)


def cmd_type(st, args):
    return act(st, args, plan_type)


def cmd_swipe(st, args):
    return act(st, args, plan_swipe)


def cmd_back(st, args):
    return act(st, args, plan_back)


def cmd_key(st, args):
    return act(st, args, plan_key)


def parse_run(args):
    raw = list(args.pos)
    if not raw:
        die("run needs steps: fp run \"tap #3; type #4 hi\"", 2)
    parts = raw if len(raw) > 1 else [p.strip() for p in raw[0].split(";")]
    steps = []
    for part in parts:
        if not part:
            continue
        words = part.split()
        name = words[0]
        if name not in SPECS or (name not in PLANS and name != "snap"):
            die("run: unknown step %r (tap, type, swipe, back, key, snap)" % name, 2)
        steps.append((name, Args(words[1:], **SPECS[name])))
    if not steps:
        die("run needs at least one step", 2)
    return steps


def cmd_run(st, args):
    """Several actions, one command, one diff at the end.

    Every step is verified the way replay verifies one: the screen is read
    after it, so a step that fails, or that changes nothing, is named at the
    step that did it instead of showing up as a confusing final diff. The
    per-step reads cost latency, not output: only warnings are printed.
    """
    if st.get("recording"):
        die("recording %r: use one action per command so each step keeps its own "
            "change; run: fp test stop" % st["recording"]["name"], 2)
    targs, tkey = target_args(st, args)
    timeout = timeout_of(args)
    steps = parse_run(args)
    s = session(st, tkey, create=True)
    baseline = list(s.get("els") or [])
    rows = baseline
    oks = []
    warns = []
    err = None
    for idx, (name, a) in enumerate(steps, 1):
        if name == "snap":
            try:
                rows, _, _, _, _ = refresh(st, tkey, targs, timeout)
            except Fail as f:
                err = "%s (step %d: snap)" % (f.msg, idx)
                break
            continue
        plan = PLANS[name]
        try:
            try:
                plan_steps, quiet, full, _ = plan(a, s)
            except Fail as f:
                if "no ref" not in f.msg:
                    raise
                refresh(st, tkey, targs, timeout)
                s = session(st, tkey)
                plan_steps, quiet, full, _ = plan(a, s)
            before = RETRIES[0]
            message = execute(plan_steps, targs, timeout)
        except Fail as f:
            err = "%s (step %d: %s)" % (f.msg, idx, name)
            break
        oks.append("ok %d %s%s" % (idx, ok_line(a, quiet, full, message)[3:],
                                   " (retry)" if RETRIES[0] > before else ""))
        try:
            new_rows, plus, minus, tilde, _ = refresh(st, tkey, targs, timeout)
        except Fail as f:
            err = "%s (step %d: %s, reading the screen)" % (f.msg, idx, name)
            break
        if not (plus or minus or tilde) and not args.has("no-verify"):
            warns.append("! step %d (%s) changed nothing" % (idx, name))
        rows = new_rows
    plus, minus, tilde = diff_against(baseline, rows)
    for line in oks + warns:
        sys.stdout.write(line + "\n")
    if err is None or oks or warns:
        print_delta(rows, plus, minus, tilde, args.has("bounds"))
    if err:
        raise Fail(err, 1)
    return 0


def cmd_use(st, args):
    if args.get("uri"):
        value = args.get("uri")
    elif args.get("i") or args.get("instance"):
        value = args.get("i") or args.get("instance")
    elif args.get("target"):
        value = args.get("target")
    elif args.pos:
        value = args.pos[0]
    else:
        cur = st.get("target")
        sys.stdout.write("tgt=%s\n" % (cur.get("value") if cur else "-"))
        return 0
    _, tkey = _target_from_value(value)
    st["target"] = {"value": value, "key": tkey}
    save_state(st)
    sys.stdout.write("tgt=%s\n" % value)
    return 0


# --------------------------------------------------------------- setup-app

def rel_path(target, start):
    try:
        rel = os.path.relpath(target, start)
    except ValueError:
        rel = target
    return rel.replace(os.sep, "/")


def same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def read_file(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write_file(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def newline_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def dependency_status(src, app, pkg):
    """(status, note, new_src) for the pilot_flutter dependency.

    status is "ok" (already right), "added" (missing, inserted) or "warn"
    (present but not pointing at this package, or a shape we do not edit).
    """
    lines = src.splitlines(True)
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^dependencies:\s*$", line):
            start = i
            break
    if start is None:
        for line in lines:
            if re.match(r"^dependencies:\s*\{\s*\}\s*$", line):
                return "warn", "dependencies: is an inline map; add pilot_flutter by hand", src
        return "warn", "no dependencies: block; add pilot_flutter by hand", src
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].strip() and not lines[i].startswith((" ", "\t", "#")):
            end = i
            break
    block = lines[start + 1:end]
    want = rel_path(pkg, app)
    for i, line in enumerate(block):
        m = re.match(r"^(\s+)pilot_flutter:\s*(.*)$", line)
        if not m:
            continue
        indent, inline = m.group(1), m.group(2).strip()
        if inline.startswith("{"):
            if "path:" in inline:
                got = inline.split("path:", 1)[1].strip().strip("}").strip().strip("'\"")
                if same_path(os.path.join(app, got), pkg):
                    return "ok", "pilot_flutter -> %s" % got, src
                return "warn", ("pilot_flutter points at %s, not %s; left as it is"
                                % (got, want)), src
            return "warn", "pilot_flutter is not a path dependency; left as it is", src
        for j in range(i + 1, len(block)):
            if not block[j].strip() or not block[j].startswith(indent):
                break
            pm = re.match(r"^\s+path:\s*(\S+)\s*$", block[j])
            if pm:
                got = pm.group(1).strip("'\"")
                if same_path(os.path.join(app, got), pkg):
                    return "ok", "pilot_flutter -> %s" % got, src
                return "warn", ("pilot_flutter points at %s, not %s; left as it is"
                                % (got, want)), src
        return "warn", ("pilot_flutter has no path:; point it at %s" % want), src
    nl = newline_of(src)
    insert = "  pilot_flutter:%s    path: %s%s" % (nl, want, nl)
    new = "".join(lines[:start + 1]) + insert + "".join(lines[start + 1:])
    return "added", "pilot_flutter -> %s" % want, new


MAIN_BINDING = re.compile(r"(?m)^([ \t]*)(\w+)\.ensureInitialized\(\)[ \t]*;?[^\n]*$")
MAIN_DECL = re.compile(r"void\s+main\s*\([^)]*\)\s*(?:async\s*)?\{")
FOUNDATION_IMPORT = re.compile(
    r"import\s+['\"]package:flutter/foundation\.dart['\"];")
PILOT_IMPORT = re.compile(r"import\s+['\"]package:pilot_flutter/pilot_flutter\.dart['\"];")


def pilot_block(indent, with_else, nl):
    lines = ["%sif (kDebugMode) {" % indent,
             "%s  PilotBinding.ensureInitialized();" % indent]
    if with_else:
        lines += ["%s} else {" % indent,
                  "%s  WidgetsFlutterBinding.ensureInitialized();" % indent]
    lines.append("%s}" % indent)
    return nl.join(lines)


def main_status(src):
    """(status, note, new_src) for the app entrypoint."""
    if "PilotBinding" in src:
        return "ok", "main() already calls PilotBinding", src
    m = MAIN_DECL.search(src)
    if not m:
        return "warn", "no `void main(...) {` block; add PilotBinding by hand", src
    body_start = m.end()
    head, body = src[:body_start], src[body_start:]
    nl = newline_of(src)
    binding = MAIN_BINDING.search(body)
    if binding and binding.group(2) not in ("WidgetsFlutterBinding", "PilotBinding"):
        return "warn", ("main() already initializes %s; add PilotBindingMixin to it by hand "
                        "(references/setup.md)" % binding.group(2)), src
    if binding:
        block = pilot_block(binding.group(1), with_else=True, nl=nl)
        body = body[:binding.start()] + block + body[binding.end():]
        note = "replaced %s.ensureInitialized() with the kDebugMode block" % binding.group(2)
    else:
        first = re.search(r"(?m)^([ \t]*)\S", body)
        indent = first.group(1) if first else "  "
        rest = body
        sep = nl if rest and not rest.startswith(("\n", "\r")) else ""
        body = nl + pilot_block(indent, with_else=False, nl=nl) + sep + rest
        note = "added the kDebugMode PilotBinding block at the top of main()"
    src = head + body
    q = quote_style(src)
    if not PILOT_IMPORT.search(src):
        src = add_import(src, "import %spackage:pilot_flutter/pilot_flutter.dart%s;"
                         % (q, q), nl)
        note += "; added the pilot_flutter import"
    # kDebugMode lives in foundation.dart, which material.dart does not
    # re-export: without this import the generated main() does not compile.
    if not FOUNDATION_IMPORT.search(src):
        src = add_import(src, "import %spackage:flutter/foundation.dart%s;" % (q, q), nl)
        note += "; added the flutter/foundation import for kDebugMode"
    return "added", note, src


def quote_style(src):
    """The quote character this file already uses for imports."""
    single = len(re.findall(r"(?m)^import '", src))
    double = len(re.findall(r'(?m)^import "', src))
    return '"' if double > single else "'"


def add_import(src, line, nl):
    lines = src.splitlines(True)
    last = -1
    for i, l in enumerate(lines):
        if l.startswith("import "):
            last = i
    if last < 0:
        return line + nl + nl + src
    return "".join(lines[:last + 1]) + line + nl + "".join(lines[last + 1:])


def find_main(app):
    direct = os.path.join(app, "lib", "main.dart")
    if os.path.isfile(direct):
        return direct
    found = []
    for root, dirs, files in os.walk(os.path.join(app, "lib")):
        dirs[:] = [d for d in dirs if d not in (".dart_tool", "build")]
        for f in files:
            if f == "main.dart":
                found.append(os.path.join(root, f))
    for f in found:
        try:
            if "runApp(" in read_file(f):
                return f
        except OSError:
            continue
    return found[0] if found else None


def show_diff(old, new, label):
    diff = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                     fromfile=label, tofile=label, n=2))
    sys.stdout.write("".join(diff))


def report_piece(label, status, note, old, new, dry):
    sys.stdout.write("%s: %s (%s)\n" % (label, status, note))
    if status == "added":
        show_diff(old, new, label)


def cmd_setup_app(st, args):
    if not args.pos:
        die("setup-app needs the app folder: fp setup-app ../my_app", 2)
    app = os.path.abspath(os.path.expanduser(args.pos[0]))
    pkg = os.path.abspath(os.path.expanduser(args.get("package") or pilot_package()))
    dry = args.has("dry-run")
    if not os.path.isdir(app):
        die("no such folder: %s" % app, 2)
    pubspec = os.path.join(app, "pubspec.yaml")
    if not os.path.isfile(pubspec):
        die("%s has no pubspec.yaml" % app, 2)
    if not os.path.isdir(os.path.join(pkg, "lib")):
        die("pilot_flutter package not found at %s (pass --package)" % pkg, 2)

    pieces = []
    old = read_file(pubspec)
    status, note, new = dependency_status(old, app, pkg)
    pieces.append(("pubspec.yaml", status, note, old, new))
    if status == "added" and not dry:
        write_file(pubspec, new)

    main = find_main(app)
    if not main:
        pieces.append(("lib/main.dart", "warn",
                       "not found; add PilotBinding by hand (references/setup.md)", "", ""))
    else:
        rel = rel_path(main, app)
        old = read_file(main)
        status, note, new = main_status(old)
        pieces.append((rel, status, note, old, new))
        if status == "added" and not dry:
            write_file(main, new)

    for label, status, note, old, new in pieces:
        report_piece(label, status, note, old, new, dry)

    added = [p for p in pieces if p[1] == "added"]
    warns = [p for p in pieces if p[1] == "warn"]
    if added:
        sys.stdout.write("setup-app: %d file%s %s\n"
                         % (len(added), "" if len(added) == 1 else "s",
                            "would change (dry run)" if dry else "changed"))
        if not dry:
            sys.stdout.write("next: flutter pub get\n")
    elif not warns:
        sys.stdout.write("setup-app: nothing to change\n")
    if warns:
        sys.stdout.write("setup-app: %d thing(s) need a look, nothing was rewritten\n"
                         % len(warns))
    return 0




# ------------------------------------------------------------- Patrol layer
#
# Nothing here runs by itself. `fp test ...` is the only way in, and the skill
# tells the agent to use it only when the user asks for a test.

PATROL_VERSION = "4.12.0"   # pub.dev latest when this was written
PATROL_FORK_URL = os.environ.get("FP_PATROL_FORK",
                                 "https://github.com/ahmedshaban-blip/patrol.git")
PATROL_FORK_REF = os.environ.get("FP_PATROL_REF", "patrol-v" + PATROL_VERSION)
PATROL_FORK_PATH = "packages/patrol"
PATROL_SOURCES = ("fork", "pub")

DART_KEYWORDS = {
    "assert", "async", "await", "break", "case", "catch", "class", "const",
    "continue", "default", "do", "else", "enum", "export", "extends", "false",
    "final", "finally", "for", "if", "implements", "import", "in", "is",
    "library", "new", "null", "part", "rethrow", "return", "static", "super",
    "switch", "this", "throw", "true", "try", "typedef", "var", "void",
    "while", "with", "yield",
}

FLUTTER_WIDGET_TYPES = {
    "AppBar", "BackButton", "BottomNavigationBar", "Checkbox",
    "CheckboxListTile", "Chip", "DropdownButton", "ElevatedButton",
    "FloatingActionButton", "Icon", "IconButton", "Image", "ListTile",
    "NavigationBar", "OutlinedButton", "PopupMenuButton", "Radio",
    "RadioListTile", "Scaffold", "Slider", "Switch", "SwitchListTile",
    "TabBar", "Text", "TextButton", "TextField", "TextFormField",
}

NAMED_KEYS = {
    "enter": "enter", "tab": "tab", "escape": "escape", "backspace": "backspace",
    "delete": "delete", "space": "space", "arrowup": "arrowUp",
    "arrowdown": "arrowDown", "arrowleft": "arrowLeft", "arrowright": "arrowRight",
    "home": "home", "end": "end", "pageup": "pageUp", "pagedown": "pageDown",
}

MODIFIER_KEYS = {
    "control": "controlLeft", "ctrl": "controlLeft", "shift": "shiftLeft",
    "alt": "altLeft", "meta": "metaLeft", "cmd": "metaLeft",
}


def flows_dir():
    return os.path.join(os.path.dirname(state_path()), "flows")


def flow_path(name):
    return os.path.join(flows_dir(), name + ".json")


def load_flow(name):
    try:
        with open(flow_path(name), encoding="utf-8") as f:
            flow = json.load(f)
        return flow if isinstance(flow, dict) else None
    except (OSError, ValueError):
        return None


def save_flow(flow):
    os.makedirs(flows_dir(), exist_ok=True)
    with open(flow_path(flow["name"]), "w", encoding="utf-8") as f:
        json.dump(flow, f, indent=2, ensure_ascii=False)
    return flow_path(flow["name"])


def flow_name(args, word="flow"):
    if not args.pos:
        die("%s needs a name, e.g. fp test %s login" % (word, word), 2)
    name = args.pos[0].strip()
    if not re.match(r"^[a-z0-9][a-z0-9_]*$", name):
        die("name must be lower_snake_case: %r" % name, 2)
    return name


def selector_dict(step):
    """Turn one marionette argv into the selector a test needs (never a ref)."""
    out = {}
    action = step[0]
    it = iter(step[1:])
    for a in it:
        try:
            if a == "--key":
                out["key"] = next(it)
            elif a == "--identifier":
                out["identifier"] = next(it)
            elif a == "--text":
                out["text"] = next(it)
            elif a == "--type":
                out["type"] = next(it)
            elif a == "--x":
                out["x"] = float(next(it))
            elif a == "--y":
                out["y"] = float(next(it))
            elif a == "--ancestor-keys":
                out.setdefault("ancestors", []).append(next(it))
            elif a == "--input":
                out["input"] = next(it)
            elif a == "--direction":
                out["direction"] = next(it)
            elif a == "--distance":
                out["distance"] = next(it)
            elif a == "--modifiers":
                out["modifiers"] = next(it)
            elif a == "--focused":
                out["focused"] = True
            elif a == "--hold-duration":
                out["hold"] = next(it)
        except StopIteration:
            break
    out["_action"] = {
        "tap": "tap", "enter-text": "type", "swipe": "swipe",
        "press-back-button": "back", "press-key": "key",
    }.get(action, action)
    return out


def anchor_text(plus, tilde, rows):
    """The words that appeared, which the generated test will assert."""
    for group in (plus, tilde):
        for r in group:
            text = row_text(r)
            if text and not is_glyph(text):
                n = sum(1 for x in rows if row_text(x) == text)
                return text[:200], max(1, n)
    return None, 0


def record_step(st, steps, meta, plus, tilde, rows):
    rec = st.get("recording")
    if not rec:
        return
    sel = selector_dict(steps[0])
    action = sel.pop("_action")
    step = {"action": action, "selector": sel}
    if meta:
        step.update({k: v for k, v in meta.items() if v})
    text, count = anchor_text(plus, tilde, rows)
    if text:
        step["expect"] = text
        step["expect_count"] = count
    rec["steps"].append(step)
    save_state(st)


def dart_string(text):
    out = (text.replace("\\", "\\\\").replace("'", "\\'")
               .replace("\n", "\\n").replace("\r", "\\r").replace("$", "\\$"))
    return "'" + out + "'"


def finder_for(sel):
    """A patrol finder for this selector, plus the imports it needs."""
    if sel.get("key"):
        key = sel["key"]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key) and key not in DART_KEYWORDS:
            return "$(#%s)" % key, set()
        return "$(find.byKey(const ValueKey(%s)))" % dart_string(key), {"flutter_test"}
    if sel.get("identifier"):
        return ("$(find.bySemanticsIdentifier(%s))" % dart_string(sel["identifier"]),
                {"flutter_test"})
    if sel.get("text"):
        return "$(%s)" % dart_string(sel["text"]), set()
    if sel.get("type"):
        base = sel["type"].split("<")[0]
        if base in FLUTTER_WIDGET_TYPES:
            return "$(%s)" % base, {"material"}
    return None, set()


def logical_key(name):
    n = (name or "").strip()
    low = n.lower()
    if low in NAMED_KEYS:
        return "LogicalKeyboardKey." + NAMED_KEYS[low]
    if len(n) == 1 and n.isalpha():
        return "LogicalKeyboardKey.key" + n.upper()
    if len(n) == 1 and n.isdigit():
        return "LogicalKeyboardKey.digit" + n
    return None


def offset(x, y):
    return "const Offset(%s, %s)" % (fmt_num(x), fmt_num(y))


def fmt_num(v):
    f = float(v)
    return str(int(f)) if f == int(f) else ("%g" % f)


def step_lines(step, need):
    """The Dart lines for one recorded step; `need` collects the imports."""
    action = step.get("action")
    sel = step.get("selector") or {}
    lines = []
    finder, imports = finder_for(sel)
    need |= imports
    if action == "tap":
        if finder:
            lines.append("await %s.tap();" % finder)
        elif "x" in sel and "y" in sel:
            need.add("dartui")
            lines.append("await $.tester.tapAt(%s);" % offset(sel["x"], sel["y"]))
        else:
            lines.append("// TODO(fp): this tap had no selector a finder can use")
    elif action == "type":
        text = sel.get("input", "")
        if finder:
            lines.append("await %s.enterText(%s);" % (finder, dart_string(text)))
        elif sel.get("focused"):
            lines.append("// TODO(fp): this step typed into the focused field; "
                         "give the field a Key and re-record")
        else:
            lines.append("// TODO(fp): this step had no selector a finder can use")
    elif action == "swipe":
        start, end = step.get("from"), step.get("to")
        if start and end:
            need.add("dartui")
            dx = float(end[0]) - float(start[0])
            dy = float(end[1]) - float(start[1])
            lines.append("await $.tester.dragFrom(%s, const Offset(%s, %s));"
                         % (offset(start[0], start[1]), fmt_num(dx), fmt_num(dy)))
        else:
            lines.append("// TODO(fp): this swipe had no coordinates recorded")
    elif action == "back":
        # patrol_test/ is not a test directory to the analyzer, so the binding
        # getter reads as protected; it is the same call the app side makes.
        lines.append("// ignore: invalid_use_of_protected_member, "
                     "invalid_use_of_visible_for_testing_member")
        lines.append("await $.tester.binding.handlePopRoute();")
    elif action == "key":
        key = logical_key(sel.get("key"))
        if not key:
            lines.append("// TODO(fp): key %r has no LogicalKeyboardKey mapping" % sel.get("key"))
        else:
            need.add("services")
            mods = [MODIFIER_KEYS.get(m.strip().lower())
                    for m in (sel.get("modifiers") or "").split(",") if m.strip()]
            mods = [m for m in mods if m]
            for m in mods:
                lines.append("await $.tester.sendKeyDownEvent(LogicalKeyboardKey.%s);" % m)
            lines.append("await $.tester.sendKeyEvent(%s);" % key)
            for m in reversed(mods):
                lines.append("await $.tester.sendKeyUpEvent(LogicalKeyboardKey.%s);" % m)
    else:
        lines.append("// TODO(fp): unknown recorded action %r" % action)
    text = step.get("expect")
    if text:
        need.add("flutter_test")
        matcher = "findsOneWidget" if int(step.get("expect_count") or 1) == 1 else "findsWidgets"
        lines.append("expect(await $(%s).waitUntilVisible(), %s);"
                     % (dart_string(text), matcher))
    return lines


def balanced_dart(src):
    """Cheap structural check: brackets and quotes close where they should."""
    depth = {"(": 0, "{": 0, "[": 0}
    pairs = {")": "(", "}": "{", "]": "["}
    i, n = 0, len(src)
    quote = None
    while i < n:
        c = src[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
            i += 1
            continue
        if c in "'\"":
            quote = c
        elif c in depth:
            depth[c] += 1
        elif c in pairs:
            depth[pairs[c]] -= 1
            if depth[pairs[c]] < 0:
                return False
        i += 1
    return quote is None and all(v == 0 for v in depth.values())


def generate_dart(flow):
    steps = flow.get("steps") or []
    need = set()
    body = []
    for step in steps:
        body.extend(step_lines(step, need))
    success = flow.get("success")
    if success:
        need.add("flutter_test")
        last = body[-1] if body else ""
        line = "expect(await $(%s).waitUntilVisible(), findsOneWidget);" % dart_string(success)
        if last != line:
            body.append(line)
    name = flow["name"]
    widget = flow.get("widget_expr") or "const MyApp()"
    app_import = flow.get("app_import")
    imports = []
    # services already puts Offset in scope (and the analyzer calls the dart:ui
    # import unnecessary when it is there), so only import it on its own.
    if "dartui" in need and "material" not in need and "services" not in need:
        imports.append("import 'dart:ui' show Offset;")
    if "material" in need:
        imports.append("import 'package:flutter/material.dart';")
    if "services" in need:
        imports.append("import 'package:flutter/services.dart';")
    if "flutter_test" in need:
        imports.append("import 'package:flutter_test/flutter_test.dart';")
    imports.append("import 'package:patrol/patrol.dart';")
    if app_import:
        imports.append("import '%s';" % app_import)
    out = [
        "// Generated by fp test gen %s from a recorded flow." % name,
        "// Re-record and regenerate instead of editing by hand:",
        "//   fp test record %s ... fp test stop ... fp test gen %s" % (name, name),
        "",
    ]
    out.extend(imports)
    out += [
        "",
        "void main() {",
        "  patrolTest(",
        "    %s," % dart_string(name),
        "    ($) async {",
        "      await $.pumpWidgetAndSettle(%s);" % widget,
        "",
    ]
    for line in body:
        out.append("      " + line)
    out += ["    },", "  );", "}"]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------- app details

def detect_app_package(app):
    try:
        src = read_file(os.path.join(app, "pubspec.yaml"))
    except OSError:
        return None
    m = re.search(r"(?m)^name:\s*(\S+)\s*$", src)
    return m.group(1) if m else None


def detect_app_widget(app):
    main = find_main(app)
    if not main:
        return None
    try:
        src = read_file(main)
    except OSError:
        return None
    m = re.search(r"runApp\(\s*(?:const\s+)?([A-Z][A-Za-z0-9_]*)", src)
    return m.group(1) if m else None


def find_widget_file(app, widget):
    """The lib/ file that declares `class <widget>`."""
    if not widget:
        return None
    pattern = re.compile(r"(?m)^\s*class\s+%s\b" % re.escape(widget))
    lib = os.path.join(app, "lib")
    for root, dirs, files in os.walk(lib):
        dirs[:] = [d for d in dirs if d not in (".dart_tool", "build")]
        for f in sorted(files):
            if not f.endswith(".dart"):
                continue
            path = os.path.join(root, f)
            try:
                if pattern.search(read_file(path)):
                    return path
            except OSError:
                continue
    return None


def app_import_for(app, pkg, widget):
    """`package:<pkg>/<file>` for the file that declares the entry widget."""
    path = find_widget_file(app, widget)
    if path:
        return "package:%s/%s" % (pkg, rel_path(path, os.path.join(app, "lib")))
    return "package:%s/main.dart" % pkg


def detect_android_package(app):
    for rel in ("android/app/build.gradle.kts", "android/app/build.gradle"):
        path = os.path.join(app, rel)
        if os.path.isfile(path):
            m = re.search(r'applicationId\s*=?\s*"([^"]+)"', read_file(path))
            if m:
                return m.group(1)
    manifest = os.path.join(app, "android/app/src/main/AndroidManifest.xml")
    if os.path.isfile(manifest):
        m = re.search(r'package="([^"]+)"', read_file(manifest))
        if m:
            return m.group(1)
    return None


def detect_ios_bundle(app):
    pbx = os.path.join(app, "ios/Runner.xcodeproj/project.pbxproj")
    if not os.path.isfile(pbx):
        return None
    for m in re.finditer(r"PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);", read_file(pbx)):
        value = m.group(1).strip().strip('"')
        if value and "RunnerTests" not in value and "RunnerUITests" not in value:
            return value
    return None


def patrol_entry(source, indent="  "):
    """The pubspec lines for one patrol dependency, per source."""
    if source == "pub":
        return ["%spatrol: ^%s" % (indent, PATROL_VERSION)]
    return ["%spatrol:" % indent,
            "%s  git:" % indent,
            "%s    url: %s" % (indent, PATROL_FORK_URL),
            "%s    ref: %s" % (indent, PATROL_FORK_REF),
            "%s    path: %s" % (indent, PATROL_FORK_PATH)]


def section_range(lines, section):
    """(first body line, end) of a top-level `section:` block, or None."""
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^%s:\s*$" % section, line):
            start = i
            break
    if start is None:
        return None
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].strip() and not lines[i].startswith((" ", "\t", "#")):
            end = i
            break
    return start + 1, end


def dep_entry_range(lines, section, name):
    """(start, end) of the `name:` entry inside `section:`, or None."""
    span = section_range(lines, section)
    if not span:
        return None
    start, end = span
    for i in range(start, end):
        m = re.match(r"^(\s+)%s:\s*(.*)$" % re.escape(name), lines[i])
        if not m:
            continue
        indent = len(m.group(1))
        j = i + 1
        while j < end and (not lines[j].strip()
                           or len(lines[j]) - len(lines[j].lstrip()) > indent):
            j += 1
        return i, j
    return None


def same_entry(current, want):
    norm = lambda block: [l.strip() for l in block.splitlines() if l.strip()]
    return norm(current) == norm(want)


def patrol_dep_status(src, source):
    """(new_src, status, note) for the patrol dev_dependency."""
    nl = newline_of(src)
    lines = src.splitlines(True)
    want = nl.join(patrol_entry(source)) + nl
    span = section_range(lines, "dev_dependencies")
    if span is None:
        new = src if src.endswith(("\n", "\r")) else src + nl
        if not new.endswith(nl + nl):
            new += nl
        new += "dev_dependencies:" + nl + want
        return new, "added", "added dev_dependencies with patrol (%s)" % source
    rng = dep_entry_range(lines, "dev_dependencies", "patrol")
    if rng:
        start, end = rng
        current = "".join(lines[start:end])
        if same_entry(current, want):
            return src, "ok", "patrol (%s) is already in dev_dependencies" % source
        new = "".join(lines[:start]) + want + "".join(lines[end:])
        return new, "changed", "switched patrol to %s" % source
    body_start = span[0]
    new = "".join(lines[:body_start]) + want + "".join(lines[body_start:])
    return new, "added", "added patrol (%s) to dev_dependencies" % source


def patrol_section_status(src, app_name, android, ios):
    m = re.search(r"(?m)^patrol:\s*$", src)
    if m:
        block = src[m.end():]
        missing = []
        if not re.search(r"(?m)^\s+app_name:", block):
            missing.append("app_name")
        if android and not re.search(r"(?m)^\s+package_name:", block):
            missing.append("android.package_name")
        if ios and not re.search(r"(?m)^\s+bundle_id:", block):
            missing.append("ios.bundle_id")
        if missing:
            return src, "warn", "patrol section exists but lacks %s; left as it is" % ", ".join(missing)
        return src, "ok", "patrol section is set"
    nl = newline_of(src)
    lines = ["patrol:", "  app_name: %s" % (app_name or "app")]
    if android:
        lines += ["  android:", "    package_name: %s" % android]
    if ios:
        lines += ["  ios:", "    bundle_id: %s" % ios]
    block = nl.join(lines) + nl
    new = src if src.endswith(("\n", "\r")) else src + nl
    if not new.endswith(nl + nl):
        new += nl
    new = new + block
    note = "added the patrol section (app_name %s" % (app_name or "app")
    if android:
        note += ", android %s" % android
    if ios:
        note += ", ios %s" % ios
    return new, "added", note + ")"


# ------------------------------------------------------------ test commands

def ensure_gitignored(app, entry, dry=False):
    """Ensure `entry` (e.g. 'patrol_test/') is listed in <app>/.gitignore."""
    path = os.path.join(app, ".gitignore")
    norm = entry.strip().rstrip("/")
    src0 = read_file(path) if os.path.isfile(path) else ""
    lines = [l.strip().rstrip("/") for l in src0.splitlines()]
    if norm in lines or ("/" + norm) in lines:
        return "ok", False
    sep = "" if (not src0 or src0.endswith("\n")) else "\n"
    src = src0 + sep + entry + "\n"
    if not dry:
        write_file(path, src)
    return "added", True


def cmd_test_init(st, args):
    if not args.pos:
        die("test init needs the app folder: fp test init ../my_app", 2)
    app = os.path.abspath(os.path.expanduser(args.pos[0]))
    if not os.path.isdir(app):
        die("no such folder: %s" % app, 2)
    pubspec = os.path.join(app, "pubspec.yaml")
    if not os.path.isfile(pubspec):
        die("%s has no pubspec.yaml" % app, 2)
    dry = args.has("dry-run")
    stored = st.get("test") or {}
    source = args.get("patrol-source") or stored.get("patrol_source")
    if source is None:
        sys.stdout.write("patrol source: fork = his own copy of patrol, survives an upstream "
                         "deletion; pub = pub.dev, pinned in pubspec.lock\n")
        sys.stdout.write("ask him, then: fp test init <app> --patrol-source fork|pub\n")
        raise Fail("", 3)
    if source not in PATROL_SOURCES:
        die("--patrol-source must be fork or pub", 2)

    src0 = read_file(pubspec)
    src, dep_status, dep_note = patrol_dep_status(src0, source)
    app_name = detect_app_package(app)
    android = detect_android_package(app)
    ios = detect_ios_bundle(app)
    src, sec_status, sec_note = patrol_section_status(src, app_name, android, ios)

    sys.stdout.write("pubspec.yaml: %s (%s)\n" % (dep_status, dep_note))
    sys.stdout.write("pubspec.yaml: %s (%s)\n" % (sec_status, sec_note))
    if src != src0:
        show_diff(src0, src, "pubspec.yaml")
        if not dry:
            write_file(pubspec, src)

    test_dir = os.path.join(app, "patrol_test")
    dir_added = not os.path.isdir(test_dir)
    if not dir_added:
        sys.stdout.write("patrol_test/: ok\n")
    else:
        sys.stdout.write("patrol_test/: added\n")
        if not dry:
            os.makedirs(test_dir, exist_ok=True)

    gi_status, gi_changed = ensure_gitignored(app, "patrol_test/", dry=dry)
    sys.stdout.write(".gitignore: %s (patrol_test/)\n" % gi_status)

    patrol_bin = shutil.which("patrol")
    if patrol_bin:
        sys.stdout.write("patrol_cli: ok (%s)\n" % patrol_bin)
    else:
        sys.stdout.write("patrol_cli: warn (missing; run: dart pub global activate patrol_cli)\n")

    widget = detect_app_widget(app) or stored.get("widget") or "MyApp"
    app_import = app_import_for(app, app_name, widget)
    device = args.get("device") or stored.get("device")
    remembered = {
        "app": app,
        "app_package": app_name,
        "app_import": app_import,
        "widget": widget,
        "device": device,
        "patrol_source": source,
        "patrol_version": PATROL_VERSION,
    }
    st["test"] = remembered
    if dry:
        sys.stdout.write("state: would remember app=%s widget=%s source=%s (dry run, "
                         "nothing written)\n" % (app, widget, source))
    else:
        save_state(st)

    if not android or not ios:
        miss = []
        if not android:
            miss.append("patrol.android.package_name")
        if not ios:
            miss.append("patrol.ios.bundle_id")
        sys.stdout.write("warn: could not detect %s; add it by hand if you test that "
                         "platform\n" % ", ".join(miss))
    changed = src != src0 or dir_added or gi_changed
    if changed:
        sys.stdout.write("test init: %s\n" % ("would change (dry run)" if dry else "changed"))
        if not dry:
            sys.stdout.write("next: flutter pub get\n")
    else:
        sys.stdout.write("test init: nothing to change\n")
    sys.stdout.write("app widget: %s from %s\n" % (widget, app_import))
    sys.stdout.write("preflight: app=%s device=%s source=%s\n"
                     % (app, device or "-", source))
    if not device:
        sys.stdout.write("preflight: no device stored; pass --device ID to fp test init or "
                         "fp test run to pin one\n")
    return 0


def cmd_test_record(st, args):
    name = flow_name(args, "record")
    rec = st.get("recording")
    if rec:
        die("already recording %r; run: fp test stop" % rec["name"], 2)
    t = st.get("test") or {}
    if not t.get("app"):
        die("no app for tests; run: fp test init <app> first", 2)
    if load_flow(name):
        sys.stdout.write("note: %r exists; this recording replaces it on stop\n" % name)
    start_expect = args.get("start")
    if not start_expect:
        saved = st.get("target")
        tkey = _target_from_value(saved["value"])[1] if isinstance(saved, dict) and saved.get("value") else None
        cached = (session(st, tkey).get("els") or []) if tkey else []
        for r in cached:
            txt = row_text(r)
            if txt and not is_glyph(txt):
                start_expect = txt[:200]
                break
    st["recording"] = {
        "name": name,
        "steps": [],
        "success": args.get("success"),
        "start_expect": start_expect,
        "one_off": args.has("one-off"),
        "device": args.get("device") or t.get("device"),
    }
    save_state(st)
    sys.stdout.write("rec %s\n" % name)
    if args.has("one-off"):
        sys.stdout.write("mode: one-off, nothing will be generated\n")
    if not args.get("success"):
        sys.stdout.write("warn: no --success, so replay will have no end-state check; "
                         "stop this and re-record with --success \"text that must be "
                         "on screen at the end\"\n")
    return 0


def cmd_test_stop(st, args):
    rec = st.get("recording")
    if not rec:
        die("not recording; run: fp test record <name>", 2)
    if not rec["steps"]:
        del st["recording"]
        save_state(st)
        die("nothing was recorded, so no flow was saved", 2)
    t = st.get("test") or {}
    flow = {
        "name": rec["name"],
        "app": t.get("app"),
        "app_package": t.get("app_package"),
        "app_import": t.get("app_import"),
        "widget": t.get("widget"),
        "device": rec.get("device") or t.get("device"),
        "success": rec.get("success"),
        "start_expect": rec.get("start_expect"),
        "one_off": bool(rec.get("one_off")),
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "steps": rec["steps"],
    }
    path = save_flow(flow)
    del st["recording"]
    save_state(st)
    sys.stdout.write("saved %s: %d steps\n" % (flow["name"], len(flow["steps"])))
    if not flow.get("success"):
        sys.stdout.write("warn: no success string in this flow, so replay proves the steps ran, "
                         "not that the app ended right; re-record with --success \"text\"\n")
    sys.stdout.write("next: fp test replay %s   (or: fp test gen %s)\n" % (flow["name"], flow["name"]))
    return 0


def format_dart(path):
    """Run dart format on a generated file when a Dart SDK is around."""
    dart = shutil.which("dart")
    if not dart:
        return False
    try:
        p = subprocess.run([dart, "format", path], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return p.returncode == 0


def cmd_test_gen(st, args):
    name = flow_name(args, "gen")
    flow = load_flow(name)
    if not flow:
        die("no recorded flow %r; run: fp test record %s" % (name, name), 2)
    if flow.get("one_off"):
        die("%r was recorded as a one-off check, so nothing is generated; drive it with fp "
            "and report, or re-record it as a test" % name, 2)
    app = flow.get("app") or (st.get("test") or {}).get("app")
    if not app:
        die("the flow has no app path; re-record after fp test init", 2)
    pkg = flow.get("app_package") or detect_app_package(app)
    widget = args.get("widget") or flow.get("widget") or "MyApp"
    expr = "const %s()" % widget if re.match(r"^[A-Za-z_][\w.]*$", widget) else widget
    app_import = (flow.get("app_import") or (st.get("test") or {}).get("app_import")
                  or app_import_for(app, pkg, widget))
    src = generate_dart(dict(flow, app_package=pkg, app_import=app_import,
                             widget_expr=expr))
    if not balanced_dart(src):
        die("generated Dart does not balance; nothing was written", 1)
    target = os.path.join(app, "patrol_test", name + "_test.dart")
    if os.path.exists(target) and not args.has("force"):
        die("%s exists; pass --force to overwrite" % rel_path(target, app), 2)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    write_file(target, src)
    format_dart(target)
    sys.stdout.write("wrote %s: %d steps, %d lines\n"
                     % (rel_path(target, app), len(flow.get("steps") or []), src.count("\n")))
    sys.stdout.write("next: fp test run %s\n" % name)
    return 0


def failing_assertion(out):
    wanted = ("Expected:", "Actual:", "Which:", "Test failed", "EXCEPTION CAUGHT",
              "No tests ran", "Error:", "failed")
    picked = []
    for line in out.splitlines():
        s = line.strip()
        if s and any(s.startswith(w) or w in s for w in wanted):
            picked.append(s)
        if len(picked) >= 3:
            break
    return condense(" | ".join(picked)) if picked else "see the log (--verbose)"


def _live_target(st):
    """The saved app, when there is one to lose."""
    saved = st.get("target")
    if isinstance(saved, dict) and saved.get("value"):
        return saved["value"]
    return None


def session_state(value, timeout=5):
    """One line: does the session fp was using still answer?"""
    targs, tkey = _target_from_value(value)
    try:
        fetch_listing(targs, timeout)
    except Fail as f:
        return "session: dead (%s); restart flutter run, then fp use the new URI\n" % f.msg
    return "session: alive, fp use it again\n"


def cmd_test_run(st, args):
    name = flow_name(args, "run")
    flow = load_flow(name)
    if not flow:
        die("no recorded flow %r; run: fp test record %s" % (name, name), 2)
    app = flow.get("app") or (st.get("test") or {}).get("app")
    if not app:
        die("the flow has no app path; re-record after fp test init", 2)
    target = "patrol_test/%s_test.dart" % name
    if not os.path.isfile(os.path.join(app, target)):
        die("no %s; run: fp test gen %s" % (target, name), 2)
    binary = shutil.which("patrol")
    if not binary:
        die("patrol CLI not found. Install it: dart pub global activate patrol_cli")
    device = args.get("device") or flow.get("device") or (st.get("test") or {}).get("device")
    argv = [binary, "test", "--target", target]
    if device:
        argv += ["--device", device]
    if os.name == "nt" and binary.lower().endswith((".bat", ".cmd")):
        argv = [os.environ.get("COMSPEC", "cmd.exe"), "/c"] + argv
    timeout = max(60, int(args.get("timeout") or 1800))
    live = _live_target(st)
    if live:
        sys.stdout.write("warn: patrol stops flutter run on this device; the session ends\n")
    started = time.time()
    try:
        p = subprocess.run(argv, cwd=app, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        die("patrol test timed out after %ss" % timeout)
    out = p.stdout.decode("utf-8", "replace")
    took = int(time.time() - started)
    if args.has("verbose"):
        sys.stdout.write(out)
    if live:
        sys.stdout.write(session_state(live))
    if p.returncode == 0:
        sys.stdout.write("pass %s (%ds)\n" % (name, took))
        return 0
    sys.stdout.write("fail %s (%ds): %s\n" % (name, took, failing_assertion(out)))
    return 1


def _replay_selector_flags(sel):
    out = []
    if sel.get("key"):
        out += ["--key", sel["key"]]
    if sel.get("identifier"):
        out += ["--identifier", sel["identifier"]]
    if sel.get("text"):
        out += ["--text", sel["text"]]
    if sel.get("type"):
        out += ["--type", sel["type"]]
    if sel.get("x") is not None and sel.get("y") is not None:
        out += ["--x", fmt_num(sel["x"]), "--y", fmt_num(sel["y"])]
    for k in sel.get("ancestors") or []:
        out += ["--ancestor-keys", k]
    return out


def replay_argv(step):
    """Turn one recorded flow step back into marionette argv list(s)."""
    action = step.get("action")
    sel = step.get("selector") or {}
    if action == "tap":
        flags = _replay_selector_flags(sel)
        if not flags:
            return None
        return [["tap"] + flags]
    if action == "type":
        flags = ["--focused"] if sel.get("focused") else _replay_selector_flags(sel)
        if not flags or "input" not in sel:
            return None
        cmds = [["enter-text"] + flags + ["--input", sel["input"]]]
        if step.get("submit"):
            cmds.append(["press-key", "--key", "enter"])
        return cmds
    if action == "swipe":
        if step.get("from") and step.get("to"):
            p1, p2 = step["from"], step["to"]
            cmd = ["swipe",
                   "--start-x", fmt_num(p1[0]), "--start-y", fmt_num(p1[1]),
                   "--end-x", fmt_num(p2[0]), "--end-y", fmt_num(p2[1])]
            if sel.get("hold"):
                cmd += ["--hold-duration", str(sel["hold"])]
            return [cmd]
        flags = _replay_selector_flags(sel)
        if not flags:
            return None
        cmd = ["swipe"] + flags
        if sel.get("direction"):
            cmd += ["--direction", sel["direction"]]
        if sel.get("distance"):
            cmd += ["--distance", str(sel["distance"])]
        if sel.get("hold"):
            cmd += ["--hold-duration", str(sel["hold"])]
        return [cmd]
    if action == "back":
        return [["press-back-button"]]
    if action == "key":
        if not sel.get("key"):
            return None
        cmd = ["press-key", "--key", sel["key"]]
        if sel.get("modifiers"):
            cmd += ["--modifiers", sel["modifiers"]]
        return [cmd]
    return None


def row_visible(r):
    return str((r.get("p") or {}).get("visible", "")).lower() != "false"


def screen_check(rows, expected, count=None):
    """(ok, why) for "the words are really on screen".

    Text that only exists on a hidden element does not count: it is in the
    listing, but nobody can see it. When the recording counted the words, the
    count has to match, so a label that is now duplicated is not a pass.
    """
    hits = [r for r in rows if expected in (row_text(r) or "")]
    shown = [r for r in hits if row_visible(r)]
    if not shown:
        return False, ("only on a hidden element" if hits else "not on screen")
    if count and len(shown) != int(count):
        return False, "seen %d times, expected %d" % (len(shown), int(count))
    return True, ""


def element_at(rows, x, y):
    """The smallest row whose box holds the point, or None."""
    best = None
    for r in rows:
        b = bounds_sig(r.get("b"))
        if not b:
            continue
        bx, by, bw, bh = b
        if bx <= x <= bx + bw and by <= y <= by + bh:
            if best is None or bw * bh < best[0]:
                best = (bw * bh, r)
    return best[1] if best else None


def brief(t, text):
    return ('%s "%s"' % (t or "?", shorten(text))) if text else (t or "?")


def coord_mismatch(rows, step):
    """Why a recorded point no longer hits the element it was recorded on."""
    at = step.get("at")
    sel = step.get("selector") or {}
    if not at or sel.get("x") is None or sel.get("y") is None:
        return None
    x, y = float(sel["x"]), float(sel["y"])
    r = element_at(rows, x, y)
    if r is None:
        return "the point %s,%s holds nothing now" % (fmt_num(x), fmt_num(y))
    if r.get("t") != at.get("t") or (row_text(r) or "") != (at.get("text") or ""):
        return ("the point %s,%s now holds %s, not %s"
                % (fmt_num(x), fmt_num(y), brief(r.get("t"), row_text(r)),
                   brief(at.get("t"), at.get("text"))))
    return None


def retry_expect(st, tkey, targs, timeout, expected, count=None, tries=3, delay=0.4):
    """Re-read the screen a few times: a slow screen is not a failure."""
    rows, why = [], ""
    for _ in range(tries):
        time.sleep(delay)
        rows, _, _, _, _ = refresh(st, tkey, targs, timeout)
        ok, why = screen_check(rows, expected, count)
        if ok:
            return True, "", rows
    return False, why, rows


def _screen_has_text(rows, expected):
    return screen_check(rows, expected)[0]


def cmd_test_replay(st, args):
    """Replay a recorded flow on the live flutter run session without rebuilding."""
    name = flow_name(args, "replay")
    flow = load_flow(name)
    if not flow:
        die("no recorded flow %r; run: fp test record %s" % (name, name), 2)
    steps = flow.get("steps") or []
    if not steps:
        die("flow %r has no steps" % name, 2)
    targs, tkey = target_args(st, args)
    timeout = timeout_of(args)
    started = time.time()
    rows, _, _, _, _ = refresh(st, tkey, targs, timeout)
    start_expect = flow.get("start_expect")
    if start_expect and not args.has("no-start-check"):
        ok, why = screen_check(rows, start_expect)
        if not ok:
            die("not on start screen (expected %r: %s); navigate there first or pass "
                "--no-start-check" % (start_expect, why), 1)
    for idx, step in enumerate(steps, 1):
        cmds = replay_argv(step)
        action = step.get("action") or "?"
        if not cmds:
            took = int(time.time() - started)
            sys.stdout.write("fail %s (%ds): step %d (%s): cannot replay selector\n"
                             % (name, took, idx, action))
            return 1
        wrong = None if args.has("no-coord-check") else coord_mismatch(rows, step)
        if wrong:
            took = int(time.time() - started)
            sys.stdout.write("fail %s (%ds): step %d (%s): %s; re-record it\n"
                             % (name, took, idx, action, wrong))
            return 1
        try:
            msg = execute(cmds, targs, timeout)
        except Fail as f:
            took = int(time.time() - started)
            sys.stdout.write("fail %s (%ds): step %d (%s): %s\n"
                             % (name, took, idx, action, f.msg))
            return 1
        if args.has("verbose"):
            sys.stdout.write("ok step %d (%s): %s\n" % (idx, action, condense(msg)))
        try:
            rows, _, _, _, _ = refresh(st, tkey, targs, timeout)
        except Fail as f:
            took = int(time.time() - started)
            sys.stdout.write("fail %s (%ds): step %d refresh: %s\n"
                             % (name, took, idx, f.msg))
            return 1
        expected = step.get("expect")
        if expected:
            ok, why = screen_check(rows, expected, step.get("expect_count"))
            if not ok:
                ok, why, rows = retry_expect(st, tkey, targs, timeout, expected,
                                             step.get("expect_count"))
            if not ok:
                took = int(time.time() - started)
                sys.stdout.write("fail %s (%ds): step %d (%s): expected %r (%s)\n"
                                 % (name, took, idx, action, expected, why))
                return 1
    success = flow.get("success")
    if success:
        ok, why = screen_check(rows, success)
        if not ok:
            ok, why, rows = retry_expect(st, tkey, targs, timeout, success)
        if not ok:
            took = int(time.time() - started)
            sys.stdout.write("fail %s (%ds): expected %r (%s)\n" % (name, took, success, why))
            return 1
    took = int(time.time() - started)
    tail = "" if success else ", no end-state check"
    sys.stdout.write("pass %s (%ds, %d steps%s)\n" % (name, took, len(steps), tail))
    return 0


def cmd_test_list(st, args):
    if not os.path.isdir(flows_dir()):
        sys.stdout.write("no flows; run: fp test record <name>\n")
        return 0
    names = sorted(f[:-5] for f in os.listdir(flows_dir()) if f.endswith(".json"))
    if not names:
        sys.stdout.write("no flows; run: fp test record <name>\n")
        return 0
    for name in names:
        flow = load_flow(name) or {}
        app = flow.get("app") or ""
        generated = os.path.isfile(os.path.join(app, "patrol_test", name + "_test.dart"))
        sys.stdout.write("%-20s %2d steps  %s  %s%s\n"
                         % (name, len(flow.get("steps") or []),
                            flow.get("created", "")[:10],
                            "generated" if generated else "not generated",
                            "" if flow.get("success") else "  no-success"))
    return 0


def dispatch_test(st, argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        sys.stdout.write(
            "fp test - Patrol tests, only when the user asks for one\n\n"
            "  fp test init <app>       add patrol, the patrol: section and patrol_test/\n"
            "  fp test record <name>    start recording the fp actions that follow\n"
            "  fp test stop             save the recorded flow\n"
            "  fp test replay <name>    replay on the live app (no build, keeps VM service)\n"
            "  fp test gen <name>       write patrol_test/<name>_test.dart [--widget W] [--force]\n"
            "  fp test run <name>       run it with patrol test [--verbose] [--device ID]\n"
            "  fp test list             the recorded flows\n")
        return 0
    sub, rest = argv[0], argv[1:]
    if sub == "init":
        return cmd_test_init(st, Args(rest, valued=("package", "patrol-source", "device"),
                                      boolean=("dry-run",)))
    if sub == "record":
        return cmd_test_record(st, Args(rest, valued=("success", "device", "start"),
                                        boolean=("one-off",)))
    if sub == "stop":
        return cmd_test_stop(st, Args(rest))
    if sub == "replay":
        return cmd_test_replay(st, Args(rest, valued=("uri", "i", "timeout"),
                                        boolean=("no-start-check", "no-coord-check",
                                                 "verbose")))
    if sub == "gen":
        return cmd_test_gen(st, Args(rest, valued=("widget",), boolean=("force",)))
    if sub == "run":
        return cmd_test_run(st, Args(rest, valued=("device", "timeout"), boolean=("verbose",)))
    if sub == "list":
        return cmd_test_list(st, Args(rest))
    die("unknown test command %r (fp test --help)" % sub, 2)



USAGE = """fp %s - drive a running Flutter app, cheaply

  fp use <uri|instance>      remember the app (vm-service uri from flutter run, or -i name)
  fp snap                    list the screen, numbered #1 #2 ...
  fp tap <ref>               tap a ref, print only what changed
  fp type <ref> <text>       type into a field (replaces its value)
  fp swipe <ref> <dir> [px]  drag inside an element: left right up down
  fp back                    system back
  fp key <name>              enter, tab, escape, arrows... [--modifiers control,shift]
  fp find <query>            matching lines only, from the last snapshot
  fp state [--check]         what this session remembers / is the screen the same
  fp run "<step; step>"      several actions in one command, one diff
  fp setup-app <app>         add pilot_flutter to an app and patch main() [--dry-run]
  fp test init <app>         Patrol: add patrol, the patrol: section, patrol_test/
                             [--patrol-source fork|pub] [--device ID] [--dry-run]
  fp test record <name>      Patrol: start recording the fp actions that follow
                             [--success "text"] [--one-off] [--device ID]
  fp test stop               Patrol: save the recorded flow
  fp test replay <name>      Live: replay flow on the running app (no rebuild)
  fp test gen <name>         Patrol: write patrol_test/<name>_test.dart
  fp test run <name>         Patrol: run it and print pass or fail

  selectors instead of a ref: --key K --id I --text T --type T --x X --y Y
  flags: --bounds (show boxes) --verbose (full action line) --raw (uncompacted listing)
         --no-pair (one line per element, no label folding) --ancestor KEY (repeatable)
         --uri U --i NAME --timeout S

  exit 0 ok, 1 app/connection failure, 2 usage or bad ref, 3 needs his answer
""" % VERSION


def dispatch(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        sys.stdout.write(USAGE)
        return 0
    if argv[0] in ("version", "--version"):
        sys.stdout.write("fp %s\n" % VERSION)
        return 0
    cmd, rest = argv[0], argv[1:]
    st = load_state()
    if cmd == "use":
        return cmd_use(st, Args(rest, valued=("uri", "i", "instance", "target")))
    if cmd == "snap":
        return cmd_snap(st, Args(rest, valued=("scope",),
                                 boolean=("bounds", "raw", "no-pair"),
                                 multi=("scope",)))
    if cmd == "find":
        return cmd_find(st, Args(rest, boolean=("fresh", "bounds")))
    if cmd == "state":
        return cmd_state(st, Args(rest, boolean=("check",)))
    if cmd in ("tap", "type", "swipe", "back", "key"):
        return {"tap": cmd_tap, "type": cmd_type, "swipe": cmd_swipe,
                "back": cmd_back, "key": cmd_key}[cmd](st, Args(rest, **SPECS[cmd]))
    if cmd == "run":
        return cmd_run(st, Args(rest, boolean=("bounds", "verbose")))
    if cmd == "test":
        return dispatch_test(st, rest)
    if cmd == "setup-app":
        return cmd_setup_app(st, Args(rest, valued=("package",), boolean=("dry-run",)))
    die("unknown command %r (fp --help)" % cmd, 2)


def main(argv):
    try:
        return dispatch(argv)
    except Fail as f:
        if f.msg:
            sys.stderr.write("err: %s\n" % f.msg)
        return f.code
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0
    except Exception as e:  # never a stack trace at an agent
        sys.stderr.write("err: %s: %s\n" % (type(e).__name__, e))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
