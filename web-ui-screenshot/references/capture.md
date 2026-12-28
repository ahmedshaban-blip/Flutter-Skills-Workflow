# Capturing a web screen

Two things are being captured: the numbers, and optionally a picture. The
numbers always come first.

| Situation | Source | Command |
| --- | --- | --- |
| The page runs locally or on a URL | DOM | `node scripts/dom.js --url ...` |
| Only a picture exists | pixels | `wspec measure --in shot.png --dpr N` |
| A Figma or design file exists | neither | ask for a URL, a build, or a screenshot |

Record these with every capture or the numbers mean nothing: viewport width
and height, device pixel ratio, colour scheme, direction, locale, and the state
on screen.

## Resolution and dpr

- A 1170x2532 screenshot is a 390x844 viewport at dpr 3. Pass `--dpr 3`;
  without it every number is three times too big.
- A browser screenshot is in **device** pixels: `width * dpr`. `dom.js` reports
  the CSS pixels the browser laid out, so the spec is already in logical pixels
  - the same units a stylesheet uses.
- Pick one dpr per comparison and keep it. Mixing 1 and 2 makes two identical
  pages compare as different.

## Viewports that matter

Capture the widths the project actually supports, and name them by width:

```sh
node scripts/dom.js --url http://localhost:3000 --viewport 390x844  --dpr 3 --screen home --state narrow --out uispec-out/home.narrow.json
node scripts/dom.js --url http://localhost:3000 --viewport 768x1024 --dpr 2 --screen home --state tablet --out uispec-out/home.tablet.json
node scripts/dom.js --url http://localhost:3000 --viewport 1280x800 --dpr 1 --screen home --state wide   --out uispec-out/home.wide.json
```

A layout that only holds at 1280 is not a layout. If the reference is a single
phone screenshot, the narrow case is the reference and the wide case is
`soft` territory: report what you inferred rather than presenting it as
measured.

## Dark mode

```sh
node scripts/dom.js --url http://localhost:3000 --dark --screen home --state dark --out uispec-out/home.dark.json
```

`dom.js` sets `prefers-color-scheme` before the page loads, so a
`next-themes` or `@media (prefers-color-scheme)` site renders in dark. A site
that keeps the theme in a cookie or `localStorage` needs the theme switched in
the page instead: add `--select` on the themed root, or set the cookie first.

## Right to left and Arabic

```sh
node scripts/dom.js --url http://localhost:3000 --rtl --lang ar --screen home --state rtl --out uispec-out/home.rtl.json
```

This sets `document.documentElement.dir = 'rtl'` and `lang="ar"` before
measuring. For a Next.js app with locale routing, use the real `/ar` route
instead - it exercises the actual translations, which a direction flip does
not.

## Full page and scroll

`--full-page` on the screenshot captures beyond the fold. The DOM dump always
measures the whole document, using document coordinates, so a node below the
fold has a `y` larger than the viewport height. To measure a scrolled state,
scroll the page before capturing and record the scroll position in the state
name.

## What a page capture includes that a screenshot does not

`dom.js` records things no picture can show: `z-index`, `overflow`, the
declared font stack, `aria-label`, whether an element is interactive, and the
box of every element including the empty ones that hold layout together. That
is why the table is cheaper *and* more accurate than the image.
