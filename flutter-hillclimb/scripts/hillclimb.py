#!/usr/bin/env python3
"""hillclimb.py - score/compare/tally for a screenshot-judged UI climb. No delegate, no council.

Subcommands
  plan    <run-dir> [--screen NAME] [--criteria a,b,c] [--rounds 4]
  shots   <run-dir> <label> [--both|--emu|--device]
  size    <image> [max-side]                     downscale an image for upload
  brief   <run-dir> <label> [--compare OLD]      write the exact prompt to paste in the chat
  save    <run-dir> <label> [--compare]          paste reply on stdin -> tallied verdict
  noise   <run-dir>                              spread of the two baseline passes
  diff    <run-dir> <kept-round> <new-round> [--noise N]
  status  <run-dir>
  locate  <run-dir> ROUND                       print absolute paths to the images to upload

Verdict files are human-readable JSON under <run-dir>/rounds/<label>/.
Exit code 3 means "decision still pending": a reply was missing or refused.
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

PENDING = 3
CLI = os.environ.get("HILLCLIMB_BIN", "hillclimb")  # how the user's next command is printed


def nxt(sub, root, rest=""):
    """A copy-pasteable next command. The `hc` wrapper already knows the run dir."""
    tail = "" if CLI == "hc" else f" {root}"
    return f"{CLI} {sub}{tail}" + (f" {rest}" if rest else "")
PROFILES = {
    "small": (360, 640, 1.0),    # Android small/normal phone, 1x
    "normal": (411, 891, 2.625),  # Pixel-ish logical size
    "large": (430, 932, 3.0),     # big phone
}
THEMES = ("light", "dark")
DEVICES = {
    "emulator": "emulator-5554",
    "device": None,  # let adb pick the only attached device
}


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


UNSET = "UNSET"


def config_for(root):
    """Load config.json; files are created on demand by `plan`, so warn loudly when it is missing."""
    cfg = load(os.path.join(root, "config.json"))
    if cfg is None:
        print(f"WARNING: {root}/config.json is missing - run `hillclimb plan {root} --screen ... "
              f"--criteria ...` first. Falling back to unset values; the prompt will say \"{UNSET}\" "
              f"where your answers belong.", file=sys.stderr)
        return {"screen": UNSET, "criteria": [], "rounds": 4, "missing": True}
    return cfg


def rd(root, label):
    return os.path.join(root, "rounds", label)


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


def cmd_plan(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    if os.path.exists(cfg_path):
        cfg = load(cfg_path)
        print(f"run already planned: {root}")
    else:
        criteria = [c.strip() for c in (args.criteria or "").split(",") if c.strip()]
        cfg = {
            "screen": args.screen or "main screen",
            "criteria": criteria,
            "rounds": args.rounds,
            "created": now(),
            "reviewer": "external vision pass, fresh chat, one per round",
        }
        dump(cfg_path, cfg)
    os.makedirs(os.path.join(root, "shots"), exist_ok=True)
    print(f"screen   : {cfg['screen']}")
    print(f"criteria : {', '.join(cfg['criteria']) or '(not set yet)'}")
    print(f"budget   : {cfg['rounds']} rounds")
    print(f"shots go : {os.path.join(root, 'shots')}/<label>/<theme>/")


def adb(args_list, device=None):
    cmd = ["adb"] + (["-s", device] if device else []) + args_list
    return subprocess.run(cmd, capture_output=True)


def _adb_size(device=None):
    out = adb(["shell", "wm", "size"], device).stdout
    text = out.decode("utf-8", "ignore") if isinstance(out, bytes) else (out or "")
    m = re.findall(r"(\d+)x(\d+)", text)
    return (int(m[-1][0]), int(m[-1][1])) if m else (1080, 2400)


def _adb_screencap(device=None):
    png = adb(["exec-out", "screencap", "-p"], device)
    if png.returncode != 0 or not png.stdout:
        err = png.stderr.decode("utf-8", "ignore") if isinstance(png.stderr, bytes) else png.stderr
        die(f"screencap failed: {err.strip()}")
    return png.stdout.encode("latin-1") if isinstance(png.stdout, str) else png.stdout


def _adb_devices():
    listed = subprocess.run(["adb", "devices", "-j"], capture_output=True, text=True)
    if listed.returncode == 0 and listed.stdout.strip().startswith("{"):
        try:
            devs = [d["serial"] for d in json.loads(listed.stdout).get("devices", []) if d.get("state") == "device"]
            if devs:
                return devs
        except json.JSONDecodeError:
            pass
    plain = subprocess.run(["adb", "devices"], capture_output=True, text=True).stdout or ""
    devices = []
    for line in plain.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def _content_fingerprint(png_bytes):
    """Hash the scrollable content region (excluding status/nav bars) so clock ticks don't defeat end-of-page detection."""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        w, h = im.size
        crop = im.crop((0, int(h * 0.10), w, int(h * 0.88)))
        return hashlib.sha256(crop.tobytes()).hexdigest()
    except Exception:
        return hashlib.sha256(png_bytes).hexdigest()


