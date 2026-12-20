#!/usr/bin/env python3
"""hillclimb.py - screenshot-based web UI hillclimb for any frontend framework (React, Next.js, Vue, Svelte, vanilla HTML/CSS/JS, etc.).

Subcommands
  plan         <run-dir> [--url URL] [--screen NAME] [--criteria a,b,c] [--viewports desktop,mobile] [--themes light,dark]
  discover     <run-dir> [--url URL] [--viewport desktop] [--limit N] [--dom-file PATH]
  state        <run-dir> <list|add|remove|clear> [...]
  shots        <run-dir> <label> [--url URL] [--viewports desktop,mobile] [--themes ...] [--full-page]
  size         <image> [max-side]                     downscale an image for upload
  brief        <run-dir> <label> [--compare OLD] [--no-clip] [--strict-delta|--all-states]
  save         <run-dir> <label> [reply] [--compare OLD] [--clip]
  diff         <run-dir> <kept-round> <new-round> [--fast]
  start        <run-dir> [...]                        capture + prompt: round 0 scores, rounds >= 1 blind A/B; --label final reuses last kept
  finish       <run-dir> <label> [reply] [--clip] [--compare [REPLY]] [--skeptic REPLY] [--api ...]
  settle       <run-dir> [decision] [--list|--clear]  record settled design decisions
  preflight    <web-path> [--strict]                  0-token static web UI check
  lint         <run-dir> [--path .] [--strict]        free web design lint; writes lint.json before judging
  logs         <run-dir> [--round N]
  compare-html <run-dir> [label] [--kept N] [--summary] [--all-rounds] [--embed] [--open]
  status       <run-dir>
  next         <run-dir>
  locate       <run-dir> <label>

Exit code 3 means "decision still pending": a reply was missing or refused.
"""
import argparse
import base64
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PENDING = 3
CLI = os.environ.get("HILLCLIMB_BIN", "hillclimb")
NOISE = 1


def _use_color():
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _bold(text):
    return f"\033[1m{text}\033[0m" if _use_color() else str(text)


def _esc(val):
    return html.escape(str(val if val is not None else ""), quote=True)


def nxt(sub, root, rest=""):
    """A copy-pasteable next command. The `hc` wrapper already knows the run dir."""
    tail = "" if CLI == "hc" else f" {root}"
    return f"{CLI} {sub}{tail}" + (f" {rest}" if rest else "")


PROFILES = {
    "desktop": (1440, 900),
    "tablet": (768, 1024),
    "mobile": (390, 844),
}
DEFAULT_THEMES = ("light", "dark")
DEFAULT_VIEWPORTS = ("desktop", "mobile")


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


UNSET = "UNSET"


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(value, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def config_for(root):
    cfg = load(os.path.join(root, "config.json"))
    if cfg is None:
        print(f"WARNING: {root}/config.json is missing - run `hillclimb plan {root} --url ... --screen ... "
              f"--criteria ...` first. Falling back to unset values; the prompt will say \"{UNSET}\" "
              f"where your answers belong.", file=sys.stderr)
        return {
            "screen": UNSET, "criteria": [], "rounds": 4,
            "themes": list(DEFAULT_THEMES), "viewports": list(DEFAULT_VIEWPORTS),
            "states": [], "settled": [], "missing": True,
        }
    return cfg


def rd(root, label):
    return os.path.join(root, "rounds", label)


def parse_themes(raw, cfg=None):
    if raw:
        items = [t.strip().lower() for t in raw.split(",") if t.strip()]
        valid = [t for t in items if t in ("light", "dark")]
        if not valid:
            die(f"invalid --themes '{raw}'; use light, dark, or light,dark")
        return valid
    if cfg and cfg.get("themes"):
        return list(cfg["themes"])
    return list(DEFAULT_THEMES)


def parse_viewports(raw=None, cfg=None):
    if raw:
        items = [x.strip().lower() for x in raw.split(",") if x.strip()]
        bad = [x for x in items if x not in PROFILES]
        if bad:
            die(f"invalid viewport(s): {', '.join(bad)}; choose desktop, tablet, mobile")
        return list(dict.fromkeys(items))
    if cfg and cfg.get("viewports"):
        return list(cfg["viewports"])
    return list(DEFAULT_VIEWPORTS)


def parse_locales(raw=None, cfg=None):
    """Return fixed browser locales for every capture, preserving user-specified BCP-47 tags."""
    if raw is not None:
        values = [value.strip() for value in str(raw).split(",") if value.strip()]
    elif cfg and cfg.get("locales"):
        values = list(cfg["locales"])
    elif cfg and cfg.get("locale"):
        values = [cfg["locale"]]
    else:
        values = []
    unique = []
    seen = set()
    for value in values:
        if not re.fullmatch(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*", str(value)):
            die(f"invalid locale '{value}'; use BCP-47 tags such as en-US or ar-EG")
        normalized = str(value).replace("_", "-")
        if normalized.casefold() not in seen:
            unique.append(normalized)
            seen.add(normalized.casefold())
    return unique


def format_settled(cfg):
    raw = cfg.get("settled")
    if not raw:
        return "(none yet)"
    if isinstance(raw, list):
        return "\n".join(f"- {item}" for item in raw) if raw else "(none yet)"
    return str(raw)


def _slugify(name):
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(name or "").strip().lower()).strip("-_")
    return slug or "state"


# ---------- cross-platform clipboard helpers ----------

def _clip_copy(text):
    try:
        if sys.platform.startswith("win"):
            p = subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
                               input=text, text=True, capture_output=True)
            if p.returncode == 0:
                return True
            p = subprocess.run(["clip"], input=text.encode("utf-16le"), capture_output=True)
            return p.returncode == 0
        if sys.platform == "darwin":
            return subprocess.run(["pbcopy"], input=text, text=True, capture_output=True).returncode == 0
        for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            if shutil.which(cmd[0]):
                return subprocess.run(cmd, input=text, text=True, capture_output=True).returncode == 0
    except Exception:
        return False
    return False


