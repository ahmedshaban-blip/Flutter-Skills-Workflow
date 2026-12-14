#!/usr/bin/env python3
"""hillclimb.py - score/compare/tally for a screenshot-judged UI climb. No delegate, no council.

Subcommands
  plan       <run-dir> [--screen NAME] [--criteria a,b,c] [--rounds 4] [--themes light,dark]
  shots      <run-dir> <label> [--both|--emu|--device] [--scroll [N]] [--resume] [--stitch] [--themes ...]
  size       <image> [max-side]                     downscale an image for upload
  brief      <run-dir> <label> [--compare OLD] [--no-clip]
  save       <run-dir> <label> [reply] [--compare OLD] [--clip]
  diff       <run-dir> <kept-round> <new-round> [--fast]
  start      <run-dir> [...]                        capture + prompt: round 0 scores, rounds >= 1 blind A/B; --label final reuses the last kept captures
  finish     <run-dir> <label> [reply] [--clip] [--compare [REPLY]] [--skeptic REPLY] [--api ...]
  settle     <run-dir> [decision] [--list|--clear]  record settled design decisions
  preflight  <dart-path> [--strict]                 0-token static Flutter UI check
  lint       <run-dir> [--path lib] [--strict]      free design lint; writes lint.json before judging
  logs       <run-dir> [--round N]
  compare-html <run-dir> <label> [--kept N] [--embed] [--open]
  status     <run-dir>
  next       <run-dir>
  locate     <run-dir> <label>

Exit code 3 means "decision still pending": a reply was missing or refused.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

PENDING = 3
CLI = os.environ.get("HILLCLIMB_BIN", "hillclimb")
# One reviewer agrees with itself on the same images, so the score floor is a constant,
# never a measured second pass.
NOISE = 1


def nxt(sub, root, rest=""):
    """A copy-pasteable next command. The `hc` wrapper already knows the run dir."""
    tail = "" if CLI == "hc" else f" {root}"
    return f"{CLI} {sub}{tail}" + (f" {rest}" if rest else "")


PROFILES = {
    "small": (360, 640, 1.0),
    "normal": (411, 891, 2.625),
    "large": (430, 932, 3.0),
}
DEFAULT_THEMES = ("light", "dark")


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
        print(f"WARNING: {root}/config.json is missing - run `hillclimb plan {root} --screen ... "
              f"--criteria ...` first. Falling back to unset values; the prompt will say \"{UNSET}\" "
              f"where your answers belong.", file=sys.stderr)
        return {"screen": UNSET, "criteria": [], "rounds": 4, "themes": list(DEFAULT_THEMES), "missing": True}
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


def format_settled(cfg):
    raw = cfg.get("settled")
    if not raw:
        return "(none yet)"
    if isinstance(raw, list):
        return "\n".join(f"- {item}" for item in raw) if raw else "(none yet)"
    return str(raw)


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


def _prepare_upload_dir(src_dir, dst_dir, max_side=1100):
    """Create a flat upload folder with downscaled copies (<= max_side px) so originals stay untouched."""
    if os.path.isdir(dst_dir):
        shutil.rmtree(dst_dir)
    os.makedirs(dst_dir, exist_ok=True)
    imgs = _collect_images(src_dir)
    out_paths = []
    use_pil = _has_pillow()
    for rel, full in imgs:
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
    """Generate a visual pixel-diff heatmap highlighting changes in red."""
    if not _has_pillow():
        return False
    try:
        from PIL import Image, ImageChops
        a = Image.open(old_path).convert("RGB")
        b = Image.open(new_path).convert("RGB")
        if a.size != b.size:
            b = b.resize(a.size, Image.BILINEAR)
        diff = ImageChops.difference(a, b)
        gray_diff = diff.convert("L")
        # Threshold > 12 to ignore minor anti-aliasing/compression noise
        mask = gray_diff.point(lambda p: 210 if p > 12 else 0)
        dimmed = a.convert("L").point(lambda p: int(p * 0.45)).convert("RGB")
        red_overlay = Image.new("RGB", a.size, (255, 59, 48))
        out = Image.composite(red_overlay, dimmed, mask)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        out.save(out_path, optimize=True)
        return True
    except Exception:
        return False


# ---------- plan & settle ----------

def cmd_plan(args):
    root = args.run_dir
    cfg_path = os.path.join(root, "config.json")
    themes = parse_themes(getattr(args, "themes", None))
    if os.path.exists(cfg_path):
        cfg = load(cfg_path)
        if getattr(args, "themes", None):
            cfg["themes"] = themes
            dump(cfg_path, cfg)
        print(f"run already planned: {root}")
    else:
        criteria = [c.strip() for c in (args.criteria or "").split(",") if c.strip()]
        cfg = {
            "screen": args.screen or "main screen",
            "criteria": criteria,
            "rounds": args.rounds,
            "themes": themes,
            "settled": [],
            "created": now(),
            "reviewer": "external vision pass, fresh chat, one per round",
        }
        dump(cfg_path, cfg)
    os.makedirs(os.path.join(root, "shots"), exist_ok=True)
    print(f"screen   : {cfg['screen']}")
    print(f"criteria : {', '.join(cfg['criteria']) or '(not set yet)'}")
    print(f"themes   : {', '.join(cfg.get('themes', DEFAULT_THEMES))}")
    print(f"budget   : {cfg['rounds']} rounds")
    print(f"shots go : {os.path.join(root, 'shots')}/<label>/<theme>/")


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


# ---------- ADB & pixel-exact scroll alignment ----------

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
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        w, h = im.size
        crop = im.crop((0, int(h * 0.10), w, int(h * 0.88)))
        return hashlib.sha256(crop.tobytes()).hexdigest()
    except Exception:
        return hashlib.sha256(png_bytes).hexdigest()


def _theme_fingerprints(shots_dir):
    """Map theme -> one content fingerprint over that theme's images (order-independent)."""
    by_theme = {}
    for rel, full in _collect_images(shots_dir):
        parts = re.split(r"[\\/]", rel)
        theme = next((p for p in parts if p in ("light", "dark")), parts[0])
        with open(full, "rb") as fh:
            by_theme.setdefault(theme, []).append(_content_fingerprint(fh.read()))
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