def cmd_shots(args):
    root, label = args.run_dir, args.label
    if not shutil.which("adb"):
        die("adb not found. Add platform-tools to PATH, or use `flutter screenshot` (see references/capture.md).")
    devices = _adb_devices()
    if not devices:
        die("no device/emulator authorised. Run `adb devices` and accept the prompt on the phone.")
    target = None
    if args.both:
        if len(devices) < 2:
            die(f"--both needs two devices, found: {devices or 'none'}")
        target = None
    elif args.emu:
        target = next((d for d in devices if d.startswith("emulator-")), None)
        if not target:
            die("no emulator attached")
    elif args.device:
        target = next((d for d in devices if not d.startswith("emulator-")), None)
        if not target:
            die("no physical device attached")
    else:
        target = None if len(devices) > 1 else devices[0]

    out_dir = os.path.join(root, "shots", label)
    os.makedirs(out_dir, exist_ok=True)
    scroll_steps = getattr(args, "scroll", 0) or 0
    resume = bool(getattr(args, "resume", False))
    state_path = os.path.join(out_dir, "scroll_state.json")
    scroll_state = load(state_path, {}) if resume else {}
    if resume and not scroll_state:
        die(f"no saved scroll state in {state_path}; capture without --resume first")
    if resume and scroll_steps <= 0:
        scroll_steps = 1

    manifest_path = os.path.join(out_dir, "manifest.json")
    existing_manifest = load(manifest_path, {}) if resume else {}
    taken = [(os.path.join(out_dir, img["file"]), img["state"]) for img in existing_manifest.get("images", [])]

    w, h = _adb_size(target) if (scroll_steps > 0 or resume) else (1080, 2400)
    cx, y_bot, y_top, dur = w // 2, int(h * 0.75), int(h * 0.25), 350
    for theme in THEMES:
        theme_dir = os.path.join(out_dir, theme)
        os.makedirs(theme_dir, exist_ok=True)
        # Best effort: system dark mode. Flutter apps that read MediaQuery respect it.
        adb(["shell", "cmd", "uimode", "night", "yes" if theme == "dark" else "no"], target)
        time.sleep(1.2)

        prev_theme = scroll_state.get(theme, {}) if resume else {}
        if resume and prev_theme.get("reached_end"):
            print(f"{theme}: already reached end of page at step {prev_theme.get('last_step', 0)}, skipping")
            continue

        if resume and prev_theme:
            sw = prev_theme.get("swipe", {})
            t_cx = sw.get("cx", cx)
            t_y_bot = sw.get("y_bot", y_bot)
            t_y_top = sw.get("y_top", y_top)
            t_dur = sw.get("duration_ms", dur)
            start_step = int(prev_theme.get("last_step", 0))
            prior_swipes = int(prev_theme.get("swipes_done", start_step))
            last_fp = prev_theme.get("last_fingerprint", "")
            last_image = prev_theme.get("last_image", os.path.join(theme, "screen.png"))
            cur_bytes = _adb_screencap(target)
            cur_fp = _content_fingerprint(cur_bytes)
            replayed = 0
            if cur_fp != last_fp and prior_swipes > 0:
                print(f"{theme}: restoring scroll position ({prior_swipes} swipes to step {start_step})...")
                for _ in range(prior_swipes):
                    adb(["shell", "input", "swipe", str(t_cx), str(t_y_bot), str(t_cx), str(t_y_top), str(t_dur)], target)
                    replayed += 1
                    time.sleep(0.5)
                cur_bytes = _adb_screencap(target)
                cur_fp = _content_fingerprint(cur_bytes)
            prev_fp = cur_fp
            swipes_done = prior_swipes
            swipes_to_unwind = replayed
        else:
            t_cx, t_y_bot, t_y_top, t_dur = cx, y_bot, y_top, dur
            start_step = 0
            prev_bytes = _adb_screencap(target)
            prev_fp = _content_fingerprint(prev_bytes)
            path = os.path.join(theme_dir, "screen.png")
            with open(path, "wb") as fh:
                fh.write(prev_bytes)
            taken.append((path, "default"))
            last_image = os.path.relpath(path, out_dir)
            print(f"captured {path}")
            swipes_done = 0
            swipes_to_unwind = 0

        reached_end = False
        last_step = start_step
        for i in range(1, scroll_steps + 1):
            step = start_step + i
            adb(["shell", "input", "swipe", str(t_cx), str(t_y_bot), str(t_cx), str(t_y_top), str(t_dur)], target)
            time.sleep(0.7)
            cur_bytes = _adb_screencap(target)
            cur_fp = _content_fingerprint(cur_bytes)
            if cur_fp == prev_fp:
                reached_end = True
                print(f"{theme} scroll {step}: reached end of page, stopping early")
                break
            swipes_done += 1
            swipes_to_unwind += 1
            last_step = step
            spath = os.path.join(theme_dir, f"screen-scroll-{step}.png")
            with open(spath, "wb") as fh:
                fh.write(cur_bytes)
            taken.append((spath, f"scroll-{step}"))
            last_image = os.path.relpath(spath, out_dir)
            print(f"captured {spath}")
            prev_fp = cur_fp

        scroll_state[theme] = {
            "screen_size": [w, h],
            "swipe": {"cx": t_cx, "y_bot": t_y_bot, "y_top": t_y_top, "duration_ms": t_dur},
            "last_step": last_step,
            "swipes_done": swipes_done,
            "offset_px": swipes_done * max(0, t_y_bot - t_y_top),
            "reached_end": reached_end,
            "last_image": last_image,
            "last_fingerprint": prev_fp,
            "updated": now(),
        }
        dump(state_path, scroll_state)

        for _ in range(swipes_to_unwind):
            adb(["shell", "input", "swipe", str(t_cx), str(t_y_top), str(t_cx), str(t_y_bot), "300"], target)
            time.sleep(0.4)
    adb(["shell", "cmd", "uimode", "night", "no"], target)
    manifest = {
        "label": label,
        "when": now(),
        "device": target or "all attached devices",
        "theme_note": "theme toggled with `adb shell cmd uimode night`; ignore if the app hard-codes its theme",
        "scroll_state": "scroll_state.json",
        "images": [{"file": os.path.relpath(pth, out_dir), "theme": pth.split(os.sep)[-2], "state": state}
                   for pth, state in taken],
    }
    dump(manifest_path, manifest)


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