def _clip_paste():
    try:
        if sys.platform.startswith("win"):
            p = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                               capture_output=True, text=True)
            if p.returncode == 0:
                return p.stdout
        elif sys.platform == "darwin":
            p = subprocess.run(["pbpaste"], capture_output=True, text=True)
            if p.returncode == 0:
                return p.stdout
        else:
            for cmd in (["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "--clipboard", "--output"]):
                if shutil.which(cmd[0]):
                    p = subprocess.run(cmd, capture_output=True, text=True)
                    if p.returncode == 0:
                        return p.stdout
    except Exception:
        pass
    die("could not read clipboard. Save the reply to a file and pass its path instead.")


# ---------- Pillow / image helpers ----------

def _has_pillow():
    try:
        from PIL import Image, ImageChops  # noqa: F401
        return True
    except ImportError:
        return False


def _collect_images(base_dir):
    found = []
    if os.path.isdir(base_dir):
        for dirpath, _, files in os.walk(base_dir):
            for name in sorted(files):
                if name.lower().endswith((".png", ".jpg", ".jpeg")):
                    full = os.path.join(dirpath, name)
                    rel = os.path.relpath(full, base_dir)
                    found.append((rel, full))
    found.sort(key=lambda x: x[0])
    return found


def _prepare_upload_dir(src_dir, dst_dir, max_side=1100, only_rels=None):
    """Create a flat upload folder with downscaled copies (<= max_side px) so originals stay untouched."""
    if os.path.isdir(dst_dir):
        shutil.rmtree(dst_dir)
    os.makedirs(dst_dir, exist_ok=True)
    imgs = _collect_images(src_dir)
    allow = {r.replace("\\", "/") for r in only_rels} if only_rels is not None else None
    out_paths = []
    use_pil = _has_pillow()
    for rel, full in imgs:
        norm_rel = rel.replace("\\", "/")
        if allow is not None and norm_rel not in allow:
            continue
        flat_name = rel.replace(os.sep, "_").replace("/", "_")
        out_path = os.path.join(dst_dir, flat_name)
        if use_pil:
            from PIL import Image
            im = Image.open(full)
            w, h = im.size
            scale = max_side / max(w, h)
            if scale < 1.0:
                im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
            im.save(out_path, optimize=True)
        else:
            shutil.copy2(full, out_path)
        out_paths.append(out_path)
    return out_paths


def _make_diff_heatmap(old_path, new_path, out_path):
    """Generate a 2-color directional pixel-diff heatmap (Red = old/moved from, Cyan = new/moved to).

    Returns (ok: bool, changed_pct: float). Full browser viewport is evaluated (no mobile status-bar crop).
    """
    if not _has_pillow():
        return False, 0.0
    try:
        from PIL import Image, ImageChops
        a = Image.open(old_path).convert("RGB")
        b = Image.open(new_path).convert("RGB")
        if a.size != b.size:
            b = b.resize(a.size, Image.BILINEAR)
        w, h = a.size

        ga = a.convert("L")
        gb = b.convert("L")
        gray_diff = ImageChops.difference(a, b).convert("L")
        changed_mask = gray_diff.point(lambda p: 255 if p > 14 else 0)

        active_pixels = max(1, w * h)
        changed_pixels = changed_mask.histogram()[255]
        changed_pct = round((changed_pixels / active_pixels) * 100.0, 1)

        sample = ga.resize((32, 32), Image.BILINEAR).tobytes()
        is_light = (sum(sample) / len(sample)) >= 128

        brighter_in_new = ImageChops.subtract(gb, ga)
        brighter_in_old = ImageChops.subtract(ga, gb)
        old_raw, new_raw = (brighter_in_new, brighter_in_old) if is_light else (brighter_in_old, brighter_in_new)

        old_alpha = ImageChops.multiply(changed_mask, old_raw.point(lambda p: 115 if p > 10 else 0))
        new_alpha = ImageChops.multiply(changed_mask, new_raw.point(lambda p: 120 if p > 10 else 0))

        either = ImageChops.lighter(old_alpha, new_alpha).point(lambda p: 255 if p > 0 else 0)
        hue_only = ImageChops.subtract(changed_mask, either).point(lambda p: 110 if p > 0 else 0)
        new_alpha = ImageChops.lighter(new_alpha, hue_only)

        dimmed = gb.point(lambda p: int(p * 0.68)).convert("RGB")
        red_layer = Image.new("RGB", (w, h), (255, 75, 75))
        cyan_layer = Image.new("RGB", (w, h), (0, 215, 190))

        out = Image.composite(red_layer, dimmed, old_alpha)
        out = Image.composite(cyan_layer, out, new_alpha)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        out.save(out_path, optimize=True)
        return True, changed_pct
    except Exception:
        return False, 0.0


# ---------- plan & settle ----------

def cmd_plan(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    themes = parse_themes(getattr(args, "themes", None))
    viewports = parse_viewports(getattr(args, "viewports", None))
    locales = parse_locales(getattr(args, "locales", None))
    if getattr(args, "locale", None):
        locales = parse_locales(args.locale)
    if os.path.exists(cfg_path):
        cfg = load(cfg_path)
        if getattr(args, "themes", None):
            cfg["themes"] = themes
        if getattr(args, "viewports", None):
            cfg["viewports"] = viewports
        if getattr(args, "url", None):
            cfg["url"] = args.url
        if getattr(args, "wait_selector", None):
            cfg["wait_selector"] = args.wait_selector
        if getattr(args, "locales", None):
            cfg["locales"] = locales
        if getattr(args, "locale", None):
            cfg["locale"] = args.locale
            cfg["locales"] = locales
        if getattr(args, "reviewer_mode", None):
            cfg["reviewer_mode"] = args.reviewer_mode
        if getattr(args, "subagent_model", None):
            cfg["subagent_model"] = args.subagent_model
        if getattr(args, "api", None):
            cfg["api_provider"] = args.api
        dump(cfg_path, cfg)
        print(f"run already planned: {root}")
    else:
        criteria = [c.strip() for c in (args.criteria or "").split(",") if c.strip()]
        cfg = {
            "screen": args.screen or "main page",
            "criteria": criteria,
            "rounds": args.rounds,
            "themes": themes,
            "viewports": viewports,
            "url": getattr(args, "url", None),
            "wait_selector": getattr(args, "wait_selector", None),
            "locale": getattr(args, "locale", None),
            "locales": locales,
            "full_page": bool(getattr(args, "full_page", False)),
            "states": [],
            "settled": [],
            "reviewer_mode": getattr(args, "reviewer_mode", None) or "manual",
            "subagent_model": getattr(args, "subagent_model", None) or "pro",
            "api_provider": getattr(args, "api", None),
            "created": now(),
            "reviewer": (
                f"isolated subagent ({getattr(args, 'subagent_model', None) or 'pro'}), fresh session, images + prompt only"
                if (getattr(args, "reviewer_mode", None) or "manual") == "subagent"
                else "external vision pass, fresh chat, one per round"
            ),
        }
        dump(cfg_path, cfg)
    os.makedirs(os.path.join(root, "shots"), exist_ok=True)
    print(f"page     : {cfg['screen']}")
    print(f"url      : {cfg.get('url') or '(not set; supply --url)'}")
    print(f"criteria : {', '.join(cfg['criteria']) or '(not set yet)'}")
    print(f"themes   : {', '.join(cfg.get('themes', DEFAULT_THEMES))}")
    print(f"viewports: {', '.join(cfg.get('viewports', DEFAULT_VIEWPORTS))}")
    configured_locales = cfg.get("locales") or ([cfg.get("locale")] if cfg.get("locale") else [])
    if configured_locales:
        print(f"locales  : {', '.join(configured_locales)}")
    print(f"states   : {len(cfg.get('states') or [])} interactive state(s)")
    reviewer_mode = cfg.get("reviewer_mode") or "manual"
    reviewer_model = cfg.get("subagent_model") or "pro"
    print(f"reviewer : {reviewer_mode}" + (f" (model: {reviewer_model})" if reviewer_mode == "subagent" else ""))
    print(f"budget   : {cfg['rounds']} rounds")
    print(f"shots go : {os.path.join(root, 'shots')}/<label>/<theme>/<viewport>.png")


def cmd_settle(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    cfg = load(cfg_path)
    if not cfg:
        die(f"no config.json in {root}; run start or plan first")
    existing = cfg.get("settled") or []
    if isinstance(existing, str):
        existing = [ln.lstrip("- ").strip() for ln in existing.splitlines() if ln.strip()]

    if args.clear:
        cfg["settled"] = []
        dump(cfg_path, cfg)
        print("cleared all settled decisions")
        return
    if args.decision:
        existing.append(args.decision.strip())
        cfg["settled"] = existing
        dump(cfg_path, cfg)
        print(f"settled #{len(existing)}: {args.decision.strip()}")
        return
    if not existing:
        print("(no settled decisions yet)")
    else:
        for idx, item in enumerate(existing, 1):
            print(f"  {idx}. {item}")


# ---------- Playwright DOM Discovery & Interactive States (0 tokens) ----------

_PLAYWRIGHT_DISCOVER = r"""const { chromium } = await import('playwright');
const cfg = JSON.parse(process.argv[1]);
const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({
    viewport: { width: cfg.width, height: cfg.height },
    deviceScaleFactor: 1,
    reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  page.setDefaultTimeout(30000);
  await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
  await page.waitForTimeout(cfg.settleMs || 700);
  const items = await page.evaluate(() => {
    const sel = 'button, a[href], [role="button"], [role="tab"], [role="menuitem"], [role="combobox"], summary, input[type="checkbox"], input[type="radio"], [aria-haspopup], [aria-expanded]';
    const nodes = Array.from(document.querySelectorAll(sel));
    const vw = Math.max(1, window.innerWidth);
    const vh = Math.max(1, window.innerHeight);
    const out = [];
    for (const el of nodes) {
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity || '1') === 0) continue;
      if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
      const rect = el.getBoundingClientRect();
      if (rect.width < 4 || rect.height < 4) continue;
      const cx = Math.round(rect.left + rect.width / 2);
      const cy = Math.round(rect.top + rect.height / 2);
      const testid = (el.getAttribute('data-testid') || el.getAttribute('data-test') || el.getAttribute('data-cy') || '').trim();
      const id = (el.id || '').trim();
      const aria = (el.getAttribute('aria-label') || el.getAttribute('title') || '').trim();
      const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80);
      out.push({
        tag: el.tagName.toLowerCase(),
        role: (el.getAttribute('role') || '').trim(),
        testid,
        id,
        aria_label: aria,
        text,
        bounds: [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)],
        center: [cx, cy],
        rel: [Number((cx / vw).toFixed(4)), Number((cy / vh).toFixed(4))],
      });
    }
    return out;
  });
  console.log(JSON.stringify({ viewport: [cfg.width, cfg.height], elements: items }));
  await context.close();
} finally { await browser.close(); }
"""


def _normalize_discovered_dom(raw_items):
    """Assign deterministic priority selectors: testid > id > aria/text > rel."""
    items = []
    seen = set()
    for e in raw_items or []:
        testid = (e.get("testid") or "").strip()
        eid = (e.get("id") or "").strip()
        aria = (e.get("aria_label") or "").strip()
        text = (e.get("text") or "").strip()
        label = aria or text
        rel = e.get("rel") or [0.5, 0.5]

        if testid:
            sel_type = "testid"
            target = testid
            selector = f'[data-testid="{testid}"]'
        elif eid:
            sel_type = "id"
            target = eid
            selector = f"#{eid}"
        elif label:
            sel_type = "text"
            target = label
            selector = f'[aria-label="{aria}"]' if aria else ""
        else:
            sel_type = "rel"
            target = f"{rel[0]},{rel[1]}"
            selector = ""

        dedup_key = (sel_type, target, round(float(rel[0]), 2), round(float(rel[1]), 2))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        items.append({
            "index": len(items) + 1,
            "sel_type": sel_type,
            "target": target,
            "selector": selector,
            "tag": e.get("tag", ""),
            "role": e.get("role", ""),
            "testid": testid,
            "id": eid,
            "aria_label": aria,
            "text": text,
            "bounds": e.get("bounds") or [0, 0, 0, 0],
            "center": e.get("center") or [0, 0],
            "rel": [round(float(rel[0]), 4), round(float(rel[1]), 4)],
        })
    return items


def cmd_discover(args):
    root = args.run_dir
    os.makedirs(root, exist_ok=True)
    dom_file = getattr(args, "dom_file", None)
    if dom_file:
        if not os.path.exists(dom_file):
            die(f"DOM JSON file not found: {dom_file}")
        raw = load(dom_file) or {}
        vp = raw.get("viewport") or [1440, 900]
        raw_elements = raw.get("elements") if isinstance(raw, dict) else raw
    else:
        cfg = config_for(root) if os.path.exists(os.path.join(root, "config.json")) else {}
        url = getattr(args, "url", None) or cfg.get("url")
        if not url:
            die('no URL configured. Pass --url "http://localhost:3000" or run `start --url ...` first.')
        if not shutil.which("node"):
            die("Node.js is required for Playwright discovery. Install Node.js 18+ and retry.")
        vp_name = (getattr(args, "viewport", None) or "desktop").lower()
        if vp_name not in PROFILES:
            die(f"invalid --viewport '{vp_name}'; choose desktop, tablet, or mobile")
        vw, vh = PROFILES[vp_name]
        options = {
            "url": url, "width": vw, "height": vh,
            "waitSelector": getattr(args, "wait_selector", None) or cfg.get("wait_selector"),
            "settleMs": 700,
        }
        try:
            proc = subprocess.run(["node", "--input-type=module", "-e", _PLAYWRIGHT_DISCOVER, json.dumps(options)],
                                  text=True, capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            die("Playwright discovery timed out after 120s; check the dev server and URL.")
        if proc.returncode:
            details = (proc.stderr or proc.stdout).strip()
            if "Cannot find package 'playwright'" in details or "ERR_MODULE_NOT_FOUND" in details:
                die("Playwright not found in this project. Run `npm install -D playwright && npx playwright install chromium`.")
            die("Playwright discovery failed:\n" + details)
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        vp = payload.get("viewport") or [vw, vh]
        raw_elements = payload.get("elements") or []

    items = _normalize_discovered_dom(raw_elements)
    out_path = os.path.join(root, "discovered.json")
    dump(out_path, {"viewport": vp, "count": len(items), "elements": items, "saved": now()})

    if not items:
        print("discover: 0 interactive elements found on page.")
        return

    limit = getattr(args, "limit", 25)
    limit = 25 if limit is None else int(limit)
    shown = items if (limit <= 0 or len(items) <= limit) else items[:limit]

    print(f"discovered {len(items)} interactive element(s) ({vp[0]}x{vp[1]}) -> {out_path}:\n")
    for item in shown:
        idx = item["index"]
        stype = item["sel_type"]
        tgt = item["target"]
        rx, ry = item["rel"]
        tag = f"[{stype:<6}]"
        if stype == "rel":
            display = f"<{item['tag']}> (unlabeled) rel=({rx}, {ry})"
        else:
            display = f'"{tgt}"  <{item["tag"]}> rel=({rx}, {ry})'
        print(f"  #{idx:<2} {tag} {display}")
    if len(shown) < len(items):
        print(f"\n  ... showing first {len(shown)} of {len(items)} elements (full list in {out_path}; pass --limit 0 to print all)")
    print("\nTo register a state (e.g. a Modal, Drawer, Dropdown, or Tab):")
    next_state_cmd = 'add "<state-name>" --pick 1 --reset escape'
    print(f"  {nxt('state', root, next_state_cmd)}")


_DESTRUCTIVE_LABEL_RE = re.compile(
    r"\b(delete|remove|logout|sign\s*out|submit|pay|purchase|transfer|send|confirm)\b|"
    r"حذف|خروج|دفع|شراء|إرسال|ارسال|تأكيد|تاكيد",
    re.I,
)


def _parse_web_locator(raw):
    value = str(raw or "").strip()
    prefix, sep, target = value.partition(":")
    prefix = prefix.lower() if sep else "text"
    target = target.strip() if sep else value
    if prefix in ("css", "selector"):
        return {"sel_type": "css", "target": target, "selector": target}
    if prefix == "testid":
        return {"sel_type": "testid", "target": target, "selector": f'[data-testid="{target}"]'}
    if prefix == "id":
        return {"sel_type": "id", "target": target, "selector": f"#{target}"}
    if prefix in ("text", "label"):
        return {"sel_type": "text", "target": target, "selector": ""}
    die(f"invalid locator '{raw}'; use css:<selector>, testid:<id>, id:<id>, or text:<label>")


def cmd_state(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    cfg = load(cfg_path)
    if not cfg:
        die(f"no config.json in {root}; run `start` or `plan` first")

    action = args.action
    states = list(cfg.get("states") or [])

    if action == "list":
        if not states:
            print("(no interactive states configured yet; run `discover` first)")
            return
        for idx, st in enumerate(states, 1):
            vp_txt = f" viewports={','.join(st['viewports'])}" if st.get("viewports") else ""
            print(f"  {idx}. {st['name']}  [{st.get('sel_type', 'css')}: {st.get('target')}]{vp_txt}  reset={st.get('reset', 'escape')}")
        return

    if action == "clear":
        cfg["states"] = []
        dump(cfg_path, cfg)
        print("cleared all interactive states")
        return

    if action == "remove":
        if not args.name:
            die("state remove requires <name>")
        slug = _slugify(args.name)
        kept_states = [s for s in states if _slugify(s.get("name")) != slug]
        if len(kept_states) == len(states):
            die(f"no state named '{args.name}'")
        cfg["states"] = kept_states
        dump(cfg_path, cfg)
        print(f"removed state: {slug}")
        return

    if action == "add":
        if not args.name:
            die("state add requires <name> (e.g. `state add filter-modal --pick 2`)")
        slug = _slugify(args.name)
        reset = (args.reset or "escape").strip()
        if reset not in ("escape", "click_again", "reload", "none") and not reset.startswith("click:"):
            die(f"invalid --reset '{reset}'; use escape, click_again, click:<selector>, reload, or none")
        wait_ms = int(args.wait_ms or 500)
        st_vps = parse_viewports(args.viewports) if getattr(args, "viewports", None) else None
        pre_clicks = [_parse_web_locator(v) for v in (getattr(args, "pre_click", None) or [])]
        fills = []
        for spec in (getattr(args, "fill", None) or []):
            selector, sep, text = str(spec).partition("=>")
            if not sep:
                selector, sep, text = str(spec).partition("=")
            selector = selector.strip()
            if not sep or not selector:
                die(f"invalid --fill '{spec}'; use CSS_SELECTOR=>TEST_VALUE (for example input[name=email]=>demo@example.test)")
            fills.append({"selector": selector, "value": text})

        sel_type = None
        target = None
        selector = ""
        rel = None

        if getattr(args, "pick", None) is not None:
            disc = load(os.path.join(root, "discovered.json"))
            if not disc or not disc.get("elements"):
                die(f"no discovered.json in {root}; run `discover` first or pass --selector / --text / --testid")
            idx = int(args.pick)
            match = next((e for e in disc["elements"] if int(e.get("index", 0)) == idx), None)
            if not match:
                die(f"element #{idx} not found in discovered.json (valid: 1..{len(disc['elements'])})")
            sel_type = match["sel_type"]
            target = match["target"]
            selector = match.get("selector") or ""
            rel = match.get("rel")
        elif getattr(args, "testid", None):
            sel_type = "testid"
            target = args.testid.strip()
            selector = f'[data-testid="{target}"]'
        elif getattr(args, "selector", None):
            sel_type = "css"
            target = args.selector.strip()
            selector = target
        elif getattr(args, "text", None):
            sel_type = "text"
            target = args.text.strip()
        else:
            die("state add needs one of: --pick N, --testid \"id\", --selector \"css\", or --text \"Label\"")

        dangerous_values = [str(target or "")] + [str(item.get("target") or "") for item in pre_clicks]
        dangerous_target = next((value for value in dangerous_values if _DESTRUCTIVE_LABEL_RE.search(value)), None)
        if dangerous_target:
            if reset in ("none", "click_again"):
                die(
                    f"safety block: '{dangerous_target}' looks destructive; --reset '{reset}' is forbidden. "
                    "Only register it when it opens a safe confirmation UI, then dismiss with escape, "
                    "reload, or a safe click:<selector>. Never activate the confirmation action."
                )
            print(
                f"SAFETY NOTE: '{dangerous_target}' looks destructive. Verify it only opens a dismissible "
                "confirmation UI; the capture must never activate the final destructive action.",
                file=sys.stderr,
            )

        entry = {
            "name": slug,
            "sel_type": sel_type,
            "target": target,
            "selector": selector,
            "reset": reset,
            "wait_ms": wait_ms,
            "pre_clicks": pre_clicks,
            "fills": fills,
        }
        if rel:
            entry["rel"] = rel
        if st_vps:
            entry["viewports"] = st_vps

        replaced = False
        for i, existing in enumerate(states):
            if _slugify(existing.get("name")) == slug:
                states[i] = entry
                replaced = True
                break
        if not replaced:
            states.append(entry)

        cfg["states"] = states
        dump(cfg_path, cfg)
        verb = "updated" if replaced else "added"
        vp_note = f" viewports={','.join(st_vps)}" if st_vps else ""
        action_note = f" pre-clicks={len(pre_clicks)} fills={len(fills)}" if pre_clicks or fills else ""
        print(f"{verb} state '{slug}': {sel_type}={target} reset={reset} wait={wait_ms}ms{vp_note}{action_note}")
        return

    die(f"unknown state action '{action}'; use list, add, remove, or clear")


# ---------- Playwright web capture (base viewports + interactive states) ----------

_PLAYWRIGHT_CAPTURE = r"""const { chromium } = await import('playwright');
const fs = await import('node:fs/promises');
const cfg = JSON.parse(process.argv[1]);

async function locateTrigger(page, st) {
  if (st.sel_type === 'testid') {
    const loc = page.getByTestId(st.target).first();
    if (await loc.count()) return loc;
  }
  if (st.selector) {
    const loc = page.locator(st.selector).first();
    if (await loc.count()) return loc;
  }
  if (st.sel_type === 'text') {
    for (const role of ['button', 'tab', 'link', 'menuitem']) {
      const byRole = page.getByRole(role, { name: st.target }).first();
      if (await byRole.count()) return byRole;
    }
    const byText = page.getByText(st.target, { exact: false }).first();
    if (await byText.count()) return byText;
  }
  return null;
}

const browser = await chromium.launch({ headless: true });
const captured = [];
const locales = (cfg.locales && cfg.locales.length) ? cfg.locales : [cfg.locale || ''];
try {
  for (const locale of locales) {
  for (const theme of cfg.themes) {
    for (const vp of cfg.viewports) {
      const context = await browser.newContext({
        viewport: { width: vp.width, height: vp.height },
        deviceScaleFactor: 1,
        colorScheme: theme,
        reducedMotion: 'reduce',
        locale: locale || undefined,
      });
      const page = await context.newPage();
      page.setDefaultTimeout(30000);
      await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
      if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
      await page.emulateMedia({ colorScheme: theme, reducedMotion: 'reduce' });
      await page.waitForTimeout(cfg.settleMs || 900);

      const dir = `${cfg.outDir}/${theme}`;
      const localeSuffix = locales.length > 1 ? `-${String(locale).replace(/_/g, '-')}` : '';
      const captureName = `${vp.name}${localeSuffix}`;
      await fs.mkdir(dir, { recursive: true });
      const basePath = `${dir}/${captureName}.png`;
      await page.screenshot({ path: basePath, fullPage: cfg.fullPage, animations: 'disabled' });
      captured.push({ file: `${theme}/${captureName}.png`, theme, viewport: vp.name, language: locale || null, state: 'default', width: vp.width, height: vp.height });
      console.log(`captured ${basePath} (${vp.width}x${vp.height}, ${theme}${locale ? `, ${locale}` : ''})`);

      for (const st of (cfg.states || [])) {
        if (st.viewports && st.viewports.length && !st.viewports.includes(vp.name)) continue;
        let setupFailed = false;
        for (const prerequisite of (st.pre_clicks || [])) {
          const preLoc = await locateTrigger(page, prerequisite);
          if (!preLoc) {
            console.error(`WARNING: ${theme}/${vp.name} state '${st.name}': prerequisite '${prerequisite.target}' not found; skipping state`);
            setupFailed = true;
            break;
          }
          await preLoc.scrollIntoViewIfNeeded().catch(() => {});
          await preLoc.click({ timeout: 8000 });
          await page.waitForTimeout(st.wait_ms || 500);
        }
        if (!setupFailed) {
          for (const fill of (st.fills || [])) {
            const field = page.locator(fill.selector).first();
            if (!(await field.count()) || (await field.getAttribute('type')) === 'password') {
              console.error(`WARNING: ${theme}/${vp.name} state '${st.name}': fill target '${fill.selector}' missing or password-type; skipping state`);
              setupFailed = true;
              break;
            }
            await field.fill(fill.value);
          }
        }
        if (setupFailed) {
          await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
          if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
          await page.waitForTimeout(500);
          continue;
        }
        const loc = await locateTrigger(page, st);
        if (loc) {
          await loc.scrollIntoViewIfNeeded().catch(() => {});
          await loc.click({ timeout: 8000 });
        } else if (st.rel && st.rel.length === 2) {
          await page.mouse.click(Math.round(st.rel[0] * vp.width), Math.round(st.rel[1] * vp.height));
        } else {
          console.error(`WARNING: ${theme}/${vp.name} state '${st.name}': trigger '${st.target}' not found, skipping`);
          continue;
        }
        await page.waitForTimeout(st.wait_ms || 500);
        const stPath = `${dir}/${captureName}-state-${st.name}.png`;
        await page.screenshot({ path: stPath, fullPage: false, animations: 'disabled' });
        captured.push({ file: `${theme}/${captureName}-state-${st.name}.png`, theme, viewport: vp.name, language: locale || null, state: `state-${st.name}`, width: vp.width, height: vp.height });
        console.log(`captured ${stPath} (state '${st.name}')`);

        const reset = st.reset || 'escape';
        if (reset === 'escape') {
          await page.keyboard.press('Escape');
          await page.waitForTimeout(350);
        } else if (reset === 'click_again') {
          if (loc) await loc.click({ timeout: 5000 }).catch(() => {});
          else if (st.rel && st.rel.length === 2) await page.mouse.click(Math.round(st.rel[0] * vp.width), Math.round(st.rel[1] * vp.height));
          await page.waitForTimeout(350);
        } else if (reset.startsWith('click:')) {
          const rSel = reset.slice(6).trim();
          await page.locator(rSel).first().click({ timeout: 5000 }).catch(() => {});
          await page.waitForTimeout(350);
        } else if (reset === 'reload') {
          await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
          if (cfg.waitSelector) await page.locator(cfg.waitSelector).first().waitFor({ state: 'visible', timeout: 30000 });
          await page.waitForTimeout(500);
        }
      }
      await context.close();
    }
  }
  }
  console.log('__MANIFEST__' + JSON.stringify(captured));
} finally { await browser.close(); }
"""


def cmd_shots(args):
    root, label = args.run_dir, args.label
    cfg = config_for(root) if os.path.exists(os.path.join(root, "config.json")) else {}
    url = getattr(args, "url", None) or cfg.get("url")
    if not url:
        die('no URL configured. First run: start --url "http://localhost:3000" ...')
    if not re.match(r"^https?://", url, re.I):
        die("URL must start with http:// or https://")
    if not shutil.which("node"):
        die("Node.js is required for Playwright capture. Install Node.js 18+ and retry.")
    themes = parse_themes(getattr(args, "themes", None), cfg)
    vp_names = parse_viewports(getattr(args, "viewports", None), cfg)
    locale_arg = getattr(args, "locales", None)
    if getattr(args, "locale", None):
        locale_arg = args.locale
    locales = parse_locales(locale_arg, cfg)
    viewports = [{"name": name, "width": PROFILES[name][0], "height": PROFILES[name][1]} for name in vp_names]
    states = cfg.get("states") or []
    out_dir = os.path.abspath(os.path.join(root, "shots", label))
    os.makedirs(out_dir, exist_ok=True)
    wait_selector = getattr(args, "wait_selector", None) or cfg.get("wait_selector")
    options = {
        "url": url, "outDir": out_dir, "themes": themes, "viewports": viewports,
        "states": states, "waitSelector": wait_selector,
        "fullPage": bool(getattr(args, "full_page", False) or cfg.get("full_page", False)),
        "locales": locales,
        "locale": locales[0] if len(locales) == 1 else None,
        "settleMs": 900,
    }
    try:
        proc = subprocess.run(["node", "--input-type=module", "-e", _PLAYWRIGHT_CAPTURE, json.dumps(options)],
                              text=True, capture_output=True, timeout=240)
    except subprocess.TimeoutExpired:
        die("Playwright capture timed out after 240 seconds; check the dev server and page load.")
    if proc.returncode:
        details = (proc.stderr or proc.stdout).strip()
        if "Cannot find package 'playwright'" in details or "ERR_MODULE_NOT_FOUND" in details:
            die("Playwright package not found from this project. Run `npm install -D playwright && npx playwright install chromium`.")
        die("Playwright capture failed:\n" + details)

    captured_images = []
    for line in proc.stdout.splitlines():
        if line.startswith("__MANIFEST__"):
            captured_images = json.loads(line[len("__MANIFEST__"):])
        else:
            print(line)
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)

    if not captured_images:
        fallback_locales = locales or [None]
        captured_images = [
            {"file": f"{theme}/{vp['name'] + ('-' + locale.replace('_', '-') if len(locales) > 1 and locale else '')}.png",
             "theme": theme, "viewport": vp["name"], "language": locale,
             "state": "default", "width": vp["width"], "height": vp["height"]}
            for locale in fallback_locales for theme in themes for vp in viewports
        ]

    manifest = {
        "label": label, "when": now(), "url": url, "themes": themes,
        "viewports": viewports, "states": [s.get("name") for s in states],
        "language": options["locale"], "languages": locales, "capture": "Playwright Chromium",
        "full_page": options["fullPage"],
        "images": captured_images,
    }
    dump(os.path.join(out_dir, "manifest.json"), manifest)


def cmd_size(args):
    from PIL import Image
    path, max_side = args.image, args.max_side
    im = Image.open(path)
    w, h = im.size
    scale = max_side / max(w, h)
    if scale < 1:
        im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    out = path.rsplit(".", 1)[0] + f"@{max(im.size)}.png"
    im.save(out, optimize=True)
    print(f"{path} {w}x{h} -> {out} {im.size[0]}x{im.size[1]}")


# ---------- fingerprints & PHANTOM guard ----------

def _content_fingerprint(png_bytes):
    return hashlib.sha256(png_bytes).hexdigest()


def _file_content_fingerprint(path):
    with open(path, "rb") as fh:
        return _content_fingerprint(fh.read())


def _theme_fingerprints(shots_dir):
    """Map theme -> one content fingerprint over that theme's images (order-independent)."""
    by_theme = {}
    for rel, full in _collect_images(shots_dir):
        parts = re.split(r"[\\/]", rel)
        theme = next((p for p in parts if p in ("light", "dark")), parts[0])
        by_theme.setdefault(theme, []).append(_file_content_fingerprint(full))
    return {t: hashlib.sha256("".join(sorted(v)).encode()).hexdigest() for t, v in by_theme.items()}


def phantom_guard(root, label, kept):
    """True when every shared theme is identical to the kept round: a change that did not land."""
    new_fp = _theme_fingerprints(os.path.join(root, "shots", label))
    old_fp = _theme_fingerprints(os.path.join(root, "shots", kept))
    shared = sorted(set(new_fp) & set(old_fp))
    changed = [t for t in shared if new_fp[t] != old_fp[t]]
    if shared and not changed:
        print(f"PHANTOM: new capture is identical to kept round {kept} \u2014 fix the build/capture before judging")
        return True
    if changed:
        print(f"changed themes vs round {kept}: {', '.join(changed)}")
    else:
        print(f"no matching themes with round {kept}; proceeding")
    return False


# ---------- blind mapping, picks, position-bias watch ----------

def round_number(label):
    m = re.match(r"(\d+)", str(label))
    return int(m.group(1)) if m else None


def mapping_for(label):
    """Odd rounds stage the new capture as A; even rounds stage it as B. Kept is the other folder."""
    n = round_number(label)
    if n is not None and n % 2 == 0:
        return {"A": "kept", "B": "new"}
    return {"A": "new", "B": "kept"}


def picks_path(root):
    return os.path.join(root, "picks.json")


def record_pick(root, label, letter):
    picks = load(picks_path(root), {}) or {}
    picks[str(label)] = letter
    dump(picks_path(root), picks)


def _pick_order(label):
    n = round_number(label)
    return (0, n, str(label)) if n is not None else (1, 0, str(label))


def bias_warning(root):
    """Zero-token bias watch: 3 decided rounds picking the same folder A/B."""
    picks = load(picks_path(root), {}) or {}
    ordered = [picks[k] for k in sorted(picks, key=_pick_order)]
    if len(ordered) >= 3 and len(set(ordered[-3:])) == 1 and ordered[-1] in ("A", "B"):
        return (f"\u26a0\ufe0f possible position bias (3 consecutive picks of folder "
                f"{ordered[-1]}) \u2014 consider a fresh reviewer session")
    return None


# ---------- brief (blind A/B + delta token filter with base theme context + auto upload resize + clipboard) ----------

def _base_rel_for(rel):
    """Map 'light/desktop-state-modal.png' -> 'light/desktop.png'."""
    norm = rel.replace("\\", "/")
    if "/" in norm:
        parent, fname = norm.rsplit("/", 1)
    else:
        parent, fname = "", norm
    stem, ext = os.path.splitext(fname)
    if "-state-" in stem:
        vp_name = stem.split("-state-", 1)[0]
        base_fname = f"{vp_name}{ext}"
        return f"{parent}/{base_fname}" if parent else base_fname
    return norm


def _select_delta_rels(kept_dir, new_dir, keep_base=True):
    """Return (selected_rels, total_count, changed_count, base_ctx_count, skipped_count)."""
    new_map = {rel.replace("\\", "/"): full for rel, full in _collect_images(new_dir)}
    old_map = {rel.replace("\\", "/"): full for rel, full in _collect_images(kept_dir)}
    all_rels = sorted(new_map.keys())
    if len(all_rels) <= 1 or not old_map:
        return all_rels, len(all_rels), len(all_rels), 0, 0

    changed = []
    for rel in all_rels:
        if rel not in old_map:
            changed.append(rel)
        elif _file_content_fingerprint(new_map[rel]) != _file_content_fingerprint(old_map[rel]):
            changed.append(rel)

    if 0 < len(changed) < len(all_rels):
        base_ctx = []
        if keep_base:
            changed_set = set(changed)
            for rel in changed:
                base_rel = _base_rel_for(rel)
                if base_rel in new_map and base_rel not in changed_set and base_rel not in base_ctx:
                    base_ctx.append(base_rel)
        selected = sorted(set(changed) | set(base_ctx))
        skipped = len(all_rels) - len(selected)
        if skipped > 0:
            return selected, len(all_rels), len(changed), len(base_ctx), skipped
    return all_rels, len(all_rels), len(changed), 0, 0


def cmd_brief(args):
    root, label = args.run_dir, args.label
    cfg = config_for(root)
    no_clip = bool(getattr(args, "no_clip", False))
    all_states = bool(getattr(args, "all_states", False))
    strict_delta = bool(getattr(args, "strict_delta", False))
    themes = cfg.get("themes") or list(DEFAULT_THEMES)
    viewports = cfg.get("viewports") or list(DEFAULT_VIEWPORTS)
    upload_root = os.path.join(root, "upload", label)

    if args.compare:
        previous = load(os.path.join(rd(root, args.compare), "verdict.json"))
        criteria = (previous or {}).get("criteria") or cfg.get("criteria") or []
        if not criteria:
            die(f"round {args.compare} has no verdict.json and config has no criteria")

        os.makedirs(rd(root, label), exist_ok=True)
        map_path = os.path.join(rd(root, label), "mapping.json")
        mapping = load(map_path)
        if not mapping:
            mapping = mapping_for(label)
            dump(map_path, mapping)

        kept_shots = os.path.join(root, "shots", args.compare)
        new_shots = os.path.join(root, "shots", label)
        only_rels = None
        skipped_count = 0
        changed_count = 0
        base_ctx_count = 0
        total_count = len(_collect_images(new_shots))
        if not all_states:
            selected_rels, total_count, changed_count, base_ctx_count, skipped_count = _select_delta_rels(
                kept_shots, new_shots, keep_base=not strict_delta,
            )
            if skipped_count > 0:
                only_rels = selected_rels

        src_for = {"kept": kept_shots, "new": new_shots}
        dir_a = os.path.join(upload_root, "A")
        dir_b = os.path.join(upload_root, "B")
        _prepare_upload_dir(src_for[mapping["A"]], dir_a, only_rels=only_rels)
        _prepare_upload_dir(src_for[mapping["B"]], dir_b, only_rels=only_rels)

        mapping_meta = dict(mapping)
        mapping_meta["staged_count"] = total_count - skipped_count
        mapping_meta["changed_count"] = changed_count if skipped_count > 0 else total_count
        mapping_meta["base_context_count"] = base_ctx_count
        mapping_meta["skipped_unchanged"] = skipped_count
        dump(map_path, mapping_meta)

        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "compare.md"), encoding="utf-8").read()
        out = os.path.join(rd(root, label), "prompt-compare.md")
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the page"))
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**" for c in criteria))
                .replace("{{SETTLED}}", format_settled(cfg)))
        open(out, "w", encoding="utf-8").write(body)
        copied = False if no_clip else _clip_copy(body)
        print(f"prompt   : {out}" + ("  [copied to clipboard]" if copied else ""))
        if skipped_count > 0:
            ctx_note = f" + {base_ctx_count} base context" if base_ctx_count else ""
            print(f"delta    : staged {total_count - skipped_count}/{total_count} capture(s) "
                  f"({changed_count} changed{ctx_note}; skipped {skipped_count} unchanged; "
                  f"pass --strict-delta or --all-states to override)")
        print(f"folder A : {os.path.abspath(dir_a)}/   (blind, sides alternated per round, resized <=1100px)")
        print(f"folder B : {os.path.abspath(dir_b)}/   (blind, sides alternated per round, resized <=1100px)")
        print(f"then     : {nxt('finish', root, f'{label} --compare --clip')}")
    else:
        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "score.md"), encoding="utf-8").read()
        os.makedirs(rd(root, label), exist_ok=True)
        if cfg.get("missing") or not cfg.get("criteria"):
            print("WARNING: no criteria on record, so the rubric in this prompt is empty.", file=sys.stderr)
        src_label = getattr(args, "shots_label", None) or label
        _prepare_upload_dir(os.path.join(root, "shots", src_label), upload_root)
        out = os.path.join(rd(root, label), "prompt.md")
        themes_summary = f"{', '.join(themes)} ({', '.join(viewports)})"
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the page"))
                .replace("{{PRODUCT}}", cfg.get("product", "(describe the web app in one line here)"))
                .replace("{{THEMES}}", themes_summary)
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**: " for c in cfg.get("criteria", [])) or "(three to five criteria)")
                .replace("{{SETTLED}}", format_settled(cfg)))
        open(out, "w", encoding="utf-8").write(body)
        copied = False if no_clip else _clip_copy(body)
        print(f"prompt : {out}" + ("  [copied to clipboard]" if copied else ""))
        print(f"attach : all images in {os.path.abspath(upload_root)}/  (resized <=1100px)")
        print(f"then   : {nxt('finish', root, f'{label} --clip')}")


