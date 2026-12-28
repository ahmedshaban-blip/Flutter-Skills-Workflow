---
name: web-ui-screenshot
description: Rebuild a web screen in React, Next.js or plain HTML/CSS/JS from a reference screenshot or a live page, by measuring it into a layout spec and checking the build against that spec. Use when a page or component must match a reference exactly, or when an existing page must be corrected against one.
version: 1.0.0
author: Ahmed Shaban
license: MIT
platforms: [linux, macos, windows]
metadata:
  tags: [web, react, nextjs, html, screenshot, layout-spec, playwright, rtl]
---

# Web UI from a measured spec

A screenshot is evidence, not a specification. This skill turns a page into
numbers first - x, y, width, height, padding, gaps, radius, font family, size,
weight, letter spacing, line height, colours, text - then builds against those
numbers and checks the build against them. You never judge a rebuild by looking
at two pictures side by side.

It works for React, Next.js and plain HTML/CSS/JS. The numbers come from the
browser's own layout engine, so what you measure is what the browser does, not
what the CSS says it should do.

## What you do, in order

1. **Detect.** `wspec detect --in <path>`. A Flutter app is not a web
   reference; if the answer is Flutter, stop and say so.
2. **Measure the reference.** Two sources, best first:
   - the page itself, if it runs: `scripts/dom.js` reads
     `getBoundingClientRect` and `getComputedStyle` over the live DOM.
   - a screenshot, when the page is not available: `wspec measure --in shot.png
     --dpr 3`. Geometry and colour come out exact; font family, weight and
     z-order cannot, and the spec says so in `inferred`.
3. **Read the table.** `wspec show <spec.json>` prints one line per node and
   its cost. That table is what you reason over - not the image.
4. **Get it approved.** `wspec approve <spec.json>` freezes the spec. Show the
   user the table and the assumptions before writing a component. This is the
   artefact they approve; the code is not the contract, the spec is.
5. **Build** the smallest faithful component tree, reusing the project's design
   tokens, components and i18n.
6. **Measure the build** the same way, at the same viewport, dpr, colour scheme
   and direction.
7. **Check.** `wspec check <built.json>`. You get named findings, not a
   percentage of differing pixels:
   `card / span "Total"   padding-left 12, expected 16 (-4)`.
   Fix the largest cause first, re-measure, repeat.
8. **Cover the states.** Not one frame: `references/states-and-rtl.md` lists
   the matrix - breakpoints, scroll, hover and focus, empty, loading, error,
   long text, dark, RTL.
9. **Report** what matched, what is inside tolerance, and what is not
   measurable. Never claim a match you did not measure.

## Commands

```sh
# measure a live page (needs playwright or puppeteer-core in the project)
node scripts/dom.js --url http://localhost:3000 --viewport 390x844 --dpr 3 \
  --screen home --out uispec-out/home.default.json --shot uispec-out/home.default.png

wspec detect --in .                        # which framework is this?
wspec measure --in uispec-out/home.default.json --from dom --screen home
wspec measure --in shot.png --dpr 3 --screen home --state default
wspec show .uispec/approved/home.default.json
wspec approve .uispec/spec.json --variant default
wspec check uispec-out/home.default.json
wspec diff reference.json built.json --strict
wspec cache list | clear
wspec cost --in shot.png --dpr 3           # what reading the image costs
```

Exit codes: `0` clean, `1` a hard finding beyond tolerance, `2` a broken or
missing spec. Use them in CI; do not eyeball the output instead.

## Measure the page, not the picture

`scripts/dom.js` walks the DOM once and reports what the browser laid out. It
drops a div that paints nothing and holds one child, so a component that is six
nested wrappers costs one node, not six.

```sh
npm i -D playwright            # or puppeteer-core with CHROME_PATH set
node scripts/dom.js --url http://localhost:3000 --viewport 390x844 --dpr 3 \
  --screen home --out uispec-out/home.default.json
```

Details, including dark mode, RTL, breakpoints and full-page capture, in
`references/measure.md`.

## Budget

Measured on a known page, characters counted and divided by 4:

| Read | Cost |
| --- | --- |
| A 1170x2532 screenshot as an image | ~3950 tokens |
| The same screen as a table, 7 nodes | ~165 tokens |
| A list screen as a table, 27 nodes | ~560 tokens |
| A 40-node screen, at that rate | ~830 tokens |
| This file | ~1.3k tokens |
| `references/` on demand | 0 until read |

Rules that keep it there: read the table, not the image; never send the raw DOM
dump to the model, collapse it first; cache a measured page (`wspec measure`
caches by content hash) and never measure it twice; on a re-measure use
`wspec diff` against the previous spec instead of re-reading everything.

## What this cannot measure

Say this out loud rather than guessing:

- Anything drawn into a `<canvas>`, a WebGL scene or an SVG that is really a
  painting: a chart, a map, a 3D view. The spec gives you the box.
- A closed shadow root. An open one is measured; a closed one is a box.
- The inside of an iframe. Cross-origin, by design.
- What a pseudo-element (`::before`, `::after`) draws: its box is not an
  element, so only the parent is measured.
- The result of a `transform`, a `filter`, a `backdrop-filter` or a blend mode:
  the box and the declared values are reported, the rendered result is not.
- Font family and weight from a screenshot. Only from the DOM.
- What is below the fold, or behind a hover, until you capture that state.

`references/limits.md` has the full list and what to do instead for each.

## References

- `references/capture.md` - viewports, dpr, breakpoints, dark mode, full page.
- `references/measure.md` - the DOM script and every flag it takes.
- `references/spec-format.md` - every field, and the raw dump it comes from.
- `references/compare.md` - tolerances, findings, approve-then-check.
- `references/states-and-rtl.md` - the state matrix, Arabic and RTL as numbers.
- `references/limits.md` - what is not measurable, and why.

## Rules that keep a rebuild honest

- No invented design: no logo, copy, colour, breakpoint or asset that the
  reference or the project does not already have.
- Reuse the project's tokens and components. A local component only when the
  reference really is local.
- One viewport is not a layout. Grid, flex and container queries first; a
  coordinate only when the reference pins it.
- Keep the framework, styling system and state management the project already
  uses. Do not migrate a project to make measuring easier.
- Work locally: no push, publish or deploy as part of this skill.