def cmd_brief(args):
    root, label = args.run_dir, args.label
    cfg = config_for(root)
    compare = load(os.path.join(rd(root, label), "compare.json")) if args.compare else None
    if args.compare:
        previous = load(os.path.join(rd(root, args.compare), "verdict.json"))
        if not previous:
            die(f"round {args.compare} has no verdict.json; pick a round that was kept")
        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "compare.md"), encoding="utf-8").read()
        os.makedirs(rd(root, label), exist_ok=True)
        out = os.path.join(rd(root, label), "prompt-compare.md")
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the screen"))
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**" for c in previous["criteria"]))
                .replace("{{SETTLED}}", cfg.get("settled") or "(none yet)"))
        open(out, "w", encoding="utf-8").write(body)
        print(f"write this file: {out}")
        print(f"attach: folder A = {os.path.abspath(os.path.join(root, 'shots', args.compare))}/  "
              f"folder B = {os.path.abspath(os.path.join(root, 'shots', label))}/")
    else:
        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "score.md"), encoding="utf-8").read()
        os.makedirs(rd(root, label), exist_ok=True)
        if cfg.get("missing") or not cfg.get("criteria"):
            print("WARNING: no criteria on record, so the rubric in this prompt is empty. "
                  "The reviewer will invent keys. Run plan first, or retry with --criteria.", file=sys.stderr)
        out = os.path.join(rd(root, label), "prompt.md")
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the screen"))
                .replace("{{PRODUCT}}", cfg.get("product", "(describe the app in one line here)"))
                .replace("{{THEMES}}", ", ".join(THEMES))
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**: " for c in cfg.get("criteria", [])) or "(three to five criteria)")
                .replace("{{SETTLED}}", cfg.get("settled") or "(none yet)"))
        open(out, "w", encoding="utf-8").write(body)
        print(f"write this file: {out}")
        print(f"attach: every image under {os.path.abspath(os.path.join(root, 'shots', label))}/")
    if args.compare:
        print(f"then: {nxt('save', root, f'{label} <reply-file> --compare {args.compare}')}")
    else:
        print(f"then: {nxt('save', root, f'{label} <reply-file>')}")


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
    text = open(args.reply, encoding="utf-8").read() if args.reply and args.reply != "-" else sys.stdin.read()
    raw = os.path.join(rd(root, label), "reply.txt")
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    open(raw, "w", encoding="utf-8").write(text)
    doc = extract_json(text)
    if doc is None:
        dump(os.path.join(rd(root, label), "verdict.json"),
             {"complete": False, "reason": "no parseable JSON block in the reply", "saved": now()})
        print("PENDING: the reply had no JSON block. Ask for the template's Output block verbatim.")
        sys.exit(PENDING)
    cfg = config_for(root)
    if args.compare:
        previous = load(os.path.join(rd(root, args.compare), "verdict.json"))
        if not previous or not previous.get("complete"):
            die(f"round {args.compare} is not complete; cannot compare against it")
        criteria = previous["criteria"]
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
        mapping = load(os.path.join(rd(root, label), "mapping.json")) or {"A": "kept", "B": "new"}
        side = mapping["A"] if better["overall"] == "A" else mapping["B"] if better["overall"] == "B" else "same"
        verdict = {
            "complete": True, "kind": "compare", "against": args.compare,
            "criteria": criteria, "better": better, "better_overall": side,
            "mapping": mapping, "why": doc.get("why", ""), "regressions": doc.get("regressions", []),
            "saved": now(),
        }
        dump(os.path.join(rd(root, label), "compare-verdict.json"), verdict)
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