# ---------- optional --api reviewer (stdlib only) with model-family guard ----------

ORCH_FAMILY = {
    "gemini": "google", "antigravity": "google", "agy": "google",
    "openai": "openai", "codex": "openai", "chatgpt": "openai",
    "claude": "anthropic", "claude-code": "anthropic", "opus": "anthropic", "sonnet": "anthropic",
}


def _call_vision_api(provider, prompt_text, image_entries, model=None, api_url=None):
    provider = provider.lower()
    orch = os.environ.get("HILLCLIMB_ORCHESTRATOR", "").strip().lower()
    if orch and ORCH_FAMILY.get(orch) == ORCH_FAMILY.get(provider):
        die(f"--api {provider} refused: HILLCLIMB_ORCHESTRATOR={orch} means the judge would share "
            "the builder's model family, which is the bias this skill exists to prevent. "
            "Pick a judge from a different maker, or unset HILLCLIMB_ORCHESTRATOR if that is wrong.")
    if provider == "gemini" and not orch:
        print("note: --api gemini - if the orchestrator agent is Gemini (e.g. Antigravity), this judge "
              "shares the builder's model; prefer --api openai/openrouter, or set "
              "HILLCLIMB_ORCHESTRATOR=gemini to make the script enforce it.")
    if provider == "gemini":
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            die("GEMINI_API_KEY environment variable is not set")
        mdl = model or os.environ.get("HILLCLIMB_API_MODEL", "gemini-2.5-flash")
        url = api_url or f"https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent?key={key}"
        parts = [{"text": prompt_text}]
        for tag, path in image_entries:
            if tag:
                parts.append({"text": f"[Image: {tag}]"})
            with open(path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode("ascii")
            mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
            parts.append({"inline_data": {"mime_type": mime, "data": b64}})
        payload = {"contents": [{"parts": parts}]}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
        except Exception as exc:
            die(f"Gemini API call failed: {exc}")

    elif provider in ("openai", "openrouter"):
        key = os.environ.get("OPENROUTER_API_KEY") if provider == "openrouter" else (
            os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
        )
        if not key:
            die("set OPENAI_API_KEY or OPENROUTER_API_KEY to use --api openai/openrouter")
        default_url = ("https://openrouter.ai/api/v1/chat/completions"
                       if (provider == "openrouter" or not os.environ.get("OPENAI_API_KEY"))
                       else "https://api.openai.com/v1/chat/completions")
        url = api_url or os.environ.get("HILLCLIMB_API_URL", default_url)
        mdl = model or os.environ.get("HILLCLIMB_API_MODEL", "gpt-4o-mini")
        content = [{"type": "text", "text": prompt_text}]
        for tag, path in image_entries:
            if tag:
                content.append({"type": "text", "text": f"[Image: {tag}]"})
            with open(path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode("ascii")
            mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
            content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
        payload = {"model": mdl, "messages": [{"role": "user", "content": content}]}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except Exception as exc:
            die(f"Vision API call failed: {exc}")
    else:
        die(f"unknown --api provider '{provider}'; use gemini, openai, or openrouter")


# ---------- save / diff / skeptic ----------

def extract_json(text):
    blocks = re.findall(r"```json\s*(.*?)```", text, re.S) or re.findall(r"```\s*(\{.*?\})\s*```", text, re.S)
    candidate = blocks[-1] if blocks else text
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(candidate[start:end + 1])
            except json.JSONDecodeError:
                pass
    return None


def validate_scores(doc, criteria):
    problems = []
    scores = doc.get("scores") or {}
    if "overall" not in scores:
        problems.append("no overall score in scores")
    for name in criteria:
        if name not in scores:
            problems.append(f"missing criterion score: {name}")
    for name, value in scores.items():
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 10:
            problems.append(f'score "{name}" is not a whole number 0-10: {value!r}')
    for finding in doc.get("findings") or []:
        if not finding.get("evidence"):
            problems.append("a finding has no evidence")
    return problems


def cmd_save(args):
    root, label = args.run_dir, args.label
    if getattr(args, "clip", False):
        text = _clip_paste()
    elif args.reply and args.reply != "-":
        text = open(args.reply, encoding="utf-8").read()
    else:
        text = sys.stdin.read()

    fname = "reply-compare.txt" if args.compare else "reply.txt"
    raw = os.path.join(rd(root, label), fname)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    open(raw, "w", encoding="utf-8").write(text)
    doc = extract_json(text)
    if doc is None:
        vfile = "compare-verdict.json" if args.compare else "verdict.json"
        dump(os.path.join(rd(root, label), vfile),
             {"complete": False, "reason": "no parseable JSON block in the reply", "saved": now()})
        print("PENDING: the reply had no JSON block. Ask for the template's Output block verbatim.")
        sys.exit(PENDING)
    cfg = config_for(root)
    if args.compare:
        previous = load(os.path.join(rd(root, args.compare), "verdict.json"))
        criteria = (previous or {}).get("criteria") or cfg.get("criteria") or []
        if not criteria:
            die(f"round {args.compare} is not complete and config has no criteria; cannot compare")
        better = doc.get("better") or {}
        problems = [f"missing {k}" for k in criteria + ["overall"] if k not in better]
        bad = {k: v for k, v in better.items() if v not in ("A", "B", "same")}
        if bad:
            problems.append(f"labels must be A, B or same: {bad}")
        if problems:
            dump(os.path.join(rd(root, label), "compare-verdict.json"),
                 {"complete": False, "reason": "; ".join(problems), "saved": now()})
            print("PENDING: " + "; ".join(problems))
            sys.exit(PENDING)
        regressions = doc.get("regressions") or []
        bad_reg = [r for r in regressions
                   if not isinstance(r, dict)
                   or r.get("worse_in") not in ("A", "B")
                   or not str(r.get("evidence") or "").strip()
                   or not str(r.get("what") or "").strip()]
        if bad_reg:
            dump(os.path.join(rd(root, label), "compare-verdict.json"),
                 {"complete": False, "reason": "regression missing evidence", "saved": now()})
            print("PENDING: regression missing evidence \u2014 re-ask with the same images")
            sys.exit(PENDING)
        mapping = load(os.path.join(rd(root, label), "mapping.json")) or {"A": "kept", "B": "new"}
        side = mapping["A"] if better["overall"] == "A" else mapping["B"] if better["overall"] == "B" else "same"
        verdict = {
            "complete": True, "kind": "compare", "against": args.compare,
            "criteria": criteria, "better": better, "better_overall": side,
            "mapping": mapping, "why": doc.get("why", ""), "regressions": regressions,
            "saved": now(),
        }
        dump(os.path.join(rd(root, label), "compare-verdict.json"), verdict)
        record_pick(root, label, better["overall"])
        print(f"blind pick: {side} (A was {mapping['A']}, B was {mapping['B']})")
        if doc.get("regressions"):
            for r in doc["regressions"]:
                print(f"  regression in {r.get('worse_in')}: {r.get('evidence')} - {r.get('what')}")
        return
    criteria = cfg.get("criteria") or [k for k in (doc.get("scores") or {}) if k != "overall"]
    problems = validate_scores(doc, criteria)
    if problems:
        dump(os.path.join(rd(root, label), "verdict.json"),
             {"complete": False, "reason": "; ".join(problems), "saved": now()})
        print("PENDING: " + "; ".join(problems))
        sys.exit(PENDING)
    verdict = {
        "complete": True, "kind": "score", "criteria": criteria,
        "scores": doc["scores"], "verdict": doc.get("verdict", ""),
        "findings": doc.get("findings", []), "strengths": doc.get("strengths", []),
        "saved": now(),
    }
    dump(os.path.join(rd(root, label), "verdict.json"), verdict)
    high = [f for f in verdict["findings"] if f.get("severity") == "high"]
    table = ", ".join(f"{k} {v}" for k, v in verdict["scores"].items())
    print(f"round {label}: {table} | {len(verdict['findings'])} findings ({len(high)} high)")
    if verdict["verdict"]:
        print(f'  "{verdict["verdict"]}"')


def complete(root, label, kind="score"):
    name = "verdict.json" if kind == "score" else "compare-verdict.json"
    v = load(os.path.join(rd(root, label), name))
    if not v or not v.get("complete"):
        return None
    return v


def cmd_diff(args):
    root = args.run_dir
    compare = complete(root, args.new, "compare")
    if not compare:
        die(f"round {args.new} has no finished blind comparison: decision pending", PENDING)
    better = compare.get("better") or {}
    mapping = compare.get("mapping") or {"A": "new", "B": "kept"}
    new_letter = "A" if mapping.get("A") == "new" else "B"
    pick = better.get("overall")
    regressions = compare.get("regressions") or []
    for r in regressions:
        print(f"regression worse in {r.get('worse_in')}: {r.get('evidence')} - {r.get('what')}")
    blocking = [r for r in regressions if r.get("worse_in") == new_letter]
    print(f"blind pick: {pick} (the new capture is folder {new_letter})")

    if pick == "same":
        _skeptic_next(root, args.new, "same", None)
        return
    if pick == new_letter and len(blocking) == 1:
        r = blocking[0]
        _skeptic_next(root, args.new, "single-regression",
                      f"{r.get('worse_in')}: {r.get('evidence')} - {r.get('what')}")
        return
    if pick == new_letter and not blocking:
        print("PASS: reviewer picked the new capture and named no regression in it -> keep")
        return
    if blocking:
        print(f"FAIL: a named regression is in the new capture ({new_letter}) -> revert")
    else:
        print("FAIL: reviewer picked the kept capture -> revert")
    sys.exit(1)


def _skeptic_next(root, label, case, regression_text):
    template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "skeptic.md"),
                    encoding="utf-8").read()
    cfg = config_for(root)
    if case == "same":
        question = ("You compared these captures of the same web page and called them equivalent. "
                    "Look harder: is there a concrete difference that matters to a real user? "
                    "Name it with evidence, or reply `nothing concrete` (leave `confirmed` empty).")
    else:
        question = ("You named one regression in the newer capture: " + (regression_text or "") +
                    ". Confirm it with evidence, or retract it and say precisely why.")
    body = (template.replace("{{SCREEN}}", cfg.get("screen", "the page"))
            .replace("{{QUESTION}}", question))
    out = os.path.join(rd(root, label), "skeptic-prompt.md")
    open(out, "w", encoding="utf-8").write(body)
    compare = load(os.path.join(rd(root, label), "compare-verdict.json")) or {}
    compare["skeptic_pending"] = True
    dump(os.path.join(rd(root, label), "compare-verdict.json"), compare)
    print(f"skeptic prompt: {out}")
    for folder in ("A", "B"):
        print(f"folder {folder} : {os.path.abspath(os.path.join(root, 'upload', label, folder))}/")
    print(f"then: {nxt('finish', root, f'{label} --skeptic reply-{label}s.txt')}")