def _to_gray_strip(im, width=64, scale_y=1):
    from PIL import Image
    h = max(1, im.size[1] // scale_y)
    return im.convert("L").resize((width, h), Image.BILINEAR)


def _detect_static_chrome(prev_im, curr_im):
    from PIL import ImageChops
    h = prev_im.size[1]
    ga = _to_gray_strip(prev_im, width=64, scale_y=1)
    gb = _to_gray_strip(curr_im, width=64, scale_y=1)
    diff = ImageChops.difference(ga, gb).tobytes()
    stride = 64

    min_top, max_top = int(h * 0.04), int(h * 0.30)
    header_h = min_top
    for y in range(min_top, max_top):
        row = diff[y * stride:(y + 1) * stride]
        if (sum(row) / stride) > 3.0:
            header_h = y
            break

    min_bot, max_bot = int(h * 0.70), int(h * 0.96)
    footer_y = max_bot
    for y in range(max_bot - 1, min_bot - 1, -1):
        row = diff[y * stride:(y + 1) * stride]
        if (sum(row) / stride) > 3.0:
            footer_y = y + 1
            break

    if footer_y - header_h < int(h * 0.35):
        return int(h * 0.10), int(h * 0.90)
    return header_h, footer_y


def _pick_textured_band(gray_im, top_y, bot_y, band_h):
    w, h = gray_im.size
    data = gray_im.tobytes()
    max_start = max(top_y, min(bot_y - band_h, top_y + (bot_y - top_y) // 2))
    best_y, best_score = top_y, -1
    step = max(2, band_h // 8)
    for y0 in range(top_y, max_start + 1, step):
        score = 0
        for y in range(y0, min(y0 + band_h, h - 1), 2):
            r0 = data[y * w:(y + 1) * w]
            r1 = data[(y + 1) * w:(y + 2) * w]
            score += sum(abs(a - b) for a, b in zip(r0, r1))
            score += sum(abs(r0[i] - r0[i + 1]) for i in range(0, w - 1, 2))
        if score > best_score:
            best_score, best_y = score, y0
    return best_y


def _find_scroll_shift(prev_im, curr_im, header_h, footer_y):
    from PIL import ImageChops
    vp_h = footer_y - header_h
    if vp_h < 80:
        return None, 999.0

    ga_full = _to_gray_strip(prev_im, width=64, scale_y=1)
    gb_full = _to_gray_strip(curr_im, width=64, scale_y=1)
    vp_diff = ImageChops.difference(
        ga_full.crop((0, header_h, 64, footer_y)),
        gb_full.crop((0, header_h, 64, footer_y)),
    ).tobytes()
    if (sum(vp_diff) / max(1, len(vp_diff))) < 1.2:
        return 0, 0.0

    scale = 4
    ga_c = _to_gray_strip(prev_im, width=48, scale_y=scale)
    gb_c = _to_gray_strip(curr_im, width=48, scale_y=scale)
    hc_top, hc_bot = header_h // scale, footer_y // scale
    vpc_h = hc_bot - hc_top
    band_c = max(16, min(48, vpc_h // 4))
    band_y_c = _pick_textured_band(gb_c, hc_top, hc_bot, band_c)
    tmpl_c = gb_c.crop((0, band_y_c, 48, band_y_c + band_c))

    max_shift_c = hc_bot - (band_y_c + band_c)
    if max_shift_c <= 2:
        return None, 999.0

    candidates = []
    for sc in range(2, max_shift_c + 1):
        patch = ga_c.crop((0, band_y_c + sc, 48, band_y_c + sc + band_c))
        d = ImageChops.difference(tmpl_c, patch).tobytes()
        candidates.append((sum(d) / len(d), sc * scale))
    candidates.sort(key=lambda x: x[0])

    band_h = max(64, min(180, vp_h // 4))
    band_y = max(header_h, min(footer_y - band_h - 8, band_y_c * scale))
    tmpl_f = gb_full.crop((0, band_y, 64, band_y + band_h))
    max_shift = footer_y - (band_y + band_h)

    tested, best_shift, best_mae = set(), None, 999.0
    for _, approx in candidates[:3]:
        for s in range(max(8, approx - scale * 2), min(max_shift, approx + scale * 2) + 1):
            if s in tested:
                continue
            tested.add(s)
            patch = ga_full.crop((0, band_y + s, 64, band_y + s + band_h))
            d = ImageChops.difference(tmpl_f, patch).tobytes()
            mae = sum(d) / len(d)
            if mae < best_mae:
                best_mae, best_shift = mae, s

    if best_shift is None:
        return None, 999.0

    overlap = vp_h - best_shift
    if overlap >= 40:
        ov_a = ga_full.crop((0, header_h + best_shift, 64, footer_y))
        ov_b = gb_full.crop((0, header_h, 64, header_h + overlap))
        d = ImageChops.difference(ov_a, ov_b).tobytes()
        full_mae = sum(d) / len(d)
    else:
        full_mae = best_mae

    if full_mae > 14.0:
        return None, full_mae
    return best_shift, full_mae


def _compose_page(header_im, body_im, footer_im):
    from PIL import Image
    w = body_im.size[0]
    hh = header_im.size[1] if header_im else 0
    bh = body_im.size[1]
    fh = footer_im.size[1] if footer_im else 0
    canvas = Image.new("RGB", (w, hh + bh + fh))
    y = 0
    if header_im and hh > 0:
        canvas.paste(header_im, (0, y))
        y += hh
    canvas.paste(body_im, (0, y))
    y += bh
    if footer_im and fh > 0:
        canvas.paste(footer_im, (0, y))
    return canvas


def _vstack(strips):
    from PIL import Image
    w = strips[0].size[0]
    out = Image.new("RGB", (w, sum(im.size[1] for im in strips)))
    y = 0
    for im in strips:
        out.paste(im, (0, y))
        y += im.size[1]
    return out


def _slow_drag_down(cx, y_bot, y_top, dur_ms, target):
    adb(["shell", "input", "swipe", str(cx), str(y_bot), str(cx), str(y_top), str(dur_ms)], target)
    time.sleep(0.65)


def _capture_for_device(root, label, target, dev_prefix, themes, scroll_steps, resume, want_stitch,
                        use_exact, out_dir, scroll_state, state_path, taken, stitched_files):
    w, h = _adb_size(target) if (scroll_steps > 0 or resume) else (1080, 2400)
    cx, y_bot, y_top, dur = w // 2, int(h * 0.78), int(h * 0.20), 1250
    cache_dir = os.path.join(root, ".scroll_cache", label, dev_prefix or "default")

    for theme in themes:
        state_key = f"{dev_prefix}/{theme}" if dev_prefix else theme
        theme_dir = os.path.join(out_dir, dev_prefix, theme) if dev_prefix else os.path.join(out_dir, theme)
        os.makedirs(theme_dir, exist_ok=True)
        adb(["shell", "cmd", "uimode", "night", "yes" if theme == "dark" else "no"], target)
        time.sleep(1.2)

        prev_theme = scroll_state.get(state_key, {}) if resume else {}
        if resume and prev_theme.get("reached_end"):
            print(f"{state_key}: already reached end of page at step {prev_theme.get('last_step', 0)}, skipping")
            continue

        if not use_exact:
            if resume and prev_theme:
                sw = prev_theme.get("swipe", {})
                t_cx, t_y_bot, t_y_top, t_dur = sw.get("cx", cx), sw.get("y_bot", y_bot), sw.get("y_top", y_top), sw.get("duration_ms", dur)
                start_step = int(prev_theme.get("last_step", 0))
                prior_swipes = int(prev_theme.get("swipes_done", start_step))
                last_fp = prev_theme.get("last_fingerprint", "")
                last_image = prev_theme.get("last_image", os.path.join(state_key, "screen.png"))
                cur_bytes = _adb_screencap(target)
                cur_fp = _content_fingerprint(cur_bytes)
                replayed = 0
                if cur_fp != last_fp and prior_swipes > 0:
                    print(f"{state_key}: restoring scroll position ({prior_swipes} swipes)...")
                    for _ in range(prior_swipes):
                        _slow_drag_down(t_cx, t_y_bot, t_y_top, t_dur, target)
                        replayed += 1
                    cur_bytes = _adb_screencap(target)
                    cur_fp = _content_fingerprint(cur_bytes)
                prev_fp, swipes_done, swipes_to_unwind = cur_fp, prior_swipes, replayed
            else:
                t_cx, t_y_bot, t_y_top, t_dur = cx, y_bot, y_top, dur
                start_step = 0
                prev_bytes = _adb_screencap(target)
                prev_fp = _content_fingerprint(prev_bytes)
                path = os.path.join(theme_dir, "screen.png")
                with open(path, "wb") as fh:
                    fh.write(prev_bytes)
                taken.append((path, theme, "default", target))
                last_image = os.path.relpath(path, out_dir)
                print(f"captured {path}")
                swipes_done = swipes_to_unwind = 0

            reached_end, last_step = False, start_step
            for i in range(1, scroll_steps + 1):
                step = start_step + i
                _slow_drag_down(t_cx, t_y_bot, t_y_top, t_dur, target)
                cur_bytes = _adb_screencap(target)
                cur_fp = _content_fingerprint(cur_bytes)
                if cur_fp == prev_fp:
                    reached_end = True
                    print(f"{state_key} scroll {step}: reached end of page, stopping early")
                    break
                swipes_done += 1
                swipes_to_unwind += 1
                last_step = step
                spath = os.path.join(theme_dir, f"screen-scroll-{step}.png")
                with open(spath, "wb") as fh:
                    fh.write(cur_bytes)
                taken.append((spath, theme, f"scroll-{step}", target))
                last_image = os.path.relpath(spath, out_dir)
                print(f"captured {spath}")
                prev_fp = cur_fp

            scroll_state[state_key] = {
                "mode": "approximate", "device": target, "screen_size": [w, h],
                "swipe": {"cx": t_cx, "y_bot": t_y_bot, "y_top": t_y_top, "duration_ms": t_dur},
                "last_step": last_step, "swipes_done": swipes_done,
                "offset_px": swipes_done * max(0, t_y_bot - t_y_top),
                "reached_end": reached_end, "last_image": last_image,
                "last_fingerprint": prev_fp, "updated": now(),
            }
            dump(state_path, scroll_state)
            for _ in range(swipes_to_unwind):
                adb(["shell", "input", "swipe", str(t_cx), str(t_y_top), str(t_cx), str(t_y_bot), "400"], target)
                time.sleep(0.45)
            continue

        # Exact pixel-aligned non-overlapping capture (Pillow)
        from PIL import Image
        os.makedirs(cache_dir, exist_ok=True)
        tail_cache = os.path.join(cache_dir, f"{theme}-tail.png")
        full_cache = os.path.join(cache_dir, f"{theme}-body.png")

        if resume and prev_theme:
            sw = prev_theme.get("swipe", {})
            t_cx, t_y_bot, t_y_top, t_dur = sw.get("cx", cx), sw.get("y_bot", y_bot), sw.get("y_top", y_top), sw.get("duration_ms", dur)
            start_step = int(prev_theme.get("last_step", 0))
            prior_swipes = int(prev_theme.get("swipes_done", 0))
            last_fp = prev_theme.get("last_fingerprint", "")
            last_image = prev_theme.get("last_image", os.path.join(state_key, "screen.png"))
            header_h, footer_y = prev_theme.get("header_h"), prev_theme.get("footer_y")
            total_content_px = int(prev_theme.get("total_content_px", 0))

            cur_bytes = _adb_screencap(target)
            cur_fp = _content_fingerprint(cur_bytes)
            replayed = 0
            if cur_fp != last_fp and prior_swipes > 0:
                print(f"{state_key}: restoring scroll position ({prior_swipes} swipes)...")
                for _ in range(prior_swipes):
                    _slow_drag_down(t_cx, t_y_bot, t_y_top, t_dur, target)
                    replayed += 1
                cur_bytes = _adb_screencap(target)
                cur_fp = _content_fingerprint(cur_bytes)
            prev_im = Image.open(io.BytesIO(cur_bytes)).convert("RGB")
            prev_fp, swipes_done, swipes_to_unwind = cur_fp, prior_swipes, replayed
            pending_strips = [Image.open(tail_cache).convert("RGB")] if os.path.exists(tail_cache) else []
            stitched_strips = [Image.open(full_cache).convert("RGB")] if (want_stitch and os.path.exists(full_cache)) else []
        else:
            t_cx, t_y_bot, t_y_top, t_dur = cx, y_bot, y_top, dur
            start_step = 0
            first_bytes = _adb_screencap(target)
            prev_fp = _content_fingerprint(first_bytes)
            prev_im = Image.open(io.BytesIO(first_bytes)).convert("RGB")
            path = os.path.join(theme_dir, "screen.png")
            with open(path, "wb") as fh:
                fh.write(first_bytes)
            taken.append((path, theme, "default", target))
            last_image = os.path.relpath(path, out_dir)
            print(f"captured {path}")
            swipes_done = swipes_to_unwind = total_content_px = 0
            header_h = footer_y = None
            pending_strips, stitched_strips = [], []

        im_w, im_h = prev_im.size
        first_im = prev_im
        header_im = footer_im = None
        reached_end, last_step, pages_emitted, raw_swipes = False, start_step, 0, 0
        max_raw_swipes = max(scroll_steps * 3 + 2, 4) if scroll_steps > 0 else 0
        new_body_buffer = _vstack(pending_strips) if pending_strips else None

        while pages_emitted < scroll_steps and raw_swipes < max_raw_swipes:
            _slow_drag_down(t_cx, t_y_bot, t_y_top, t_dur, target)
            raw_swipes += 1
            cur_bytes = _adb_screencap(target)
            cur_fp = _content_fingerprint(cur_bytes)
            if cur_fp == prev_fp:
                reached_end = True
                print(f"{state_key}: reached end of page after {swipes_done} swipe(s)")
                break

            curr_im = Image.open(io.BytesIO(cur_bytes)).convert("RGB")
            det_h, det_f = _detect_static_chrome(prev_im, curr_im)
            if header_h is None:
                header_h, footer_y = det_h, det_f
                if not resume:
                    total_content_px = footer_y - header_h
                    if want_stitch:
                        stitched_strips.append(first_im.crop((0, header_h, im_w, footer_y)))
            else:
                header_h = min(header_h, det_h)
                footer_y = max(footer_y, det_f)

            vp_h = footer_y - header_h
            shift_px, mae = _find_scroll_shift(prev_im, curr_im, header_h, footer_y)
            if shift_px == 0:
                reached_end = True
                print(f"{state_key}: reached end of page (0px movement)")
                break

            swipes_done += 1
            swipes_to_unwind += 1

            if shift_px is None:
                print(f"{state_key}: overlap match uncertain (mae={mae:.1f}); saving raw fallback", file=sys.stderr)
                last_step += 1
                pages_emitted += 1
                spath = os.path.join(theme_dir, f"screen-scroll-{last_step}.png")
                with open(spath, "wb") as fh:
                    fh.write(cur_bytes)
                taken.append((spath, theme, f"scroll-{last_step}", target))
                last_image = os.path.relpath(spath, out_dir)
                print(f"captured {spath} (fallback)")
                if want_stitch:
                    stitched_strips.append(curr_im.crop((0, header_h, im_w, footer_y)))
                total_content_px += vp_h
                prev_im, prev_fp = curr_im, cur_fp
                continue

            new_strip = curr_im.crop((0, footer_y - shift_px, im_w, footer_y))
            total_content_px += shift_px
            if want_stitch:
                stitched_strips.append(new_strip)
            new_body_buffer = new_strip if new_body_buffer is None else _vstack([new_body_buffer, new_strip])
            header_im = curr_im.crop((0, 0, im_w, header_h)) if header_h > 0 else None
            footer_im = curr_im.crop((0, footer_y, im_w, im_h)) if footer_y < im_h else None

            while new_body_buffer is not None and new_body_buffer.size[1] >= vp_h and pages_emitted < scroll_steps:
                page_body = new_body_buffer.crop((0, 0, im_w, vp_h))
                rem_h = new_body_buffer.size[1] - vp_h
                new_body_buffer = new_body_buffer.crop((0, vp_h, im_w, new_body_buffer.size[1])) if rem_h > 0 else None
                last_step += 1
                pages_emitted += 1
                spath = os.path.join(theme_dir, f"screen-scroll-{last_step}.png")
                _compose_page(header_im, page_body, footer_im).save(spath, optimize=True)
                taken.append((spath, theme, f"scroll-{last_step}", target))
                last_image = os.path.relpath(spath, out_dir)
                print(f"captured {spath} (exact, 0px overlap, shift={shift_px}px)")

            prev_im, prev_fp = curr_im, cur_fp

        if reached_end and new_body_buffer is not None and new_body_buffer.size[1] >= 24 and pages_emitted < scroll_steps:
            if header_h is None:
                header_h, footer_y = int(im_h * 0.10), int(im_h * 0.90)
            header_im = header_im or (prev_im.crop((0, 0, im_w, header_h)) if header_h > 0 else None)
            footer_im = footer_im or (prev_im.crop((0, footer_y, im_w, im_h)) if footer_y < im_h else None)
            last_step += 1
            pages_emitted += 1
            spath = os.path.join(theme_dir, f"screen-scroll-{last_step}.png")
            _compose_page(header_im, new_body_buffer, footer_im).save(spath, optimize=True)
            taken.append((spath, theme, f"scroll-{last_step}", target))
            last_image = os.path.relpath(spath, out_dir)
            print(f"captured {spath} (exact final tail, {new_body_buffer.size[1]}px new content)")
            new_body_buffer = None

        if new_body_buffer is not None and not reached_end:
            new_body_buffer.save(tail_cache)
        elif os.path.exists(tail_cache):
            os.remove(tail_cache)

        if want_stitch:
            stitched_dir = os.path.join(root, "stitched", label)
            os.makedirs(stitched_dir, exist_ok=True)
            prefix = f"{dev_prefix}-" if dev_prefix else ""
            stitched_path = os.path.join(stitched_dir, f"{prefix}{theme}.png")
            if stitched_strips:
                full_body = _vstack(stitched_strips)
                full_body.save(full_cache)
                h_im = header_im or (prev_im.crop((0, 0, im_w, header_h)) if header_h else None)
                f_im = footer_im or (prev_im.crop((0, footer_y, im_w, im_h)) if (footer_y and footer_y < im_h) else None)
                _compose_page(h_im, full_body, f_im).save(stitched_path, optimize=True)
            else:
                prev_im.save(stitched_path, optimize=True)
            stitched_files.append(stitched_path)
            print(f"stitched {stitched_path} (local inspection only, excluded from reviewer)")

        scroll_state[state_key] = {
            "mode": "exact-pixel", "device": target, "screen_size": [im_w, im_h],
            "swipe": {"cx": t_cx, "y_bot": t_y_bot, "y_top": t_y_top, "duration_ms": t_dur},
            "header_h": header_h, "footer_y": footer_y, "last_step": last_step,
            "swipes_done": swipes_done, "total_content_px": total_content_px,
            "offset_px": max(0, total_content_px - ((footer_y - header_h) if (header_h is not None and footer_y is not None) else 0)),
            "reached_end": reached_end, "last_image": last_image,
            "last_fingerprint": prev_fp, "updated": now(),
        }
        dump(state_path, scroll_state)

        for _ in range(swipes_to_unwind):
            adb(["shell", "input", "swipe", str(t_cx), str(t_y_top), str(t_cx), str(t_y_bot), "400"], target)
            time.sleep(0.45)

    adb(["shell", "cmd", "uimode", "night", "no"], target)


def cmd_shots(args):
    root, label = args.run_dir, args.label
    if not shutil.which("adb"):
        die("adb not found. Add platform-tools to PATH, or use `flutter screenshot` (see references/capture.md).")
    devices = _adb_devices()
    if not devices:
        die("no device/emulator authorised. Run `adb devices` and accept the prompt on the phone.")

    if args.both:
        if len(devices) < 2:
            die(f"--both needs two devices, found: {devices or 'none'}")
        targets = devices[:2]
    elif args.emu:
        t = next((d for d in devices if d.startswith("emulator-")), None)
        if not t:
            die("no emulator attached")
        targets = [t]
    elif args.device:
        t = next((d for d in devices if not d.startswith("emulator-")), None)
        if not t:
            die("no physical device attached")
        targets = [t]
    else:
        if len(devices) > 1:
            die(f"multiple devices attached ({', '.join(devices)}); pass --emu, --device, or --both")
        targets = [devices[0]]

    cfg = config_for(root) if os.path.exists(os.path.join(root, "config.json")) else {}
    themes = parse_themes(getattr(args, "themes", None), cfg)
    out_dir = os.path.join(root, "shots", label)
    os.makedirs(out_dir, exist_ok=True)
    scroll_steps = getattr(args, "scroll", 0) or 0
    resume = bool(getattr(args, "resume", False))
    want_stitch = bool(getattr(args, "stitch", False))
    state_path = os.path.join(out_dir, "scroll_state.json")
    scroll_state = load(state_path, {}) if resume else {}
    if resume and not scroll_state:
        die(f"no saved scroll state in {state_path}; capture without --resume first")
    if resume and scroll_steps <= 0:
        scroll_steps = 1

    use_exact = (scroll_steps > 0 or resume or want_stitch) and _has_pillow()
    if (scroll_steps > 0 or resume or want_stitch) and not use_exact:
        print("WARNING: Pillow not installed; using approximate scroll. Run `pip install Pillow` for exact pages.", file=sys.stderr)

    manifest_path = os.path.join(out_dir, "manifest.json")
    existing_manifest = load(manifest_path, {}) if resume else {}
    taken = [(os.path.join(out_dir, img["file"]), img.get("theme", ""), img.get("state", ""), img.get("device", ""))
             for img in existing_manifest.get("images", [])]
    stitched_files = []

    for dev in targets:
        dev_prefix = ("emu" if dev.startswith("emulator-") else "device") if len(targets) > 1 else ""
        if len(targets) > 1 and dev_prefix == "emu" and sum(1 for d in targets if d.startswith("emulator-")) > 1:
            dev_prefix = dev.replace(":", "_")
        elif len(targets) > 1 and dev_prefix == "device" and sum(1 for d in targets if not d.startswith("emulator-")) > 1:
            dev_prefix = dev.replace(":", "_")
        _capture_for_device(
            root, label, dev, dev_prefix, themes, scroll_steps, resume, want_stitch,
            use_exact, out_dir, scroll_state, state_path, taken, stitched_files,
        )

    manifest = {
        "label": label,
        "when": now(),
        "devices": targets,
        "themes": themes,
        "theme_note": "theme toggled with `adb shell cmd uimode night`; ignore if the app hard-codes its theme",
        "scroll_state": "scroll_state.json",
        "images": [{"file": os.path.relpath(pth, out_dir), "theme": th, "state": st, "device": dv}
                   for pth, th, st, dv in taken],
    }
    if stitched_files:
        manifest["stitched_local_only"] = [os.path.relpath(p, root) for p in stitched_files]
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


# ---------- brief (blind A/B + auto upload resize + clipboard) ----------

def cmd_brief(args):
    root, label = args.run_dir, args.label
    cfg = config_for(root)
    no_clip = bool(getattr(args, "no_clip", False))
    themes = cfg.get("themes") or list(DEFAULT_THEMES)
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

        src_for = {"kept": os.path.join(root, "shots", args.compare), "new": os.path.join(root, "shots", label)}
        dir_a = os.path.join(upload_root, "A")
        dir_b = os.path.join(upload_root, "B")
        _prepare_upload_dir(src_for[mapping["A"]], dir_a)
        _prepare_upload_dir(src_for[mapping["B"]], dir_b)

        template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "compare.md"), encoding="utf-8").read()
        out = os.path.join(rd(root, label), "prompt-compare.md")
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the screen"))
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**" for c in criteria))
                .replace("{{SETTLED}}", format_settled(cfg)))
        open(out, "w", encoding="utf-8").write(body)
        copied = False if no_clip else _clip_copy(body)
        print(f"prompt   : {out}" + ("  [copied to clipboard]" if copied else ""))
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
        body = (template
                .replace("{{SCREEN}}", cfg.get("screen", "the screen"))
                .replace("{{PRODUCT}}", cfg.get("product", "(describe the app in one line here)"))
                .replace("{{THEMES}}", ", ".join(themes))
                .replace("{{CRITERIA}}", "\n".join(f"- **{c}**: " for c in cfg.get("criteria", [])) or "(three to five criteria)")
                .replace("{{SETTLED}}", format_settled(cfg)))
        open(out, "w", encoding="utf-8").write(body)
        copied = False if no_clip else _clip_copy(body)
        print(f"prompt : {out}" + ("  [copied to clipboard]" if copied else ""))
        print(f"attach : all images in {os.path.abspath(upload_root)}/  (resized <=1100px)")
        print(f"then   : {nxt('finish', root, f'{label} --clip')}")


# ---------- optional --api reviewer (stdlib only) ----------

# Model families, so the script can refuse a judge that shares the builder's model.
ORCH_FAMILY = {
    "gemini": "google", "antigravity": "google", "agy": "google",
    "openai": "openai", "codex": "openai", "chatgpt": "openai",
    "claude": "anthropic", "claude-code": "anthropic", "opus": "anthropic", "sonnet": "anthropic",
}


def _call_vision_api(provider, prompt_text, image_entries, model=None, api_url=None):
    """Call Gemini or OpenAI-compatible Vision API using stdlib urllib only.

    image_entries: list of (label_text, file_path)
    """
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


# ---------- save / diff ----------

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

    # A contested round gets one skeptic pass; every other outcome decides now.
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
    """Write the skeptic brief and print the one follow-up command."""
    template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "skeptic.md"),
                    encoding="utf-8").read()
    cfg = config_for(root)
    if case == "same":
        question = ("You compared these captures of the same screen and called them equivalent. "
                    "Look harder: is there a concrete difference that matters to a real user? "
                    "Name it with evidence, or reply `nothing concrete` (leave `confirmed` empty).")
    else:
        question = ("You named one regression in the newer capture: " + (regression_text or "") +
                    ". Confirm it with evidence, or retract it and say precisely why.")
    body = (template.replace("{{SCREEN}}", cfg.get("screen", "the screen"))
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
    mapping = compare.get("mapping") or {"A": "new", "B": "kept"}
    new_letter = "A" if mapping.get("A") == "new" else "B"
    pick = better.get("overall")
    blocking = [r for r in (compare.get("regressions") or []) if r.get("worse_in") == new_letter]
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
        if c.get("complete") and c.get("better_overall") == "new":
            done.append(d)
        elif not c and v.get("complete"):
            done.append(d)
    return max(done, key=int) if done else None


ACTION = """
\033[1m--- ACTION REQUIRED from you (one step) ---\033[0m
 1. Open a NEW chat in another model window (a different model, not this agent).
 2. Attach the resized images from the folder above, and paste (already on your clipboard!).
 3. Copy its reply, then run:

    \033[1m{cmd}\033[0m
"""


def cmd_start(args):
    root = args.run_dir
    if args.label != "final" and not args.golden and not shutil.which("adb"):
        die("adb is not on PATH, so there is nothing to capture from. Install platform-tools, "
            "or capture with golden tests and pass --golden (see references/capture.md).")
    if not os.path.exists(os.path.join(root, "config.json")):
        if not (args.screen and args.criteria):
            die('first run needs --screen "..." and --criteria "a,b,c". After that they are remembered.')
        cmd_plan(argparse.Namespace(run_dir=root, screen=args.screen, criteria=args.criteria,
                                    rounds=args.rounds, themes=args.themes))
        print()
    label = str(args.label or pick_label(root))
    is_final = label == "final"
    is_baseline = label in ("0", "review")

    if not is_final:
        cmd_lint(argparse.Namespace(run_dir=root, path=getattr(args, "lint_path", None) or "lib",
                                    strict=bool(getattr(args, "strict", False))))
        print()

    if is_final:
        print("--final: reusing the last kept captures; no new capture")
    elif args.golden:
        print(f"--golden: using the images already in {os.path.join(root, 'shots', label)}/")
    else:
        cmd_shots(argparse.Namespace(
            run_dir=root, label=label, both=args.both, emu=args.emu, device=args.device,
            scroll=args.scroll, resume=args.resume, stitch=args.stitch, themes=args.themes,
        ))
    print()

    no_clip = args.no_clip or bool(args.api)

    if not is_final and not is_baseline:
        # Rounds >= 1: one blind comparison against the last kept round. No score pass.
        kept = args.kept or last_kept(root, exclude=label)
        if not kept or kept == label:
            die(f"round {label} needs a kept round to compare against; run the baseline first")
        if phantom_guard(root, label, kept):
            sys.exit(PENDING)
        cmd_brief(argparse.Namespace(run_dir=root, label=label, compare=kept, no_clip=no_clip))
        if args.api:
            _run_api_compare(root, label, kept, args.api, args.api_model, args.api_url, fast=True)
            return
        print(ACTION.format(cmd=f"{nxt('finish', root, f'{label} --compare --clip')}"))
        return

    # Baseline (round 0) or final: a single score pass. The final pass reuses the last kept captures.
    shots_label = None
    if is_final:
        shots_label = args.kept or last_kept(root, exclude=label)
        if not shots_label:
            die("--final needs a kept round; run at least one judged round first")
    cmd_brief(argparse.Namespace(run_dir=root, label=label, compare=None, no_clip=no_clip,
                                 shots_label=shots_label))
    if args.api:
        prompt_path = os.path.join(rd(root, label), "prompt.md")
        prompt_text = open(prompt_path, encoding="utf-8").read()
        imgs = [(rel, full) for rel, full in _collect_images(os.path.join(root, "upload", label))]
        print(f"\ncalling {args.api} vision API ({len(imgs)} image(s))...")
        reply_text = _call_vision_api(args.api, prompt_text, imgs, args.api_model, args.api_url)
        reply_file = os.path.join(rd(root, label), "api-reply.txt")
        open(reply_file, "w", encoding="utf-8").write(reply_text)
        cmd_finish(argparse.Namespace(
            run_dir=root, label=label, reply=reply_file, compare=None, clip=False,
            kept=args.kept, fast=False, api=args.api, api_model=args.api_model, api_url=args.api_url,
            no_clip=True,
        ))
        return

    print(ACTION.format(cmd=f"{nxt('finish', root, f'{label} --clip')}"))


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
        print(f"next: {nxt('status', root)}     # then write the final report")
        return
    if label in ("0", "review"):
        print(f"next: {nxt('start', root)}     # change the design, then capture round 1")
        return
    # Rounds >= 1 are decided with --compare; a plain score reply is not part of the loop.
    print(f"next: {nxt('start', root)}")


def cmd_next(args):
    root = args.run_dir
    if not os.path.exists(os.path.join(root, "config.json")):
        print(nxt('start', root, '--screen "<screen name>" --criteria "clarity,layout,spacing"'))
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


# ---------- 0-token Flutter static preflight check ----------

PREFLIGHT_RULES = [
    ("hardcoded-color", re.compile(r"\bColor\s*\(\s*0x[0-9a-fA-F]{6,8}\s*\)"),
     "Hard-coded hex Color(...); prefer Theme.of(context).colorScheme tokens for dark mode."),
    ("raw-grey-bw", re.compile(r"\bColors\.(grey|black\d*|white\d*)\b"),
     "Raw Colors.grey/black/white; check contrast and dark mode with colorScheme.onSurface."),
    ("raw-fontsize", re.compile(r"\bfontSize\s*:\s*\d"),
     "Raw fontSize; prefer Material 3 textTheme tokens (titleMedium, bodyMedium, labelSmall)."),
    ("wide-fixed-box", re.compile(r"\bwidth\s*:\s*(3[2-9]\d|[4-9]\d\d|\d{4,})\b"),
     "Fixed width >= 320px; risks horizontal overflow on 320dp screens."),
]


def cmd_preflight(args):
    target = args.target
    dart_files = []
    if os.path.isfile(target) and target.endswith(".dart"):
        dart_files = [target]
    elif os.path.isdir(target):
        for dp, _, files in os.walk(target):
            for f in sorted(files):
                if f.endswith(".dart") and not f.endswith((".g.dart", ".freezed.dart")):
                    dart_files.append(os.path.join(dp, f))
    else:
        die(f"preflight: path not found or not a .dart file/dir: {target}")

    issues = []
    for path in dart_files:
        text = open(path, encoding="utf-8", errors="ignore").read()
        lines = text.splitlines()
        if "Scaffold(" in text and "SafeArea(" not in text:
            issues.append((path, 1, "missing-safearea", "Scaffold found without SafeArea; verify status/gesture bar insets."))
        if "MaterialApp(" in text and "debugShowCheckedModeBanner: false" not in text:
            issues.append((path, 1, "debug-banner", "MaterialApp without `debugShowCheckedModeBanner: false`; banner leaks into shots."))
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            for code, rx, msg in PREFLIGHT_RULES:
                if rx.search(line):
                    issues.append((path, idx, code, msg))

    if not issues:
        print(f"preflight OK: checked {len(dart_files)} file(s), 0 UI warnings.")
        return

    print(f"preflight: {len(issues)} warning(s) across {len(dart_files)} file(s):\n")
    for path, lineno, code, msg in issues:
        print(f"  [{code:<16}] {path}:{lineno}")
        print(f"                     {msg}")
    if args.strict:
        sys.exit(1)


# ---------- free design lint (0 tokens) ----------

LINT_WHITELIST = re.compile(r"theme|typography|text_theme", re.I)
LINT_RAW_FONT = re.compile(r"fontSize:\s*\d")
LINT_HEX = re.compile(r"Color\(0x")
LINT_NAMED = re.compile(r"Colors\.[a-z]")
LINT_SIZE = re.compile(r"\b(height|width):\s*(\d{1,2})(\.\d+)?\b")
LINT_TOUCH = re.compile(r"\b(Button|IconButton|InkWell|GestureDetector|ListTile)\b")
LINT_TEXT_SCALE = re.compile(r"textScalerOf|TextScaler|textScaleFactor")


def _dart_files(path):
    if os.path.isfile(path) and path.endswith(".dart"):
        return [path]
    found = []
    if os.path.isdir(path):
        for dp, _, files in os.walk(path):
            for f in sorted(files):
                if f.endswith(".dart") and not f.endswith((".g.dart", ".freezed.dart")):
                    found.append(os.path.join(dp, f))
    return found


def cmd_lint(args):
    root = args.run_dir
    path = getattr(args, "path", None) or "lib"
    files = _dart_files(path)
    findings = []
    text_scale_found = False
    for fp in files:
        text = open(fp, encoding="utf-8", errors="ignore").read()
        lines = text.splitlines()
        text_scale_found = text_scale_found or bool(LINT_TEXT_SCALE.search(text))
        whitelisted = bool(LINT_WHITELIST.search(fp))
        for i, line in enumerate(lines, 1):
            if line.strip().startswith("//"):
                continue
            if not whitelisted and LINT_RAW_FONT.search(line):
                findings.append((fp, i, "raw-fontsize", "suspect",
                                 "Raw fontSize; use the Material 3 textTheme tokens."))
            if not whitelisted and (LINT_HEX.search(line) or LINT_NAMED.search(line)):
                findings.append((fp, i, "hardcoded-color", "suspect",
                                 "Hard-coded Color; use Theme.of(context).colorScheme."))
            m = LINT_SIZE.search(line)
            if m and float(m.group(2)) < 48:
                near = LINT_TOUCH.search("".join(lines[max(0, i - 4):i + 3]))
                level = "suspect" if near else "info"
                findings.append((fp, i, "touch-target", level,
                                 f"{m.group(1)} {m.group(2)} < 48dp"
                                 + (" on an interactive control." if near else ".")))
    if files and not text_scale_found:
        findings.append((path, 0, "text-scale", "warning",
                         "no text-scale handling found; test at textScaler 1.3"))

    suspects = [f for f in findings if f[3] == "suspect"]
    info = [f for f in findings if f[3] == "info"]
    if findings:
        print(f"lint: {len(files)} dart file(s), {len(suspects)} suspect(s), {len(info)} info")
        for fp, lineno, check, level, msg in findings:
            where = f"{fp}:{lineno}" if lineno else fp
            print(f"  [{level:<7}] {check:<15} {where}")
            print(f"            {msg}")
    else:
        print(f"lint OK: checked {len(files)} dart file(s), no suspects.")

    dump(os.path.join(root, "lint.json"), {
        "path": path, "files": len(files), "suspects": len(suspects),
        "findings": [{"file": fp, "line": lineno, "check": check, "level": level, "message": msg}
                     for fp, lineno, check, level, msg in findings],
        "saved": now(),
    })
    if getattr(args, "strict", False) and suspects:
        die(f"lint --strict: {len(suspects)} suspect(s); fix them before capturing", 1)


# ---------- reporting views (logs + compare-html with Diff Heatmap) ----------

def round_rows(root):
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
        c = row["compare"]
        if c.get("skeptic_pending"):
            return "pending"
        if c.get("decision"):
            return c["decision"]
        pick = c.get("better_overall")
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
.grid.cols3 { grid-template-columns: repeat(3, 1fr); }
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

    new_imgs = dict(_collect_images(os.path.join(root, "shots", label)))
    old_imgs = dict(_collect_images(os.path.join(root, "shots", kept))) if kept else {}
    pairs = sorted(set(new_imgs) | set(old_imgs))
    html_path = os.path.join(root, f"review-{label}.html")
    has_diff = bool(kept) and _has_pillow()

    parts = [f"<!doctype html><meta charset='utf-8'><title>{label} review</title><style>{CSS}</style>"]
    parts.append(f"<h1>{cfg.get('screen')} — round {label}</h1>")
    state = state_of(rows[label])
    score = rows[label].get("score") or {}
    comp = rows[label].get("compare") or {}
    parts.append(f"<div class='meta'>state <span class='pill {state}'>{state}</span>")
    if kept:
        parts.append(f" · compared against round {kept}")
    warning = bias_warning(root)
    if warning:
        parts.append(f" · <span style='color:#ffb4b4'>{warning}</span>")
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

    def img_src(fpath):
        if args.embed:
            with open(fpath, "rb") as fh:
                return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")
        return os.path.relpath(fpath, os.path.dirname(html_path)).replace(os.sep, "/")

    grid_cls = "grid cols3" if has_diff else "grid"
    parts.append(f"<h2>Captures</h2><div class='{grid_cls}'>")
    for rel in pairs:
        for lbl, store in ((f"round {kept}" if kept else "kept", old_imgs), (f"round {label}", new_imgs)):
            if rel in store:
                parts.append(f"<figure><figcaption>{lbl} · {rel}</figcaption>"
                             f"<img src='{img_src(store[rel])}' alt='{lbl} {rel}'></figure>")
            else:
                parts.append(f"<figure><figcaption>{lbl} · {rel}</figcaption>"
                             f"<div style='padding:40px;text-align:center;color:#8d96a5'>not captured</div></figure>")
        if has_diff:
            if rel in old_imgs and rel in new_imgs:
                diff_out = os.path.join(root, ".diff_cache", label, rel.replace(os.sep, "_"))
                if _make_diff_heatmap(old_imgs[rel], new_imgs[rel], diff_out):
                    parts.append(f"<figure><figcaption>diff heatmap · {rel}</figcaption>"
                                 f"<img src='{img_src(diff_out)}' alt='diff {rel}'></figure>")
                else:
                    parts.append(f"<figure><figcaption>diff heatmap · {rel}</figcaption>"
                                 f"<div style='padding:40px;text-align:center;color:#8d96a5'>diff unavailable</div></figure>")
            else:
                parts.append(f"<figure><figcaption>diff heatmap · {rel}</figcaption>"
                             f"<div style='padding:40px;text-align:center;color:#8d96a5'>no pair</div></figure>")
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
        print("open it in a browser (or re-run with --embed for a single shareable file)")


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
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--themes"); s.set_defaults(fn=cmd_plan)

    s = sub.add_parser("shots"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--themes", help="comma-separated themes: light, dark, or light,dark")
    s.add_argument("--scroll", nargs="?", const=1, default=0, type=int)
    s.add_argument("--resume", action="store_true")
    s.add_argument("--stitch", action="store_true")
    g = s.add_mutually_exclusive_group(); g.add_argument("--both", action="store_true")
    g.add_argument("--emu", action="store_true"); g.add_argument("--device", action="store_true")
    s.set_defaults(fn=cmd_shots)

    s = sub.add_parser("size"); s.add_argument("image"); s.add_argument("max_side", nargs="?", type=int, default=1100)
    s.set_defaults(fn=cmd_size)

    s = sub.add_parser("brief"); s.add_argument("run_dir"); s.add_argument("label")
    s.add_argument("--compare"); s.add_argument("--no-clip", action="store_true")
    s.set_defaults(fn=cmd_brief)

    s = sub.add_parser("save"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--compare"); s.add_argument("--clip", action="store_true")
    s.set_defaults(fn=cmd_save)

    s = sub.add_parser("diff"); s.add_argument("run_dir"); s.add_argument("kept"); s.add_argument("new")
    s.add_argument("--fast", action="store_true")
    s.set_defaults(fn=cmd_diff)

    s = sub.add_parser("start"); s.add_argument("run_dir"); s.add_argument("--screen"); s.add_argument("--criteria")
    s.add_argument("--rounds", type=int, default=4); s.add_argument("--label"); s.add_argument("--themes")
    s.add_argument("--no-compare", action="store_true"); s.add_argument("--golden", action="store_true")
    s.add_argument("--scroll", nargs="?", const=1, default=0, type=int)
    s.add_argument("--resume", action="store_true"); s.add_argument("--stitch", action="store_true")
    s.add_argument("--fast", action="store_true", help="blind A/B compare only (skip scoring pass)")
    s.add_argument("--kept", help="kept round to compare against in --fast mode")
    s.add_argument("--no-clip", action="store_true", help="do not copy prompt to clipboard")
    s.add_argument("--lint-path", help="path the free design lint scans (default: lib)")
    s.add_argument("--strict", action="store_true", help="abort before capture while lint finds a suspect")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"], help="optional automated vision API call")
    s.add_argument("--api-model"); s.add_argument("--api-url")
    g = s.add_mutually_exclusive_group(); g.add_argument("--both", action="store_true")
    g.add_argument("--emu", action="store_true"); g.add_argument("--device", action="store_true")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("finish"); s.add_argument("run_dir"); s.add_argument("label"); s.add_argument("reply", nargs="?")
    s.add_argument("--clip", action="store_true", help="read reviewer reply directly from clipboard")
    s.add_argument("--compare", nargs="?", const="__CLIP__", metavar="REPLY",
                   help="blind-comparison reply file (or omit filename when using --clip)")
    s.add_argument("--skeptic", metavar="REPLY", help="skeptic follow-up reply for a contested round")
    s.add_argument("--kept")
    s.add_argument("--fast", action="store_true", help="decide on blind A/B only (no score check)")
    s.add_argument("--no-clip", action="store_true")
    s.add_argument("--api", choices=["gemini", "openai", "openrouter"])
    s.add_argument("--api-model"); s.add_argument("--api-url")
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("settle"); s.add_argument("run_dir"); s.add_argument("decision", nargs="?")
    s.add_argument("--list", action="store_true"); s.add_argument("--clear", action="store_true")
    s.set_defaults(fn=cmd_settle)

    s = sub.add_parser("preflight"); s.add_argument("target", help="Dart file or directory to inspect")
    s.add_argument("--strict", action="store_true", help="exit 1 if any warning is found")
    s.set_defaults(fn=cmd_preflight)

    s = sub.add_parser("lint"); s.add_argument("run_dir")
    s.add_argument("--path", help="dart file or directory to scan (default: lib)")
    s.add_argument("--strict", action="store_true", help="exit 1 if any suspect is found")
    s.set_defaults(fn=cmd_lint)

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