def cmd_noise(args):
    a, b = complete(args.run_dir, "0"), complete(args.run_dir, "0b")
    if not a or not b:
        die("baseline not complete: need rounds 0 and 0b saved", PENDING)
    worst = 0
    for key in a["scores"]:
        delta = abs(b["scores"][key] - a["scores"][key])
        worst = max(worst, delta)
        if delta:
            print(f"{key}: {a['scores'][key]} -> {b['scores'][key]}")
    print(f"measured noise: {worst} point(s)")
    print(f"use --noise {max(worst, 1)} (a floor of 1 is applied: one reviewer agrees with itself)")
    dump(os.path.join(args.run_dir, "noise.json"), {"measured": worst, "used": max(worst, 1)})


def cmd_diff(args):
    old, new = complete(args.run_dir, args.kept), complete(args.run_dir, args.new)
    if not old or not new or "scores" not in old or "scores" not in new:
        die(f"round {args.kept if not old else args.new} is incomplete: decision pending", PENDING)
    noise = args.noise
    if noise is None:
        noise = (load(os.path.join(args.run_dir, "noise.json")) or {}).get("used", 1)
    fell = []
    for key, value in new["scores"].items():
        delta = value - old["scores"][key]
        mark = "+" if delta > 0 else ""
        print(f"{key}: {old['scores'][key]} -> {value} ({mark}{delta})")
        if delta < -noise:
            fell.append(f"{key} {mark}{delta}")
    compare = complete(args.run_dir, args.new, "compare")
    pick = compare.get("better_overall") if compare else None
    print(f"blind pick: {pick or 'not run'}")
    if fell:
        print(f"FAIL: fell beyond noise ({noise}): {', '.join(fell)} -> revert")
        sys.exit(1)
    if pick == "new":
        print(f"PASS: reviewer prefers the new capture and no score fell beyond noise ({noise}) -> keep")
        return
    if pick == "same":
        print("FAIL: reviewer saw no difference -> revert (a neutral round is not an improvement)")
    else:
        print("FAIL: reviewer preferred the kept version or no comparison saved -> revert")
    sys.exit(1)