def cmd_skeptic(root, label, reply_path):
    compare = complete(root, label, "compare")
    if not compare:
        die(f"round {label} has no finished blind comparison to follow up", PENDING)
    better = compare.get("better") or {}
    pick = better.get("overall")
    case = "same" if pick == "same" else "single-regression"

    text = _clip_paste() if reply_path == "__CLIP__" else open(reply_path, encoding="utf-8").read()
    open(os.path.join(rd(root, label), "skeptic-reply.txt"), "w", encoding="utf-8").write(text)
    doc = extract_json(text)
    if doc is None:
        dump(os.path.join(rd(root, label), "skeptic-verdict.json"),
             {"complete": False, "reason": "no parseable JSON block in the skeptic reply", "saved": now()})
        print("PENDING: the skeptic reply had no JSON block. Ask for the template's Output block verbatim.")
        sys.exit(PENDING)
    confirmed = [c for c in (doc.get("confirmed") or []) if isinstance(c, dict)]
    retracted = [r for r in (doc.get("retracted") or []) if isinstance(r, dict)]
    bad = ([c for c in confirmed if not str(c.get("evidence") or "").strip() or not str(c.get("what") or "").strip()]
           + [r for r in retracted if not str(r.get("evidence") or "").strip() or not str(r.get("why") or "").strip()])
    if bad:
        dump(os.path.join(rd(root, label), "skeptic-verdict.json"),
             {"complete": False, "reason": "skeptic evidence missing", "saved": now()})
        print("PENDING: skeptic evidence missing \u2014 re-ask with the same images")
        sys.exit(PENDING)

    dump(os.path.join(rd(root, label), "skeptic-verdict.json"),
         {"complete": True, "case": case, "confirmed": confirmed, "retracted": retracted,
          "notes": doc.get("notes", ""), "saved": now()})

    if case == "same":
        if confirmed:
            print("revert: the skeptic confirmed a regression in the newer capture")
            for c in confirmed:
                print(f"  - {c.get('evidence')}: {c.get('what')}")
        else:
            print("clean same: the skeptic named nothing concrete -> revert (tie rule)")
        decision = "reverted"
    elif confirmed:
        print("revert: the skeptic confirmed the named regression")
        for c in confirmed:
            print(f"  - {c.get('evidence')}: {c.get('what')}")
        decision = "reverted"
    else:
        print("keep: the skeptic retracted the only regression; the pick for the new capture stands")
        for r in retracted:
            print(f"  - retracted {r.get('evidence')}: {r.get('why')}")
        decision = "kept"

    compare["skeptic"] = {"case": case, "confirmed": confirmed, "retracted": retracted,
                          "notes": doc.get("notes", "")}
    compare["decision"] = decision
    compare.pop("skeptic_pending", None)
    dump(os.path.join(rd(root, label), "compare-verdict.json"), compare)
    sys.exit(0 if decision == "kept" else 1)


