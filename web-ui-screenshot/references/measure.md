# Measuring a live page

`scripts/dom.js` opens the page in a real browser, walks the DOM once, and
writes one JSON dump. Every number is the browser's own: position and size from
`getBoundingClientRect`, everything else from `getComputedStyle`.

## Install

```sh
npm i -D playwright          # bundles the browsers
# or, with a Chrome already on the machine:
npm i -D puppeteer-core
export CHROME_PATH=/usr/bin/google-chrome
```

The script tries `playwright` first, then `puppeteer-core`, and prints which
one it used. Nothing else is needed.

## Flags

| Flag | Meaning |
| --- | --- |
| `--url` | page to measure, required |
| `--viewport WxH` | CSS pixels, default 390x844 |
| `--dpr N` | device pixel ratio for the screenshot, default 1 |
| `--out` | where the dump goes, default `uispec-out/<screen>.<state>.json` |
| `--screen` `--state` | names used in the file name and the spec |
| `--select` | measure one subtree, by CSS selector |
| `--dark` | set `prefers-color-scheme: dark` before load |
| `--rtl` `--lang` | set `dir` and `lang` on the document |
| `--shot` | also write a PNG |
| `--full-page` | screenshot the whole document, not the viewport |
| `--max-nodes` | stop after N elements, default 4000 |

## What it drops, and why

- `script`, `style`, `noscript`, `template`, `meta`, `link`: no layout.
- Anything with zero size, `display: none`, `visibility: hidden` or
  `opacity: 0`.
- A div that paints nothing (no background, no border, no shadow, no padding)
  and holds exactly one child: it is how the component was built, not what the
  page shows. Its child is measured in its place.
- Its own text is only what sits directly in the element, not what its children
  say, so a `div` wrapping a `span` is not credited with the span's words.

Then `scripts/spec_dom.py` collapses again on what is left, and derives the gap
between siblings from the measured rects.

## What it cannot reach

- A **closed** shadow root: `el.shadowRoot` is `null`, so the host element is
  measured as a box and nothing inside it. An open root is walked.
- An **iframe**: reported as one box with `unmeasured: "iframe content"`.
  Cross-origin is unmeasurable by design; a same-origin one needs its own
  capture with `--url` pointed at it.
- **Pseudo-elements**: `::before` and `::after` have no element, so only the
  parent is measured. If the reference shows a decorative rule or icon that
  comes from a pseudo-element, read it from the stylesheet or say it is
  unmeasured.
- A **canvas**: one box. What is painted inside is not DOM.
- Text in a **virtualised list**: only the rendered rows exist. Scroll to the
  rows you need and capture them as a state.

## The dump shape

```json
{"viewport":{"w":390,"h":844,"dpr":3},"loc":"en","dir":"ltr","theme":"light",
 "elements":[{"id":0,"parent":null,"type":"body","kind":"screen",
  "rect":{"x":0,"y":0,"w":390,"h":844},"fill":"rgb(14,15,18)",
  "padding":[16,16,16,16],"children":4,"style":null,"visible":true}]}
```

`wspec measure --from dom` normalises it: `rgb()` becomes `#RRGGBB`, kinds are
mapped to the closed set, the root becomes `screen`, and the nodes are
renumbered. The dump stays lossless so a change in the collapse can be tested
against the same dump.
