---
name: flutter-ui-screenshot
description: Rebuild a screen in Flutter - mobile, Flutter web, or desktop on Windows, macOS and Linux - from a reference screenshot or an existing screen, by measuring it into a layout spec and checking the build against that spec. Use when a Flutter screen must match a reference exactly, or when an existing screen must be corrected against one.
version: 1.0.0
author: Ahmed Shaban
license: MIT
platforms: [linux, macos, windows]
metadata:
  tags: [flutter, ui, screenshot, layout-spec, golden-tests, rtl]
---

# Flutter UI from a measured spec

A screenshot is evidence, not a specification. This skill turns a screen into
numbers first - x, y, width, height, padding, gaps, radii, font size, weight,
letter spacing, line height, colours, text - then builds against those numbers
and checks the build against them. You never judge a rebuild by looking at two
pictures side by side.

It works for a Flutter app on a phone, in a browser, or as a desktop window.
The same numbers describe all three, because the spec is in logical pixels.

## What you do, in order

1. **Detect.** `fspec detect --in <path>`. A React app or a Figma export is not
   a Flutter reference; if the answer is not Flutter, stop and say so.
2. **Measure the reference.** Two sources, best first:
   - the app itself, if you can run it: `probe/` walks the element tree and
     writes the truth (font family, weight, padding, z-order, text).
   - a screenshot, when the app is not available: `fspec measure --in shot.png
     --dpr 3`. Geometry and colour come out exact; font family, weight and
     z-order cannot, and the spec says so in `inferred`.
3. **Read the table.** `fspec show <spec.json>` prints one line per node and
   its cost. That table is what you reason over - not the image.
4. **Get it approved.** `fspec approve <spec.json>` freezes the spec. Show the
   user the table and the assumptions before writing a widget. This is the
   artefact they approve; the code is not the contract, the spec is.
5. **Build** the smallest faithful widget tree, reusing the project's theme,
   tokens, components and localisation.
6. **Measure the build** the same way: the probe, at the same viewport, dpr,
   text scale, locale and direction.
7. **Check.** `fspec check <built.json>`. You get named findings, not a
   percentage of differing pixels:
   `col / row / text Total   size 18, expected 16 (+2, tol 0.5)`.
   Fix the largest cause first, re-measure, repeat.
8. **Cover the states.** Not one frame: `references/states-and-rtl.md` lists
   the matrix - scroll, empty, loading, error, long text, dark, RTL.
9. **Report** what matched, what is inside tolerance, and what is not
   measurable. Never claim a match you did not measure.

## Commands

```sh
fspec detect --in lib/                    # which framework is this?
fspec measure --in shot.png --dpr 3 --screen checkout --state default
fspec measure --in uispec-out/checkout.default.json --from tree
fspec show .uispec/approved/checkout.default.json
fspec approve .uispec/spec.json --variant default
fspec check uispec-out/checkout.default.json
fspec diff reference.json built.json --strict
fspec cache list | clear
fspec cost --in shot.png --dpr 3           # what reading the image costs
```

Exit codes: `0` clean, `1` a hard finding beyond tolerance, `2` a broken or
missing spec. Use them in CI; do not eyeball the output instead.

## Measure the app, not the screenshot

`probe/` is a small Dart library that walks the element tree and reports what
is really there. It is part of this skill; nothing else has to be installed.

```sh
# one-off: copy the probe next to your widget tests
mkdir -p test/uispec && cp probe/*.dart test/uispec/
cp probe/spec_harness.dart test/uispec/
# then write a test that pumps your screen and calls captureSpec()
flutter test test/uispec/spec_test.dart
```

Details, including the live-app service extension for a running device, in
`references/measure.md`. The dump is deliberately lossless; the wrapper
collapsing that makes it cheap happens in `scripts/spec_elements.py`.

## Budget

Measured on a known screen, characters counted and divided by 4:

| Read | Cost |
| --- | --- |
| A 1170x2532 screenshot as an image | ~3950 tokens |
| The same screen as a table, 7 nodes | ~165 tokens |
| A list screen as a table, 27 nodes | ~560 tokens |
| A 40-node screen, at that rate | ~830 tokens |
| This file | ~1.3k tokens |
| `references/` on demand | 0 until read |

Rules that keep it there: read the table, not the image; never send the whole
element dump to the model, collapse it first; cache a measured screen
(`fspec measure` caches by content hash) and never measure it twice; on a
re-measure use `fspec diff` against the previous spec instead of re-reading
everything.

## What this cannot measure

Say this out loud rather than guessing:

- Anything painted by a `CustomPainter`, a `Canvas`, a shader or a platform
  view: a chart, a map, a video, a signature pad. The spec gives you its box
  and nothing inside it.
- Font family and weight from a screenshot. Only from the tree.
- A blur, a gradient's stops, an image's content.
- What is below the fold, or behind an animation, until you capture that state.
- Anything the OS draws: status bar, gesture bar, notch. Capture those
  consistently or exclude them with `--crop`.

`references/limits.md` has the full list and what to do instead for each.

## References

- `references/capture.md` - per-platform capture: mobile, Flutter web, desktop.
- `references/measure.md` - the probe, the harness, the live extension.
- `references/spec-format.md` - every field, and the raw dump it comes from.
- `references/compare.md` - tolerances, findings, approve-then-check.
- `references/states-and-rtl.md` - the state matrix, Arabic and RTL as numbers.
- `references/limits.md` - what is not measurable, and why.

## Rules that keep a rebuild honest

- No invented design: no logo, copy, colour, breakpoint or asset that the
  reference or the project does not already have.
- Reuse the project's tokens and components. A local widget only when the
  reference really is local.
- One viewport is not a layout. Constraints and flex first; a coordinate only
  when the reference pins it.
- Keep the theme, architecture and state management the project already uses.
- Do not add packages to make measurement easier. The probe needs none.
- Work locally: no push, publish or deploy as part of this skill.