def pick_label(root):
    """0 for the first capture, then 1, 2, 3... skipping labels that already have a verdict."""
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return "0"
    if not os.path.exists(os.path.join(base, "0", "verdict.json")):
        return "0"
    n = 1
    while os.path.exists(os.path.join(base, str(n), "verdict.json")):
        n += 1
    return str(n)


def last_kept(root, exclude=None):
    """Highest numbered round with a saved score, skipping the one being judged and the 0b repeat."""
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return None
    done = [d for d in os.listdir(base)
            if d.isdigit() and d != exclude
            and load(os.path.join(base, d, "verdict.json"), {}).get("complete")]
    return max(done, key=int) if done else None


ACTION = """
\033[1m--- ACTION REQUIRED from you (one step) ---\033[0m
 1. Open a NEW chat in another model window (a different model, not this agent).
 2. Attach the images listed above, and paste the prompt file named above verbatim.
 3. Save its whole reply to a file, then run:

    \033[1m{cmd}\033[0m
"""


def cmd_start(args):
    """Capture, write the prompt, and print the single next command. One verb for a round."""
    root = args.run_dir
    if not args.golden and not shutil.which("adb"):
        die("adb is not on PATH, so there is nothing to capture from. Install platform-tools, "
            "or capture with golden tests and pass --golden (see references/capture.md).")
    if not os.path.exists(os.path.join(root, "config.json")):
        if not (args.screen and args.criteria):
            die('first run needs --screen "..." and --criteria "a,b,c". After that they are remembered.')
        cmd_plan(argparse.Namespace(run_dir=root, screen=args.screen, criteria=args.criteria, rounds=args.rounds))
        print()
    label = args.label or pick_label(root)
    if args.golden:
        print(f"--golden: using the images already in {os.path.join(root, 'shots', label)}/")
    else:
        cmd_shots(argparse.Namespace(run_dir=root, label=label, both=args.both, emu=args.emu, device=args.device, scroll=args.scroll, resume=args.resume))
    print()
    cmd_brief(argparse.Namespace(run_dir=root, label=label, compare=None))
    print(ACTION.format(cmd=f"{nxt('finish', root, f'{label} reply-{label}.txt')}"))


def cmd_finish(args):
    """Save a reviewer reply and advance the climb by itself: noise after 0b, compare after a score."""
    root, label = args.run_dir, args.label
    if args.reply:
        cmd_save(argparse.Namespace(run_dir=root, label=label, reply=args.reply, compare=None))
        print()
    elif not args.compare:
        die("give the reply file: hillclimb finish <run-dir> <round> <reply-file>")

    if args.compare:
        kept = args.kept or last_kept(root, exclude=label)
        if not kept or kept == label:
            die(f"no kept round to compare round {label} against; pass --kept <round>")
        cmd_save(argparse.Namespace(run_dir=root, label=label, reply=args.compare, compare=kept))
        print()
        cmd_diff(argparse.Namespace(run_dir=root, kept=kept, new=label, noise=args.noise))
        return

    if label == "0b":
        cmd_noise(argparse.Namespace(run_dir=root))
        print(f"\nnext: {nxt('start', root)}     # after you change the design")
        return
    if label in ("0", "review"):
        print(f"next: {nxt('start', root, '--label 0b')}   # same images, second pass: measures noise")
        return
    kept = args.kept or last_kept(root, exclude=label)
    if not kept or kept == label:
        print(f"next: {nxt('start', root)}     # no kept round to compare against yet")
        return
    cmd_brief(argparse.Namespace(run_dir=root, label=label, compare=kept))
    print(ACTION.format(cmd=f"{nxt('finish', root, f'{label} --compare reply-{label}c.txt')}"))


