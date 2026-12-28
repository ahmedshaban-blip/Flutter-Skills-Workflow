#!/usr/bin/env python3
"""wspec - measure a web screen, freeze the measurement, check the build.

  wspec detect --in <file|dir>                 which framework produced this reference
  wspec measure --in dom.json --from dom       measure a live page dump from scripts/dom.js
  wspec measure --in shot.png --dpr 3          measure a screenshot
  wspec show <spec.json> [--md|--json]         the compact table, with its token cost
  wspec approve <spec.json>                    freeze it as the spec the build is checked against
  wspec check <candidate.json>                 diff against the approved spec; exit 1 on a hard finding
  wspec diff <a.json> <b.json> [--strict]      diff any two specs
  wspec cache list|clear                       the per-screen cache
  wspec cost --in shot.png                     what reading the image costs vs its spec
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import spec_cache
import spec_diff
import spec_dom
import spec_image
import spec_model
import spec_render


def _load(path):
    spec = spec_model.load(path)
    problems = spec_model.validate(spec)
    if problems:
        for problem in problems:
            print("spec: " + problem, file=sys.stderr)
        raise SystemExit(2)
    return spec


def cmd_detect(args):
    report = detect(args.input)
    print(json.dumps(report, indent=1))
    return 0


def detect(path):
    """Which framework produced the reference. Wrong framework = wrong skill."""
    hints = []
    if os.path.isdir(path):
        names = set(os.listdir(path))
        if "pubspec.yaml" in names:
            hints.append(("flutter", 0.9))
        if "package.json" in names:
            manifest = os.path.join(path, "package.json")
            try:
                with open(manifest, encoding="utf-8") as handle:
                    deps = json.load(handle).get("dependencies", {})
                if "next" in deps:
                    hints.append(("next", 0.9))
                elif "react" in deps:
                    hints.append(("react", 0.9))
                else:
                    hints.append(("web", 0.5))
            except (OSError, ValueError):
                hints.append(("web", 0.4))
        if "index.html" in names and not hints:
            hints.append(("html", 0.7))
        if "*.fig" in names or "figma" in " ".join(names).lower():
            hints.append(("figma", 0.8))
    elif path.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        hints.append(("image", 0.5))
    elif path.lower().endswith(".json"):
        hints.append(("spec-or-tree", 0.6))
    best = max(hints, key=lambda item: item[1]) if hints else ("unknown", 0.0)
    return {"input": path, "framework": best[0], "confidence": best[1],
            "hints": [{"framework": name, "confidence": score} for name, score in hints],
            "skill": {"flutter": "not a web reference - this skill does not build Flutter",
                      "next": "web-ui-screenshot", "react": "web-ui-screenshot",
                      "html": "web-ui-screenshot", "web": "web-ui-screenshot",
                      "figma": "web-ui-screenshot",
                      "image": "ambiguous - ask", "unknown": "ambiguous - ask",
                      "spec-or-tree": "read the file"}.get(best[0], "ambiguous - ask")}


def cmd_measure(args):
    if args.source == "dom":
        with open(args.input, encoding="utf-8") as handle:
            raw = json.load(handle)
        spec = spec_dom.from_raw(raw, screen=args.screen, source="dom")
    else:
        crop = [int(v) for v in args.crop.split(",")] if args.crop else None
        spec = spec_image.measure(args.input, dpr=args.dpr, crop=crop,
                                  screen=args.screen, source="pixels",
                                  meta={"loc": args.locale, "dir": args.dir,
                                        "theme": args.theme, "state": args.state})
    spec = spec_model.normalise(spec)
    spec_model.dump(spec, args.out, indent=1 if args.pretty else None)
    key = spec_cache.put(spec, source_path=args.input if args.source != "dom" else None,
                         variant=args.state)
    print(spec_render.table(spec))
    cost = spec_render.cost(spec)
    print("\n%d nodes, %d chars, about %d tokens (chars/4). cached as %s" % (
        cost["nodes"], cost["chars"], cost["tokens"], key))
    return 0


def cmd_show(args):
    spec = _load(args.spec)
    if args.json:
        print(spec_model.dumps(spec))
        return 0
    print(spec_render.md(spec) if args.md else spec_render.table(spec))
    cost = spec_render.cost(spec)
    print("\n%d nodes, %d chars, about %d tokens (chars/4)" % (
        cost["nodes"], cost["chars"], cost["tokens"]))
    return 0


def cmd_diff(args):
    reference = _load(args.reference)
    candidate = _load(args.candidate)
    tolerances = {}
    if args.tolerance:
        tolerances[args.prop] = float(args.tolerance)
    findings, stats = spec_diff.diff(reference, candidate, tolerances, strict=args.strict)
    print(spec_render.findings(findings))
    print("\n%s" % json.dumps(stats))
    return 1 if stats["hard"] else 0


def cmd_approve(args):
    spec = _load(args.spec)
    entry = spec_cache.approve(spec, variant=args.variant, approver=args.by)
    print("approved %s.%s -> %s (%d nodes, %s)" % (
        entry["screen"], entry["variant"], entry["file"], entry["nodes"], entry["digest"]))
    return 0


def cmd_check(args):
    candidate = _load(args.candidate)
    screen = args.screen or candidate.get("screen")
    reference = spec_cache.approved(screen, args.variant)
    if reference is None:
        print("no approved spec for %s.%s - run fspec approve first" % (screen, args.variant),
              file=sys.stderr)
        return 2
    findings, stats = spec_diff.diff(reference, candidate, strict=args.strict)
    print(spec_render.findings(findings))
    print("\n%s" % json.dumps(stats))
    return 1 if stats["hard"] else 0


def cmd_cache(args):
    if args.action == "clear":
        spec_cache.clear()
        print("cache cleared")
        return 0
    rows = spec_cache.listing()
    for row in rows:
        print("%-28s %-10s %-12s %3s nodes  %s" % (
            row["key"], row.get("screen"), row.get("variant"), row.get("nodes"),
            row.get("stored")))
    print("%d cached specs" % len(rows))
    return 0


def cmd_cost(args):
    spec = spec_image.measure(args.input, dpr=args.dpr, screen=args.screen)
    cost = spec_render.cost(spec)
    with open(args.input, "rb") as handle:
        from PIL import Image
        width, height = Image.open(handle).size
    image = spec_render.image_cost(width, height)
    print(json.dumps({"image": {"px": [width, height], "tokens_est": image["tokens"]},
                      "spec": cost,
                      "saving": round(image["tokens"] / max(1, cost["tokens"]), 1)}, indent=1))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wspec", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("detect"); p.add_argument("--in", dest="input", required=True)
    p.set_defaults(func=cmd_detect)

    p = sub.add_parser("measure")
    p.add_argument("--in", dest="input", required=True)
    p.add_argument("--from", dest="source", default="image", choices=("image", "dom"))
    p.add_argument("--out", default=".uispec/spec.json")
    p.add_argument("--screen"); p.add_argument("--dpr", type=float, default=1.0)
    p.add_argument("--crop"); p.add_argument("--state", default="default")
    p.add_argument("--theme", default=None); p.add_argument("--dir", default=None)
    p.add_argument("--locale", default=None); p.add_argument("--pretty", action="store_true")
    p.set_defaults(func=cmd_measure)

    p = sub.add_parser("show"); p.add_argument("spec")
    p.add_argument("--md", action="store_true"); p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("diff"); p.add_argument("reference"); p.add_argument("candidate")
    p.add_argument("--strict", action="store_true"); p.add_argument("--prop", default="x")
    p.add_argument("--tolerance", default=None)
    p.set_defaults(func=cmd_diff)

    p = sub.add_parser("approve"); p.add_argument("spec")
    p.add_argument("--variant", default="default"); p.add_argument("--by", default=None)
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("check"); p.add_argument("candidate")
    p.add_argument("--screen"); p.add_argument("--variant", default="default")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("cache"); p.add_argument("action", choices=("list", "clear"))
    p.set_defaults(func=cmd_cache)

    p = sub.add_parser("cost"); p.add_argument("--in", dest="input", required=True)
    p.add_argument("--dpr", type=float, default=1.0); p.add_argument("--screen")
    p.set_defaults(func=cmd_cost)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