# ---------- orchestration (start / finish / next) ----------

def pick_label(root):
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return "0"
    if not os.path.exists(os.path.join(base, "0", "verdict.json")):
        return "0"
    n = 1
    while (os.path.exists(os.path.join(base, str(n), "verdict.json")) or
           os.path.exists(os.path.join(base, str(n), "compare-verdict.json"))):
        n += 1
    return str(n)


def last_kept(root, exclude=None):
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return None
    done = []
    for d in os.listdir(base):
        if not d.isdigit() or d == exclude:
            continue
        c = load(os.path.join(base, d, "compare-verdict.json"), {})
        v = load(os.path.join(base, d, "verdict.json"), {})
        if c.get("decision") == "kept":
            done.append(d)
        elif c.get("decision") == "reverted":
            continue
        elif c.get("complete") and c.get("better_overall") == "new":
            new_letter = "A" if (c.get("mapping") or {}).get("A") == "new" else "B"
            blocking = [r for r in (c.get("regressions") or []) if r.get("worse_in") == new_letter]
            if not blocking:
                done.append(d)
        elif not c and v.get("complete"):
            done.append(d)
    return max(done, key=int) if done else None


def _format_action(cmd):
    return (
        f"\n{_bold('--- ACTION REQUIRED from you (one step) ---')}\n"
        " 1. Open a NEW chat in another model window (a different model, not this agent).\n"
        " 2. Attach the resized images from the folder above, and paste (already on your clipboard!).\n"
        " 3. Copy its reply, then run:\n\n"
        f"    {_bold(cmd)}\n"
    )


def _format_subagent_action(root, label, is_compare, subagent_model):
    prompt_file = os.path.abspath(os.path.join(
        rd(root, label), "prompt-compare.md" if is_compare else "prompt.md"
    ))
    reply_file = os.path.abspath(os.path.join(
        rd(root, label), "subagent-compare-reply.json" if is_compare else "subagent-reply.json"
    ))
    upload_dir = os.path.abspath(os.path.join(root, "upload", label))
    finish_cmd = nxt(
        "finish", root,
        f"{label} --compare {reply_file}" if is_compare else f"{label} {reply_file}",
    )
    lines = [
        f"\n{_bold('--- SUBAGENT REVIEWER DISPATCH (isolated fresh session) ---')}",
        "  reviewer_mode  : subagent",
        f"  subagent_model : {subagent_model or 'pro'}",
        f"  prompt_file    : {prompt_file}",
    ]
    if is_compare:
        lines.append(f"  folder_A       : {os.path.join(upload_dir, 'A')}")
        lines.append(f"  folder_B       : {os.path.join(upload_dir, 'B')}")
    else:
        lines.append(f"  images_dir     : {upload_dir}")
    lines.extend([
        f"  save_reply_to  : {reply_file}",
        "  isolation_rule : fresh subagent per pass; give it ONLY the prompt and listed images (NO source, diff, round number, or hints).",
        f"  then           : {_bold(finish_cmd)}\n",
    ])
    return "\n".join(lines)