def cmd_next(args):
    """Print the one command that comes next, whatever state the run is in."""
    root = args.run_dir
    if not os.path.exists(os.path.join(root, "config.json")):
        print(nxt('start', root, '--screen "<screen name>" --criteria "clarity,layout,spacing"'))
        return
    rounds = os.path.join(root, "rounds")
    labels = os.listdir(rounds) if os.path.isdir(rounds) else []
    pending = [d for d in sorted(labels)
               if load(os.path.join(rounds, d, "verdict.json"), {}).get("complete") is False]
    if pending:
        print(nxt("finish", root, f"{pending[0]} <reply-file>") + "   # the last reply was missing or refused")
        return
    if "0" not in labels or not load(os.path.join(rounds, "0", "verdict.json"), {}).get("complete"):
        print(nxt("start", root))
        return
    if "0b" not in labels or not load(os.path.join(rounds, "0b", "verdict.json"), {}).get("complete"):
        print(nxt("start", root, "--label 0b"))
        return
    label = pick_label(root)
    if not os.path.isdir(os.path.join(root, "shots", label)):
        print(nxt("start", root))
        return
    kept = last_kept(root, exclude=label)
    if kept and kept != label and not os.path.exists(os.path.join(rounds, label, "compare-verdict.json")):
        print(f"{nxt('finish', root, f'{label} --compare reply-{label}c.txt')}")
        return
    print(nxt("status", root))



# ---------- reporting views ----------

def round_rows(root):
    """Every round in order with its state, for logs and the HTML review."""
    base = os.path.join(root, "rounds")
    if not os.path.isdir(base):
        return []
    rows = []
    def natural(name):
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
        pick = row["compare"].get("better_overall")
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
    noise = (load(os.path.join(root, "noise.json")) or {}).get("used")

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
    if noise:
        print(f"\nnoise used: {noise} point(s)")
    print(f"budget: {cfg.get('rounds')} rounds")
    verbose = not args.round
    print()
    for r in rows:
        if verbose:
            print(f"\n\033[1mround {r['label']}\033[0m  ({state_of(r)})")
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
    open_round = None
    for r in rows:
        if state_of(r) in ("kept", "scored") and r["score"] and r["score"].get("findings"):
            open_round = r
    if open_round and not args.round:
        findings = open_round["score"]["findings"]
        if findings:
            print(f"\n\033[1mstill open after round {open_round['label']}\033[0m: {len(findings)} finding(s)")


CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body { margin: 0; padding: 24px; font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
       background: #0f1115; color: #e8eaee; }
h1 { font-size: 20px; margin: 0 0 4px; }
h2 { font-size: 15px; text-transform: uppercase; letter-spacing: .06em; color: #9aa3b2; margin: 28px 0 10px; }
.meta { color: #9aa3b2; font-size: 13px; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
figure { margin: 0; background: #171a21; border: 1px solid #252a34; border-radius: 10px; overflow: hidden; }
figure img { display: block; width: 100%; height: auto; background: #000; }
figcaption { padding: 8px 10px; font-size: 12px; color: #9aa3b2; border-bottom: 1px solid #252a34; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid #252a34; }
th { color: #9aa3b2; font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; }
.pill { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
.high { background: #4c1d1d; color: #ffb4b4; } .medium { background: #4a3512; color: #ffd79a; }
.low { background: #1e3547; color: #a8d8ff; }
.kept { background: #12351f; color: #8ff0b0; } .reverted { background: #3b1a1f; color: #ffb0b8; }
.scored, .pending, .empty { background: #23272f; color: #c2c9d4; }
.card { background: #171a21; border: 1px solid #252a34; border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
.card b { color: #fff; } .where { color: #8d96a5; font-size: 13px; }
a { color: #7cc4ff; }
"""


def cmd_compare_html(args):
    root, label = args.run_dir, args.label
    rows = {r["label"]: r for r in round_rows(root)}
    if label not in rows:
        die(f"no round {label} in {root}")
    cfg = config_for(root)
    kept = args.kept or last_kept(root, exclude=label)
    prev = rows.get(kept) if kept else None

    def images(lbl):
        base = os.path.join(root, "shots", lbl)
        found = {}
        if os.path.isdir(base):
            for dirpath, _, files in os.walk(base):
                for name in files:
                    if name.lower().endswith((".png", ".jpg", ".jpeg")):
                        full = os.path.join(dirpath, name)
                        found[os.path.relpath(full, base)] = full
        return found

    new_imgs, old_imgs = images(label), images(kept) if kept else {}
    pairs = sorted(set(new_imgs) | set(old_imgs))
    out_dir = root
    html_path = os.path.join(out_dir, f"review-{label}.html")
    parts = [f"<!doctype html><meta charset='utf-8'><title>{label} review</title><style>{CSS}</style>"]
    parts.append(f"<h1>{cfg.get('screen')} — round {label}</h1>")
    state = state_of(rows[label])
    score = rows[label].get("score") or {}
    comp = rows[label].get("compare") or {}
    parts.append(f"<div class='meta'>state <span class='pill {state}'>{state}</span>")
    if kept:
        parts.append(f" · compared against round {kept}")
    noise = (load(os.path.join(root, "noise.json")) or {}).get("used")
    if noise:
        parts.append(f" · noise {noise}")
    parts.append("</div>")

    if score.get("scores") and prev and prev.get("score"):
        parts.append("<h2>Scores</h2><table><tr><th>criterion</th><th>")
        parts.append(f"round {kept}</th><th>round {label}</th><th>change</th></tr>")
        for key in score["criteria"] + ["overall"]:
            a = (prev["score"].get("scores") or {}).get(key)
            b = (score.get("scores") or {}).get(key)
            if a is None or b is None:
                continue
            d = b - a
            cls = "kept" if d > 0 else ("reverted" if d < 0 else "")
            mark = f"<span class='pill {cls}'>{'+' if d > 0 else ''}{d}</span>" if d else "0"
            parts.append(f"<tr><td>{key}</td><td>{a}</td><td>{b}</td><td>{mark}</td></tr>")
        parts.append("</table>")

    parts.append(f"<h2>Captures</h2><div class='grid'>")
    for rel in pairs:
        for lbl, store, tag in ((f"round {kept}" if kept else "kept", old_imgs, "old"), (f"round {label}", new_imgs, "new")):
            src = None
            if rel in store:
                target = os.path.relpath(store[rel], os.path.dirname(html_path))
                if args.embed:
                    import base64
                    with open(store[rel], "rb") as fh:
                        src = "data:image/png;base64," + base64.b64encode(fh.read()).decode()
                else:
                    src = target
            if src:
                parts.append(f"<figure><figcaption>{lbl} · {rel}</figcaption>"
                             f"<img src='{src}' alt='{lbl} {rel}'></figure>")
            else:
                parts.append(f"<figure><figcaption>{lbl} · {rel}</figcaption>"
                             f"<div style='padding:40px;text-align:center;color:#8d96a5'>not captured</div></figure>")
    parts.append("</div>")

    if score.get("verdict") or comp.get("why"):
        parts.append("<h2>Reviewer</h2>")
        if score.get("verdict"):
            parts.append(f"<div class='card'>{score['verdict']}</div>")
        if comp.get("why"):
            parts.append(f"<div class='card'><b>blind pick: {comp.get('better_overall')}</b><br>{comp['why']}</div>")

    findings = sorted(score.get("findings", []), key=lambda f: SEV_ORDER.get(f.get("severity"), 3))
    if findings:
        parts.append("<h2>Findings</h2>")
        for f in findings:
            sev = f.get("severity", "low")
            parts.append("<div class='card'>"
                         f"<span class='pill {sev}'>{sev}</span> <b>{f.get('criterion','?')}</b><br>"
                         f"{f.get('defect','')}"
                         f"<div class='where'>{f.get('evidence','')}</div>"
                         f"<div class='where'>fix: {f.get('fix','')}</div></div>")
    regs = comp.get("regressions", [])
    if regs:
        parts.append("<h2>Regressions</h2>")
        for r in regs:
            parts.append(f"<div class='card'><span class='pill high'>regression</span> "
                         f"worse in {r.get('worse_in')}<div class='where'>{r.get('evidence')}: {r.get('what')}</div></div>")
    if score.get("strengths"):
        parts.append("<h2>Keep</h2><div class='card'>" + "<br>".join(score["strengths"]) + "</div>")

    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    print(f"wrote {html_path}")
    if args.open:
        import webbrowser
        webbrowser.open("file://" + os.path.abspath(html_path))
    elif not args.embed:
        print("open it in a browser; images are linked relatively, so keep it inside the run dir "
              "(or re-run with --embed for a single shareable file)")


def cmd_status(args):
    root = args.run_dir
    cfg = config_for(root)
    print(f"{cfg.get('screen')}  |  {', '.join(cfg.get('criteria', []))}  |  budget {cfg.get('rounds')}")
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
        print(f"  {label:<4} {' | '.join(parts) or 'no verdict yet'}")


def cmd_locate(args):
    root, label = args.run_dir, args.label
    base = os.path.join(root, "shots", label)
    if not os.path.isdir(base):
        die(f"no shots for {label}")
    for dirpath, _, files in os.walk(base):
        for name in sorted(files):
            if name.lower().endswith((".png", ".jpg", ".jpeg")):
                print(os.path.abspath(os.path.join(dirpath, name)))


def main():
    p = argparse.ArgumentParser(prog="hillclimb")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("plan"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--rounds", type=int, default=4); s.set_defaults(fn=cmd_plan)

    s = sub.add_parser("shots"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--scroll", nargs="?", const=1, default=0, type=int,
                   help="scroll down and capture N extra viewports per theme (stops early at end)")
    s.add_argument("--resume", action="store_true",
                   help="resume scrolling from the last saved position in shots/<label>/scroll_state.json")
    g = s.add_mutually_exclusive_group(); g.add_argument("--both", action="store_true")
    g.add_argument("--emu", action="store_true"); g.add_argument("--device", action="store_true")
    s.set_defaults(fn=cmd_shots)

    s = sub.add_parser("size"); s.add_argument("image"); s.add_argument("max_side", nargs="?", type=int, default=1100)
    s.set_defaults(fn=cmd_size)

    s = sub.add_parser("brief"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("--compare")
    s.set_defaults(fn=cmd_brief)

    s = sub.add_parser("save"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--compare"); s.set_defaults(fn=cmd_save)

    s = sub.add_parser("noise"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_noise)
    s = sub.add_parser("diff"); s.add_argument("run_dir"); s.add_argument("kept"); s.add_argument("new")
    s.add_argument("--noise", type=int); s.set_defaults(fn=cmd_diff)
    s = sub.add_parser("start"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--label")
    s.add_argument("--no-compare", action="store_true", help="accepted for compatibility; start never compares")
    s.add_argument("--golden", action="store_true", help="skip adb; use images already in shots/<label>/")
    s.add_argument("--scroll", nargs="?", const=1, default=0, type=int,
                   help="scroll down and capture N extra viewports per theme (stops early at end)")
    s.add_argument("--resume", action="store_true",
                   help="resume scrolling from the last saved position in shots/<label>/scroll_state.json")
    g = s.add_mutually_exclusive_group(); g.add_argument("--both", action="store_true")
    g.add_argument("--emu", action="store_true"); g.add_argument("--device", action="store_true")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("finish"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--compare", metavar="REPLY", help="the blind-comparison reply file")
    s.add_argument("--kept"); s.add_argument("--noise", type=int)
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("next"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_next)
    s = sub.add_parser("logs"); s.add_argument("run_dir"); s.add_argument("--round"); s.set_defaults(fn=cmd_logs)
    s = sub.add_parser("compare-html"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--kept"); s.add_argument("--embed", action="store_true"); s.add_argument("--open", action="store_true")
    s.set_defaults(fn=cmd_compare_html)
    s = sub.add_parser("status"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("locate"); s.add_argument("run_dir"); s.add_argument("label"); s.set_defaults(fn=cmd_locate)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