def cmd_start(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    label_hint = getattr(args, "label", None)
    if not os.path.exists(cfg_path):
        if not (args.screen and args.criteria and (args.url or args.manual)):
            die('first run needs --url "http://localhost:3000", --screen "..." and --criteria "a,b,c" (or --manual).')
        cmd_plan(argparse.Namespace(
            run_dir=root, screen=args.screen, criteria=args.criteria,
            rounds=args.rounds, themes=args.themes, url=args.url,
            viewports=args.viewports, wait_selector=args.wait_selector,
            full_page=args.full_page, locale=getattr(args, "locale", None),
            locales=getattr(args, "locales", None),
            reviewer_mode=getattr(args, "reviewer_mode", None),
            subagent_model=getattr(args, "subagent_model", None),
            api=getattr(args, "api", None),
        ))
        print()
    else:
        cfg = load(cfg_path)
        changed = False
        for key, value in (("url", args.url), ("wait_selector", args.wait_selector),
                           ("locale", getattr(args, "locale", None)),
                           ("reviewer_mode", getattr(args, "reviewer_mode", None)),
                           ("subagent_model", getattr(args, "subagent_model", None)),
                           ("api_provider", getattr(args, "api", None))):
            if value is not None and cfg.get(key) != value:
                cfg[key] = value
                changed = True
        if getattr(args, "locales", None):
            cfg["locales"] = parse_locales(args.locales)
            cfg["locale"] = None
            changed = True
        elif getattr(args, "locale", None):
            cfg["locales"] = parse_locales(args.locale)
            changed = True
        if args.themes:
            cfg["themes"] = parse_themes(args.themes)
            changed = True
        if args.viewports:
            cfg["viewports"] = parse_viewports(args.viewports)
            changed = True
        if args.full_page and not cfg.get("full_page"):
            cfg["full_page"] = True
            changed = True
        if (getattr(args, "reviewer_mode", None) in ("manual", "subagent")
                and not getattr(args, "api", None) and cfg.get("api_provider")):
            cfg["api_provider"] = None
            changed = True
        if changed:
            dump(cfg_path, cfg)

    cfg = load(cfg_path, {})
    eff_reviewer_mode = getattr(args, "reviewer_mode", None) or cfg.get("reviewer_mode") or "manual"
    eff_subagent_model = getattr(args, "subagent_model", None) or cfg.get("subagent_model") or "pro"
    explicit_non_api = getattr(args, "reviewer_mode", None) in ("manual", "subagent")
    eff_api_provider = getattr(args, "api", None) or (None if explicit_non_api else cfg.get("api_provider"))
    if eff_reviewer_mode == "api" and not eff_api_provider:
        die("reviewer-mode api needs a provider: pass --api gemini|openai|openrouter")

    label = str(label_hint or pick_label(root))
    is_final = label == "final"
    is_baseline = label in ("0", "review")

    if not is_final:
        cmd_lint(argparse.Namespace(run_dir=root, path=getattr(args, "lint_path", None) or ".",
                                    strict=bool(getattr(args, "strict", False))))
        print()

    if is_final:
        print("--final: reusing the last kept captures; no new capture")
    elif getattr(args, "manual", False):
        print(f"--manual: using the images already in {os.path.join(root, 'shots', label)}/")
    else:
        cmd_shots(argparse.Namespace(
            run_dir=root, label=label, url=args.url, themes=args.themes,
            viewports=args.viewports, wait_selector=args.wait_selector,
            full_page=args.full_page, locale=getattr(args, "locale", None),
            locales=getattr(args, "locales", None),
        ))
    print()

    no_clip = args.no_clip or bool(eff_api_provider) or eff_reviewer_mode == "subagent"
    all_states = bool(getattr(args, "all_states", False))
    strict_delta = bool(getattr(args, "strict_delta", False))

    if not is_final and not is_baseline:
        kept = args.kept or last_kept(root, exclude=label)
        if not kept or kept == label:
            die(f"round {label} needs a kept round to compare against; run the baseline first")
        if phantom_guard(root, label, kept):
            sys.exit(PENDING)
        cmd_brief(argparse.Namespace(
            run_dir=root, label=label, compare=kept, no_clip=no_clip,
            all_states=all_states, strict_delta=strict_delta,
        ))
        if eff_api_provider:
            _run_api_compare(root, label, kept, eff_api_provider, args.api_model, args.api_url, fast=True)
            return
        if eff_reviewer_mode == "subagent":
            print(_format_subagent_action(root, label, True, eff_subagent_model))
            return
        print(_format_action(f"{nxt('finish', root, f'{label} --compare --clip')}"))
        return

    shots_label = None
    if is_final:
        shots_label = args.kept or last_kept(root, exclude=label)
        if not shots_label:
            die("--final needs a kept round; run at least one judged round first")
    cmd_brief(argparse.Namespace(
        run_dir=root, label=label, compare=None, no_clip=no_clip,
        shots_label=shots_label, all_states=all_states, strict_delta=strict_delta,
    ))
    if eff_api_provider:
        prompt_path = os.path.join(rd(root, label), "prompt.md")
        prompt_text = open(prompt_path, encoding="utf-8").read()
        imgs = [(rel, full) for rel, full in _collect_images(os.path.join(root, "upload", label))]
        print(f"\ncalling {eff_api_provider} vision API ({len(imgs)} image(s))...")
        reply_text = _call_vision_api(eff_api_provider, prompt_text, imgs, args.api_model, args.api_url)
        reply_file = os.path.join(rd(root, label), "api-reply.txt")
        open(reply_file, "w", encoding="utf-8").write(reply_text)
        cmd_finish(argparse.Namespace(
            run_dir=root, label=label, reply=reply_file, compare=None, clip=False,
            kept=args.kept, fast=False, api=eff_api_provider, api_model=args.api_model, api_url=args.api_url,
            no_clip=True, all_states=all_states, strict_delta=strict_delta,
        ))
        return

    if eff_reviewer_mode == "subagent":
        print(_format_subagent_action(root, label, False, eff_subagent_model))
        return
    print(_format_action(f"{nxt('finish', root, f'{label} --clip')}"))


def _run_api_compare(root, label, kept, provider, model, api_url, fast=False):
    prompt_path = os.path.join(rd(root, label), "prompt-compare.md")
    prompt_text = open(prompt_path, encoding="utf-8").read()
    imgs = []
    for folder in ("A", "B"):
        for rel, full in _collect_images(os.path.join(root, "upload", label, folder)):
            imgs.append((f"folder {folder} / {rel}", full))
    print(f"\ncalling {provider} vision API for blind A/B ({len(imgs)} image(s))...")
    reply_text = _call_vision_api(provider, prompt_text, imgs, model, api_url)
    reply_file = os.path.join(rd(root, label), "api-compare-reply.txt")
    open(reply_file, "w", encoding="utf-8").write(reply_text)
    cmd_save(argparse.Namespace(run_dir=root, label=label, reply=reply_file, compare=kept, clip=False))
    print()
    cmd_diff(argparse.Namespace(run_dir=root, kept=kept, new=label, fast=fast))


def cmd_finish(args):
    root, label = args.run_dir, args.label
    use_clip = bool(getattr(args, "clip", False))
    fast = bool(getattr(args, "fast", False))
    is_compare = args.compare is not None

    if getattr(args, "skeptic", None):
        cmd_skeptic(root, label, args.skeptic)
        return

    if is_compare:
        kept = args.kept or last_kept(root, exclude=label)
        if not kept or kept == label:
            die(f"no kept round to compare round {label} against; pass --kept <round>")
        comp_reply = None if args.compare == "__CLIP__" else args.compare
        if not comp_reply and not use_clip:
            die("give the compare reply file or pass --clip: hc finish <round> --compare --clip")
        cmd_save(argparse.Namespace(run_dir=root, label=label, reply=comp_reply, compare=kept, clip=use_clip and not comp_reply))
        print()
        cmd_diff(argparse.Namespace(run_dir=root, kept=kept, new=label, fast=fast))
        return

    if args.reply or use_clip:
        cmd_save(argparse.Namespace(run_dir=root, label=label, reply=args.reply, compare=None, clip=use_clip and not args.reply))
        print()
    else:
        die("give the reply file or pass --clip: hc finish <round> --clip")

    if label == "final":
        print(f"final score stored: {os.path.join(rd(root, label), 'verdict.json')}")
        print(f"next: {nxt('status', root)}     # then write the final report or run `hc html --open`")
        return
    if label in ("0", "review"):
        print(f"next: {nxt('start', root)}     # change the design, then capture round 1")
        return
    print(f"next: {nxt('start', root)}")


def cmd_next(args):
    root = args.run_dir
    if not os.path.exists(os.path.join(root, "config.json")):
        print(nxt('start', root, '--url "http://localhost:3000" --screen "<page name>" --criteria "visual-hierarchy,responsive-layout,readability"'))
        return
    rounds = os.path.join(root, "rounds")
    labels = os.listdir(rounds) if os.path.isdir(rounds) else []
    pending = []
    for d in sorted(labels):
        v = load(os.path.join(rounds, d, "verdict.json"), {})
        c = load(os.path.join(rounds, d, "compare-verdict.json"), {})
        if v.get("complete") is False or c.get("complete") is False:
            pending.append(d)
    if pending:
        d = pending[0]
        if load(os.path.join(rounds, d, "compare-verdict.json")):
            print(nxt("finish", root, f"{d} --compare --clip") + "   # the last compare reply was missing or refused")
        else:
            print(nxt("finish", root, f"{d} --clip") + "   # the last reply was missing or refused")
        return
    for d in sorted(labels):
        if load(os.path.join(rounds, d, "compare-verdict.json"), {}).get("skeptic_pending"):
            print(nxt("finish", root, f"{d} --skeptic reply-{d}s.txt") + "   # contested round: skeptic follow-up")
            return
    if "0" not in labels or not load(os.path.join(rounds, "0", "verdict.json"), {}).get("complete"):
        print(nxt("start", root))
        return
    label = pick_label(root)
    if not os.path.isdir(os.path.join(root, "shots", label)):
        print(nxt("start", root))
        return
    kept = last_kept(root, exclude=label)
    if kept and kept != label and not os.path.exists(os.path.join(rounds, label, "compare-verdict.json")):
        print(nxt("finish", root, f"{label} --compare --clip"))
        return
    print(nxt("status", root))


# ---------- 0-token framework-agnostic web preflight & design lint ----------

WEB_EXTS = {".html", ".htm", ".css", ".scss", ".sass", ".less", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx", ".mdx", ".vue", ".svelte", ".astro"}
WEB_SKIP = {"node_modules", ".next", "dist", "build", "out", "coverage", ".git", ".nuxt", ".output", ".svelte-kit", "storybook-static", ".web-hillclimb"}
WEB_THEME_WHITELIST = re.compile(r"theme|tokens|variables|tailwind\.config", re.I)

WEB_LINT_CHECKS = [
    ("hidden-focus", re.compile(r"outline\s*:\s*(?:none|0)(?:\s*;|\s*!important)", re.I),
     "Focus outline removed; provide a visible :focus-visible ring."),
    ("fixed-wide-layout", re.compile(r"(?:^|[\s;{])(?:width|min-width)\s*:\s*(?:[4-9]\d{2}|\d{4,})px", re.I),
     "Fixed pixel width >= 400px may overflow mobile viewports; prefer max-width / responsive sizing."),
    ("small-text", re.compile(r"font-size\s*:\s*(?:[0-9]|1[0-1])px\b", re.I),
     "Fixed font-size < 12px hurts readability; verify zoom and responsive typography."),
    ("image-alt", re.compile(r"<(?:img|Image)\b(?![^>]*\balt\s*=)[^>]*>", re.I),
     "<img> / Next.js <Image> appears to lack an alt attribute; add descriptive alt or alt=\"\" for decorative imagery."),
]
WEB_MOTION_RE = re.compile(r"@keyframes|transition\s*:|animation\s*:", re.I)
WEB_REDUCED_MOTION_RE = re.compile(r"prefers-reduced-motion|motion-reduce:", re.I)


def _web_files(target):
    if not target or not os.path.exists(target):
        return []
    if os.path.isfile(target):
        return [target] if os.path.splitext(target)[1].lower() in WEB_EXTS else []
    found = []
    for dp, dirs, names in os.walk(target):
        dirs[:] = [d for d in dirs if d not in WEB_SKIP and not d.startswith(".")]
        for name in sorted(names):
            if os.path.splitext(name)[1].lower() in WEB_EXTS:
                found.append(os.path.join(dp, name))
    return found


def cmd_lint(args):
    root = args.run_dir
    # Scan the project root by default so vanilla entry points and Next.js `app/`/`pages/`
    # are included even when the project has no `src/` directory. Build output and dependencies
    # are excluded by WEB_SKIP.
    path = getattr(args, "path", None) or "."
    files = _web_files(path)
    findings = []
    saw_motion = False
    saw_reduced_motion = False

    for fp in files:
        try:
            text = Path(fp).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if WEB_MOTION_RE.search(text):
            saw_motion = True
        if WEB_REDUCED_MOTION_RE.search(text):
            saw_reduced_motion = True
        whitelisted = bool(WEB_THEME_WHITELIST.search(fp))
        lines = text.splitlines()
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith(("//", "/*", "*")):
                continue
            for code, rx, msg in WEB_LINT_CHECKS:
                if whitelisted and code in ("small-text", "fixed-wide-layout"):
                    continue
                if rx.search(line):
                    findings.append((fp, idx, code, "suspect", msg))
        if os.path.splitext(fp)[1].lower() in (".html", ".htm"):
            if 'name="viewport"' not in text and "name='viewport'" not in text:
                findings.append((fp, 1, "viewport-meta", "suspect",
                                 "HTML entry point missing <meta name=\"viewport\"> tag."))

    if saw_motion and not saw_reduced_motion:
        findings.append((path, 0, "reduced-motion", "warning",
                         "animations/transitions found without prefers-reduced-motion / motion-reduce handling."))

    suspects = [f for f in findings if f[3] == "suspect"]
    warnings = [f for f in findings if f[3] != "suspect"]
    if findings:
        print(f"lint: {len(files)} web file(s), {len(suspects)} suspect(s), {len(warnings)} warning(s)")
        for fp, lineno, check, level, msg in findings:
            where = f"{fp}:{lineno}" if lineno else fp
            print(f"  [{level:<7}] {check:<17} {where}")
            print(f"            {msg}")
    else:
        print(f"lint OK: checked {len(files)} web file(s), no suspects.")

    dump(os.path.join(root, "lint.json"), {
        "path": path, "files": len(files), "suspects": len(suspects),
        "findings": [{"file": fp, "line": lineno, "check": check, "level": level, "message": msg}
                     for fp, lineno, check, level, msg in findings],
        "saved": now(),
    })
    if getattr(args, "strict", False) and suspects:
        die(f"lint --strict: {len(suspects)} suspect(s); fix them before capturing", 1)


def cmd_preflight(args):
    target = args.target
    files = _web_files(target)
    if not files:
        die(f"preflight: no web files found under {target}")
    issues = []
    for fp in files:
        text = Path(fp).read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(text.splitlines(), 1):
            for code, rx, msg in WEB_LINT_CHECKS:
                if rx.search(line):
                    issues.append((fp, idx, code, msg))
        if os.path.splitext(fp)[1].lower() in (".html", ".htm"):
            if 'name="viewport"' not in text and "name='viewport'" not in text:
                issues.append((fp, 1, "viewport-meta", "HTML entry point has no viewport meta tag."))
    if not issues:
        print(f"preflight OK: checked {len(files)} web file(s), 0 heuristic warnings.")
        return
    print(f"preflight: {len(issues)} heuristic warning(s) across {len(files)} file(s):\n")
    for path, lineno, code, msg in issues:
        print(f"  [{code:<17}] {path}:{lineno}\n                     {msg}")
    if args.strict:
        sys.exit(1)


# ---------- reporting views (logs + compare-html with Summary Mode, Timeline & Interactive Comparator) ----------

def round_rows(root):
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return []
    rows = []

    def natural(name):
        if name == "final":
            return (2, 0, name)
        m = re.match(r"(\d+)(.*)$", name)
        return (0, int(m.group(1)), m.group(2)) if m else (1, 0, name)

    for d in sorted(os.listdir(base), key=natural):
        score = load(os.path.join(base, d, "verdict.json"))
        comp = load(os.path.join(base, d, "compare-verdict.json"))
        rows.append({"label": d, "score": score, "compare": comp})
    return rows


def state_of(row):
    if row["score"] and row["score"].get("complete") is False:
        return "pending"
    if row["compare"] and row["compare"].get("complete"):
        c = row["compare"]
        if c.get("skeptic_pending"):
            return "pending"
        if c.get("decision"):
            return c["decision"]
        pick = c.get("better_overall")
        new_letter = "A" if (c.get("mapping") or {}).get("A") == "new" else "B"
        blocking = [r for r in (c.get("regressions") or []) if r.get("worse_in") == new_letter]
        if pick == "new" and blocking:
            return "reverted"
        return {"new": "kept", "kept": "reverted", "same": "reverted"}.get(pick, pick or "?")
    if row["score"] and row["score"].get("complete"):
        return "scored"
    return "empty"


SEV_ORDER = {"high": 0, "medium": 1, "low": 2}


def cmd_logs(args):
    root = args.run_dir
    cfg = config_for(root)
    rows = round_rows(root)
    if args.round:
        rows = [r for r in rows if r["label"] == args.round]
        if not rows:
            die(f"no round {args.round} in {root}")
    if not rows:
        print("no rounds yet")
        return
    criteria = cfg.get("criteria") or next(
        (r["score"]["criteria"] for r in rows if r["score"] and r["score"].get("criteria")), [])

    head = ["round", "state"] + criteria + ["overall", "pick"]
    widths = [max(len(h), 6) for h in head]

    def line(cells):
        return "  ".join(str(c).ljust(w) for c, w in zip(cells, widths))

    print(line(head))
    print("-" * (sum(widths) + 2 * (len(widths) - 1)))
    previous = {}
    for r in rows:
        s = r["score"] if r["score"] and r["score"].get("complete") else {}
        scores = s.get("scores", {})
        cells = [r["label"], state_of(r)]
        is_repeat = bool(r["label"]) and r["label"][-1].isalpha() and r["label"][0].isdigit()
        for c in criteria:
            v = scores.get(c)
            delta = ""
            if not is_repeat and c in previous and isinstance(v, int):
                d = v - previous[c]
                if d:
                    delta = f" ({'+' if d > 0 else ''}{d})"
            cells.append(f"{v if v is not None else '-'}{delta}")
        cells.append(scores.get("overall", "-"))
        cells.append((r["compare"] or {}).get("better_overall", "-"))
        print(line(cells))
        if scores and not is_repeat:
            previous = {k: v for k, v in scores.items() if isinstance(v, int)}
    print(f"budget: {cfg.get('rounds')} rounds")
    warn = bias_warning(root)
    if warn:
        print(warn)
    verbose = not args.round
    print()
    for r in rows:
        if verbose:
            print(f"\n{_bold('round ' + str(r['label']))}  ({state_of(r)})")
        s = r["score"] or {}
        if s.get("verdict"):
            print(f'  "{s["verdict"]}"')
        comp = r["compare"] or {}
        if comp.get("why"):
            print(f'  blind pick {comp.get("better_overall")}: {comp.get("why")}')
        for f in sorted(s.get("findings", []), key=lambda f: SEV_ORDER.get(f.get("severity"), 3)):
            print(f"  [{f.get('severity','?'):<6}] {f.get('criterion','?')}: {f.get('defect','')}")
            print(f"           where: {f.get('evidence','')}")
            print(f"           fix:   {f.get('fix','')}")
        for reg in comp.get("regressions", []):
            print(f"  [regression in {reg.get('worse_in')}] {reg.get('evidence')}: {reg.get('what')}")
        sk = comp.get("skeptic")
        if sk:
            print(f"  skeptic ({sk.get('case')}): {len(sk.get('confirmed') or [])} confirmed, "
                  f"{len(sk.get('retracted') or [])} retracted")
    open_round = None
    for r in rows:
        if state_of(r) in ("kept", "scored") and r["score"] and r["score"].get("findings"):
            open_round = r
    if open_round and not args.round:
        findings = open_round["score"]["findings"]
        if findings:
            print(f"\n{_bold('still open after round ' + str(open_round['label']))}: {len(findings)} finding(s)")


CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body { margin: 0; padding: 24px; font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
       background: #0f1115; color: #e8eaee; max-width: 1440px; margin-inline: auto; }
h1 { font-size: 22px; margin: 0 0 6px; }
h2 { font-size: 14px; text-transform: uppercase; letter-spacing: .07em; color: #9aa3b2; margin: 30px 0 12px; border-bottom: 1px solid #252a34; padding-bottom: 6px; }
h3 { font-size: 15px; margin: 18px 0 8px; color: #d5dae3; }
.meta { color: #9aa3b2; font-size: 13px; margin-bottom: 12px; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 18px; }
.grid.cols3 { grid-template-columns: repeat(3, 1fr); }
figure { margin: 0; background: #171a21; border: 1px solid #252a34; border-radius: 10px; overflow: hidden; }
figure img { display: block; width: 100%; height: auto; background: #000; }
figure img.lb-zoomable { cursor: zoom-in; }
figcaption { padding: 8px 10px; font-size: 12px; color: #9aa3b2; border-bottom: 1px solid #252a34; display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; }
table { border-collapse: collapse; width: 100%; font-size: 14px; background: #171a21; border-radius: 10px; overflow: hidden; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid #252a34; vertical-align: top; }
th { color: #9aa3b2; font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; background: #13161c; }
.pill { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; text-transform: uppercase; }
.high { background: #4c1d1d; color: #ffb4b4; } .medium { background: #4a3512; color: #ffd79a; }
.low { background: #1e3547; color: #a8d8ff; }
.kept { background: #12351f; color: #8ff0b0; } .reverted { background: #3b1a1f; color: #ffb0b8; }
.scored, .pending, .empty { background: #23272f; color: #c2c9d4; }
.card { background: #171a21; border: 1px solid #252a34; border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
.card b { color: #fff; } .where { color: #8d96a5; font-size: 13px; margin-top: 4px; }
.badge-state { background: #222938; color: #8ab4f8; padding: 2px 7px; border-radius: 6px; font-size: 11px; font-weight: 600; }
.cmp-tabs { display: inline-flex; gap: 4px; }
.cmp-tab { background: #23272f; color: #c2c9d4; border: 1px solid #323846; border-radius: 6px; padding: 2px 8px; font-size: 11px; font-weight: 600; cursor: pointer; }
.cmp-tab.active { background: #2d5be3; border-color: #4c78f5; color: #fff; }
.cmp-pct { font-size: 11px; color: #9aa3b2; }
.cmp-pane { display: none; position: relative; }
.cmp-pane.active { display: block; }
.cmp-slider-wrap { position: relative; overflow: hidden; user-select: none; }
.cmp-slider-wrap .cmp-before { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; clip-path: inset(0 calc(100% - var(--pos, 50%)) 0 0); pointer-events: none; }
.cmp-divider { position: absolute; top: 0; bottom: 0; left: var(--pos, 50%); width: 2px; background: #fff; box-shadow: 0 0 8px rgba(0,0,0,.85); pointer-events: none; transform: translateX(-1px); }
.cmp-divider::after { content: "◀ ▶"; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); background: rgba(15,17,21,.9); color: #fff; border: 1px solid #fff; border-radius: 999px; font-size: 10px; padding: 3px 6px; white-space: nowrap; }
.cmp-range { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: ew-resize; z-index: 3; }
.cmp-tag { position: absolute; top: 8px; padding: 2px 7px; border-radius: 5px; font-size: 10px; font-weight: 700; background: rgba(15,17,21,.78); color: #fff; pointer-events: none; z-index: 2; }
.cmp-tag.left { left: 8px; } .cmp-tag.right { right: 8px; }
.cmp-hold-wrap { position: relative; cursor: pointer; user-select: none; }
.cmp-hold-wrap .cmp-hold-before { display: none; }
.cmp-hold-wrap.showing-before .cmp-hold-after { display: none; }
.cmp-hold-wrap.showing-before .cmp-hold-before { display: block; }
.cmp-hold-hint { position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%); background: rgba(15,17,21,.82); color: #e8eaee; padding: 3px 10px; border-radius: 999px; font-size: 11px; pointer-events: none; }
.diff-legend { display: flex; gap: 12px; padding: 6px 10px; font-size: 11px; color: #9aa3b2; background: #13161c; border-top: 1px solid #252a34; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }
.dot-old { background: #ff4b4b; } .dot-new { background: #00d7be; }
#lightbox { display: none; position: fixed; inset: 0; background: rgba(0,0,0,.88); z-index: 9999; align-items: center; justify-content: center; padding: 24px; cursor: zoom-out; }
#lightbox.open { display: flex; }
#lightbox img { max-width: 95vw; max-height: 92vh; border-radius: 8px; box-shadow: 0 10px 40px rgba(0,0,0,.6); }
"""

LIGHTBOX_JS = """
<div id="lightbox" onclick="this.classList.remove('open')"><img id="lb-img" src="" alt="zoom"></div>
<script>
document.querySelectorAll('figure img.lb-zoomable').forEach(img => {
  img.addEventListener('click', () => {
    document.getElementById('lb-img').src = img.src;
    document.getElementById('lightbox').classList.add('open');
  });
});
document.querySelectorAll('.cmp-card').forEach(card => {
  const tabs = card.querySelectorAll('.cmp-tab');
  const panes = card.querySelectorAll('.cmp-pane');
  tabs.forEach(btn => {
    btn.addEventListener('click', () => {
      const mode = btn.dataset.mode;
      tabs.forEach(t => t.classList.toggle('active', t === btn));
      panes.forEach(p => p.classList.toggle('active', p.dataset.mode === mode));
    });
  });
  const range = card.querySelector('.cmp-range');
  const wrap = card.querySelector('.cmp-slider-wrap');
  if (range && wrap) {
    range.addEventListener('input', () => wrap.style.setProperty('--pos', range.value + '%'));
  }
  const hold = card.querySelector('.cmp-hold-wrap');
  if (hold) {
    const showBefore = () => hold.classList.add('showing-before');
    const showAfter = () => hold.classList.remove('showing-before');
    hold.addEventListener('pointerdown', showBefore);
    hold.addEventListener('pointerup', showAfter);
    hold.addEventListener('pointerleave', showAfter);
    hold.addEventListener('pointercancel', showAfter);
  }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.getElementById('lightbox').classList.remove('open');
});
</script>
"""


def _format_capture_title(rel):
    """Turn 'light/desktop-state-filter-modal.png' into ('light', 'desktop · State: filter-modal')."""
    norm = rel.replace("\\", "/")
    parts = norm.split("/")
    theme = parts[0] if len(parts) > 1 else "default"
    stem = os.path.splitext(parts[-1])[0]
    if "-state-" in stem:
        vp, st = stem.split("-state-", 1)
        return theme, f"{vp} · State: {st}"
    return theme, f"{stem} · Base Page"


def _is_climb_complete(rows, budget):
    if "final" in rows:
        return True
    decided = [r for lbl, r in rows.items() if lbl.isdigit() and lbl != "0" and state_of(r) in ("kept", "reverted")]
    return len(decided) >= max(1, int(budget or 4))


def cmd_compare_html(args):
    root = args.run_dir
    all_rows = round_rows(root)
    rows = {r["label"]: r for r in all_rows}
    if not rows:
        die(f"no rounds in {root}")
    cfg = config_for(root)

    explicit_label = getattr(args, "label", None)
    force_summary = bool(getattr(args, "summary", False))
    auto_summary = (explicit_label is None) and _is_climb_complete(rows, cfg.get("rounds", 4))
    is_summary = force_summary or auto_summary

    if is_summary:
        kept = args.kept or ("0" if "0" in rows else all_rows[0]["label"])
        target_label = explicit_label if (explicit_label and explicit_label != "final") else (last_kept(root) or kept)
        html_path = os.path.join(root, "review-summary.html")
        title_text = f"{cfg.get('screen')} — Full Climb Summary (Baseline {kept} vs Final {target_label})"
    else:
        target_label = explicit_label or all_rows[-1]["label"]
        if target_label not in rows:
            die(f"no round {target_label} in {root}")
        kept = args.kept or last_kept(root, exclude=target_label)
        html_path = os.path.join(root, f"review-{target_label}.html")
        title_text = f"{cfg.get('screen')} — round {target_label}"

    prev = rows.get(kept) if kept else None
    target_row = rows.get(target_label) or {}

    new_imgs = dict(_collect_images(os.path.join(root, "shots", target_label)))
    old_imgs = dict(_collect_images(os.path.join(root, "shots", kept))) if kept else {}
    pairs = sorted(set(new_imgs) | set(old_imgs))
    has_cmp = bool(kept)
    has_pillow = _has_pillow()

    parts = [f"<!doctype html><meta charset='utf-8'><title>{_esc(title_text)}</title><style>{CSS}</style>"]
    parts.append(f"<h1>{_esc(title_text)}</h1>")
    state = "summary" if is_summary else state_of(target_row)
    pill_cls = "kept" if is_summary else state
    parts.append(f"<div class='meta'>mode <span class='pill {_esc(pill_cls)}'>{_esc(state)}</span>")
    if kept:
        parts.append(f" · baseline/kept: <b>round {_esc(kept)}</b> vs candidate: <b>round {_esc(target_label)}</b>")
    warning = bias_warning(root)
    if warning:
        parts.append(f" · <span style='color:#ffb4b4'>{_esc(warning)}</span>")
    parts.append("</div>")

    base_score_doc = (rows.get("0") or {}).get("score") if is_summary else (prev.get("score") if prev else None)
    final_score_doc = (rows.get("final") or {}).get("score") if (is_summary and "final" in rows) else target_row.get("score")
    if base_score_doc and base_score_doc.get("scores") and final_score_doc and final_score_doc.get("scores"):
        right_hdr = "final score" if (is_summary and "final" in rows) else f"round {target_label}"
        left_hdr = "round 0 (baseline)" if is_summary else f"round {kept}"
        parts.append(f"<h2>Scores</h2><table><tr><th>criterion</th><th>{_esc(left_hdr)}</th><th>{_esc(right_hdr)}</th><th>change</th></tr>")
        for key in (final_score_doc.get("criteria") or cfg.get("criteria") or []) + ["overall"]:
            a = (base_score_doc.get("scores") or {}).get(key)
            b = (final_score_doc.get("scores") or {}).get(key)
            if a is None or b is None:
                continue
            d = b - a
            cls = "kept" if d > 0 else ("reverted" if d < 0 else "")
            mark = f"<span class='pill {cls}'>{'+' if d > 0 else ''}{d}</span>" if d else "0"
            parts.append(f"<tr><td>{_esc(key)}</td><td>{_esc(a)}</td><td>{_esc(b)}</td><td>{mark}</td></tr>")
        parts.append("</table>")

    show_timeline = is_summary or bool(getattr(args, "all_rounds", False))
    if show_timeline and len(all_rows) > 1:
        parts.append("<h2>Progression Timeline</h2>")
        parts.append("<table><tr><th>round</th><th>outcome</th><th>blind pick</th><th>skeptic</th><th>summary / reason</th></tr>")
        for r in all_rows:
            r_lbl = r["label"]
            r_state = state_of(r)
            r_comp = r.get("compare") or {}
            r_score = r.get("score") or {}
            pick_txt = r_comp.get("better_overall") or "-"
            if r_comp.get("mapping") and pick_txt in ("new", "kept"):
                m = r_comp["mapping"]
                folder = "A" if m.get("A") == pick_txt else "B"
                pick_txt = f"{pick_txt} (folder {folder})"
            sk = r_comp.get("skeptic")
            sk_txt = f"{sk.get('case')}: {len(sk.get('confirmed') or [])} confirmed, {len(sk.get('retracted') or [])} retracted" if sk else "-"
            reason = r_comp.get("why") or r_score.get("verdict") or "-"
            parts.append(
                f"<tr><td><b>{_esc(r_lbl)}</b></td>"
                f"<td><span class='pill {_esc(r_state)}'>{_esc(r_state)}</span></td>"
                f"<td>{_esc(pick_txt)}</td>"
                f"<td>{_esc(sk_txt)}</td>"
                f"<td>{_esc(reason)}</td></tr>"
            )
        parts.append("</table>")

    def img_src(fpath):
        if args.embed:
            with open(fpath, "rb") as fh:
                return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")
        return os.path.relpath(fpath, os.path.dirname(html_path)).replace(os.sep, "/")

    grid_cls = "grid cols3" if has_cmp else "grid"
    parts.append("<h2>Captures (Viewports &amp; Interactive States)</h2>")
    for rel in pairs:
        theme_name, kind_name = _format_capture_title(rel)
        parts.append(f"<h3><span class='badge-state'>{_esc(theme_name)}</span> &nbsp;{_esc(kind_name)} <span class='where'>({_esc(rel)})</span></h3>")
        parts.append(f"<div class='{grid_cls}'>")
        old_src = img_src(old_imgs[rel]) if rel in old_imgs else None
        new_src = img_src(new_imgs[rel]) if rel in new_imgs else None

        for lbl, src_val in ((f"round {kept}" if kept else "kept", old_src), (f"round {target_label}", new_src)):
            if src_val:
                parts.append(f"<figure><figcaption><span>{_esc(lbl)}</span><span>{_esc(kind_name)}</span></figcaption>"
                             f"<img class='lb-zoomable' src='{_esc(src_val)}' alt='{_esc(lbl)} {_esc(rel)}'></figure>")
            else:
                parts.append(f"<figure><figcaption><span>{_esc(lbl)}</span><span>{_esc(kind_name)}</span></figcaption>"
                             f"<div style='padding:40px;text-align:center;color:#8d96a5'>not captured</div></figure>")

        if has_cmp:
            if old_src and new_src:
                diff_src = None
                pct_badge = ""
                if has_pillow:
                    diff_tag = f"{kept}-vs-{target_label}" if is_summary else target_label
                    diff_out = os.path.join(root, ".diff_cache", diff_tag, rel.replace(os.sep, "_").replace("/", "_"))
                    ok, pct = _make_diff_heatmap(old_imgs[rel], new_imgs[rel], diff_out)
                    if ok:
                        diff_src = img_src(diff_out)
                        pct_badge = f"<span class='cmp-pct'>{pct}% changed</span>"

                diff_tab = "<button type='button' class='cmp-tab' data-mode='diff'>Diff</button>" if diff_src else ""
                parts.append("<figure class='cmp-card'><figcaption>"
                             "<span class='cmp-tabs'>"
                             "<button type='button' class='cmp-tab active' data-mode='slider'>Slider</button>"
                             "<button type='button' class='cmp-tab' data-mode='hold'>Hold</button>"
                             f"{diff_tab}</span>{pct_badge}</figcaption>")
                parts.append("<div class='cmp-pane active' data-mode='slider'>"
                             "<div class='cmp-slider-wrap' style='--pos:50%'>"
                             f"<img src='{_esc(new_src)}' alt='after {_esc(rel)}'>"
                             f"<img class='cmp-before' src='{_esc(old_src)}' alt='before {_esc(rel)}'>"
                             "<div class='cmp-divider'></div>"
                             f"<span class='cmp-tag left'>Before (r{_esc(kept)})</span>"
                             f"<span class='cmp-tag right'>After (r{_esc(target_label)})</span>"
                             "<input type='range' class='cmp-range' min='0' max='100' value='50' aria-label='Before/After slider'>"
                             "</div></div>")
                parts.append("<div class='cmp-pane' data-mode='hold'>"
                             "<div class='cmp-hold-wrap'>"
                             f"<img class='cmp-hold-after' src='{_esc(new_src)}' alt='after {_esc(rel)}'>"
                             f"<img class='cmp-hold-before' src='{_esc(old_src)}' alt='before {_esc(rel)}'>"
                             "<span class='cmp-hold-hint'>Press &amp; hold to view Before</span>"
                             "</div></div>")
                if diff_src:
                    parts.append("<div class='cmp-pane' data-mode='diff'>"
                                 f"<img class='lb-zoomable' src='{_esc(diff_src)}' alt='diff {_esc(rel)}'>"
                                 "<div class='diff-legend'>"
                                 "<span><span class='dot dot-old'></span>Old / moved from</span>"
                                 "<span><span class='dot dot-new'></span>New / moved to</span>"
                                 "</div></div>")
                parts.append("</figure>")
            else:
                parts.append("<figure><figcaption>compare</figcaption>"
                             "<div style='padding:40px;text-align:center;color:#8d96a5'>no pair</div></figure>")
        parts.append("</div>")

    score = final_score_doc or {}
    comp = target_row.get("compare") or {}
    if score.get("verdict") or comp.get("why"):
        parts.append("<h2>Reviewer Notes</h2>")
        if score.get("verdict"):
            parts.append(f"<div class='card'><b>Score verdict:</b> {_esc(score['verdict'])}</div>")
        if comp.get("why"):
            parts.append(f"<div class='card'><b>Blind pick ({_esc(comp.get('better_overall'))}):</b> {_esc(comp['why'])}</div>")

    findings = sorted(score.get("findings", []), key=lambda f: SEV_ORDER.get(f.get("severity"), 3))
    if findings:
        parts.append("<h2>Open Findings</h2>")
        for f in findings:
            sev = f.get("severity", "low")
            parts.append("<div class='card'>"
                         f"<span class='pill {_esc(sev)}'>{_esc(sev)}</span> <b>{_esc(f.get('criterion','?'))}</b><br>"
                         f"{_esc(f.get('defect',''))}"
                         f"<div class='where'>{_esc(f.get('evidence',''))}</div>"
                         f"<div class='where'>fix: {_esc(f.get('fix',''))}</div></div>")
    regs = comp.get("regressions", [])
    if regs:
        parts.append("<h2>Regressions</h2>")
        for r in regs:
            parts.append(f"<div class='card'><span class='pill high'>regression</span> "
                         f"worse in {_esc(r.get('worse_in'))}<div class='where'>{_esc(r.get('evidence'))}: {_esc(r.get('what'))}</div></div>")
    if score.get("strengths"):
        parts.append("<h2>Strengths to Keep</h2><div class='card'>" + "<br>".join(_esc(s) for s in score["strengths"]) + "</div>")

    parts.append(LIGHTBOX_JS)
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    print(f"wrote {html_path}")
    if args.open:
        import webbrowser
        webbrowser.open("file://" + os.path.abspath(html_path))
    elif not args.embed:
        print("open it in a browser (or re-run with --embed for a single shareable file)")


def cmd_status(args):
    root = args.run_dir
    cfg = config_for(root)
    states_cnt = len(cfg.get("states") or [])
    print(f"{cfg.get('screen')}  |  {', '.join(cfg.get('criteria', []))}  |  budget {cfg.get('rounds')}  |  states {states_cnt}")
    reviewer_mode = cfg.get("reviewer_mode") or "manual"
    reviewer_detail = cfg.get("subagent_model") if reviewer_mode == "subagent" else cfg.get("api_provider")
    print(f"reviewer: {reviewer_mode}" + (f" ({reviewer_detail})" if reviewer_detail else ""))
    configured_locales = cfg.get("locales") or ([cfg.get("locale")] if cfg.get("locale") else [])
    if configured_locales:
        print(f"locales : {', '.join(configured_locales)}")
    rounds = sorted(os.listdir(os.path.join(root, "rounds"))) if os.path.isdir(os.path.join(root, "rounds")) else []
    for label in rounds:
        parts = []
        v = load(os.path.join(rd(root, label), "verdict.json"))
        if v and v.get("complete") and "scores" in v:
            parts.append(f"overall {v['scores']['overall']}")
        elif v:
            parts.append(f"score pending ({v.get('reason')})")
        c = load(os.path.join(rd(root, label), "compare-verdict.json"))
        if c and c.get("complete"):
            parts.append(f"picked {c.get('better_overall')}")
        elif c:
            parts.append(f"compare pending ({c.get('reason')})")
        print(f"  {label:<6} {' | '.join(parts) or 'no verdict yet'}")


def cmd_locate(args):
    root, label = args.run_dir, args.label
    base = os.path.join(root, "upload", label)
    if not os.path.isdir(base):
        base = os.path.join(root, "shots", label)
    if not os.path.isdir(base):
        die(f"no shots for {label}")
    for _, full in _collect_images(base):
        print(os.path.abspath(full))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    p = argparse.ArgumentParser(prog="hillclimb")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("plan"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--url"); s.add_argument("--wait-selector"); s.add_argument("--viewports")
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--themes"); s.add_argument("--full-page", action="store_true")
    s.add_argument("--locale", help="single browser locale, e.g. en-US or ar-EG")
    s.add_argument("--locales", help="comma-separated browser locales captured in every round, e.g. en-US,ar-EG")
    s.add_argument("--reviewer-mode", choices=["manual", "api", "subagent"], default="manual",
                   help="reviewer dispatch: manual fresh chat, api via --api, or isolated subagent")
    s.add_argument("--subagent-model", help="model for isolated reviewer subagent (e.g. pro, flash, inherit)")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"], help="vision API provider for reviewer-mode api")
    s.set_defaults(fn=cmd_plan)

    s = sub.add_parser("discover"); s.add_argument("run_dir")
    s.add_argument("--url"); s.add_argument("--wait-selector")
    s.add_argument("--viewport", default="desktop", help="viewport to inspect: desktop, tablet, or mobile")
    s.add_argument("--limit", type=int, default=25, help="max elements to print to stdout (0 = all; full list always saved)")
    s.add_argument("--dom-file", help="parse an existing DOM JSON snapshot instead of launching Playwright")
    s.set_defaults(fn=cmd_discover)

    s = sub.add_parser("state"); s.add_argument("run_dir")
    s.add_argument("action", choices=["list", "add", "remove", "clear"])
    s.add_argument("name", nargs="?")
    s.add_argument("--pick", type=int, help="1-based index from `hc discover`")
    s.add_argument("--testid", help="data-testid / data-test / data-cy attribute")
    s.add_argument("--selector", help="CSS selector for the trigger element")
    s.add_argument("--text", help="accessible name / aria-label / visible text")
    s.add_argument("--pre-click", action="append", metavar="LOCATOR",
                   help="click a prerequisite before the state trigger; repeat for nested UI (css:, testid:, id:, text:)")
    s.add_argument("--fill", action="append", metavar="CSS=>TEST_VALUE",
                   help="fill a field with synthetic fixture data before the trigger; repeatable; password inputs are refused")
    s.add_argument("--viewports", help="optional comma-separated viewports where this state applies (e.g. mobile)")
    s.add_argument("--reset", default="escape", help="how to close state: escape | click_again | click:<css> | reload | none")
    s.add_argument("--wait-ms", type=int, default=500, help="animation settle delay in ms (default: 500)")
    s.set_defaults(fn=cmd_state)

    s = sub.add_parser("shots"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--url"); s.add_argument("--wait-selector"); s.add_argument("--viewports")
    s.add_argument("--full-page", action="store_true")
    s.add_argument("--themes", help="comma-separated: light, dark, or light,dark")
    s.add_argument("--locale", help="single browser locale, e.g. en-US; overrides config")
    s.add_argument("--locales", help="comma-separated browser locales, e.g. en-US,ar-EG")
    s.set_defaults(fn=cmd_shots)

    s = sub.add_parser("size"); s.add_argument("image"); s.add_argument("max_side", nargs="?", type=int, default=1100)
    s.set_defaults(fn=cmd_size)

    s = sub.add_parser("brief"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--compare"); s.add_argument("--no-clip", action="store_true")
    s.add_argument("--strict-delta", action="store_true", help="upload changed captures only without base viewport context")
    s.add_argument("--all-states", action="store_true", help="upload all captures even if unchanged from kept round")
    s.set_defaults(fn=cmd_brief)

    s = sub.add_parser("save"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--compare"); s.add_argument("--clip", action="store_true")
    s.set_defaults(fn=cmd_save)

    s = sub.add_parser("diff"); s.add_argument("run_dir"); s.add_argument("kept"); s.add_argument("new")
    s.add_argument("--fast", action="store_true")
    s.set_defaults(fn=cmd_diff)

    s = sub.add_parser("start"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--url"); s.add_argument("--wait-selector"); s.add_argument("--viewports")
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--label"); s.add_argument("--themes")
    s.add_argument("--full-page", action="store_true", help="capture full document instead of viewport")
    s.add_argument("--manual", action="store_true", help="skip Playwright; use images already in shots/<label>/")
    s.add_argument("--locale", help="single browser locale, e.g. en-US")
    s.add_argument("--locales", help="comma-separated browser locales, e.g. en-US,ar-EG")
    s.add_argument("--fast", action="store_true", help="blind A/B compare only (rounds >= 1 are compare-only)")
    s.add_argument("--kept", help="kept round to compare against")
    s.add_argument("--strict-delta", action="store_true", help="upload changed captures only without base viewport context")
    s.add_argument("--all-states", action="store_true", help="upload all captures even if unchanged")
    s.add_argument("--no-clip", action="store_true", help="do not copy prompt to clipboard")
    s.add_argument("--lint-path", help="path the free web design lint scans (default: project root)")
    s.add_argument("--strict", action="store_true", help="abort before capture while lint finds a suspect")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"], help="automated vision API provider (required for reviewer-mode api)")
    s.add_argument("--api-model"); s.add_argument("--api-url")
    s.add_argument("--reviewer-mode", choices=["manual", "api", "subagent"],
                   help="override reviewer dispatch for this run")
    s.add_argument("--subagent-model", help="isolated reviewer model (e.g. pro, flash, inherit)")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("finish"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--clip", action="store_true", help="read reviewer reply directly from clipboard")
    s.add_argument("--compare", nargs="?", const="__CLIP__", metavar="REPLY",
                   help="blind-comparison reply file (or omit filename when using --clip)")
    s.add_argument("--skeptic", metavar="REPLY", help="skeptic follow-up reply for a contested round")
    s.add_argument("--kept")
    s.add_argument("--fast", action="store_true")
    s.add_argument("--no-clip", action="store_true")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"])
    s.add_argument("--api-model"); s.add_argument("--api-url")
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("settle"); s.add_argument("run_dir"); s.add_argument("decision", nargs="?")
    s.add_argument("--list", action="store_true"); s.add_argument("--clear", action="store_true")
    s.set_defaults(fn=cmd_settle)

    s = sub.add_parser("preflight"); s.add_argument("target", help="web source file or directory to inspect")
    s.add_argument("--strict", action="store_true", help="exit 1 if any warning is found")
    s.set_defaults(fn=cmd_preflight)

    s = sub.add_parser("lint"); s.add_argument("run_dir")
    s.add_argument("--path", help="web source file or directory to scan (default: project root)")
    s.add_argument("--strict", action="store_true", help="exit 1 if any suspect is found")
    s.set_defaults(fn=cmd_lint)

    s = sub.add_parser("next"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_next)
    s = sub.add_parser("logs"); s.add_argument("run_dir"); s.add_argument("--round"); s.set_defaults(fn=cmd_logs)
    s = sub.add_parser("compare-html"); s.add_argument("run_dir"); s.add_argument("label", nargs="?")
    s.add_argument("--kept"); s.add_argument("--summary", action="store_true", help="compare baseline 0 vs last kept + full timeline")
    s.add_argument("--all-rounds", action="store_true", help="include full progression timeline table")
    s.add_argument("--embed", action="store_true"); s.add_argument("--open", action="store_true")
    s.set_defaults(fn=cmd_compare_html)
    s = sub.add_parser("status"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("locate"); s.add_argument("run_dir"); s.add_argument("label"); s.set_defaults(fn=cmd_locate)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
