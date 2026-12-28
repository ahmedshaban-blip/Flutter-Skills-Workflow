# States, breakpoints, and Arabic/RTL as measurement

One frame is not a screen. A screen is the set of states it can be in, and
each one is measured the same way.

## The matrix

| Dimension | What to cover | How |
| --- | --- | --- |
| Reference | the state the reference shows | `--state default` |
| Breakpoints | narrowest, reference, widest the project supports | `--viewport` per width |
| Scroll | top, middle, bottom | scroll, then capture as a state |
| Hover, focus, active | the ones the design shows | drive the page, then capture |
| Empty | no data | point it at an empty fixture |
| Loading | skeletons and spinners | throttle the network, capture before data |
| Error | a failed request | block the endpoint, capture |
| Long text | the longest real label | a fixture with 3x the text |
| Dark | reference scheme, plus the other | `--dark` |
| Direction | LTR and RTL | `--rtl --lang ar`, or the real `/ar` route |
| Motion | reduced motion | `prefers-reduced-motion: reduce` |
| Zoom | 200% text zoom | browser zoom, or a root font-size of 32px |

Name files `<screen>.<state>.json`. `wspec cache list` shows which rows exist,
so a missing state is visible rather than forgotten.

## Arabic and RTL

RTL is not a checklist, it is the same measurement with the origin flipped.

- **Use the real locale route when there is one.** `--rtl` flips direction but
  leaves the copy in English; a Next.js `/ar` route exercises the real strings,
  the real font and the real line breaks.
- **Geometry mirrors, numbers do not.** In RTL a node's `x` is measured from
  the left edge of the document by `getBoundingClientRect`, so a start-aligned
  element sits at a high `x`. Compare the RTL spec against the RTL reference;
  a mirrored rect is a correct difference, not a finding.
- **Logical properties or a finding.** If the RTL build puts a row's first item
  on the left, the CSS is using `margin-left` where it needed
  `margin-inline-start`. That is a real finding and it names the node.
- **`direction` inherits, `text-align` does not.** A `text-align: left` inside
  an RTL page is the most common RTL bug in a web codebase. The measured `al`
  shows it.
- **Arabic needs its own line height.** The same 16px that reads well in Latin
  usually needs `line-height: 1.6-1.75` in Arabic. Measure the Arabic line;
  do not reuse the Latin number.
- **Numbers and Latin inside Arabic** stay left-to-right inside a right-to-left
  line. Check the measured `x` of a price against the reading order.
- **A font that has no Arabic** falls back per glyph, and the fallback has
  different metrics. If `f` in the spec is a Latin-only family and the page is
  Arabic, the build is measuring the fallback, not the design.

## What a state matrix costs

Each state is one table, so the budget multiplies by the number of states you
capture. Measure the states the user cares about, and re-read only the states
that changed since the last check: `wspec diff` against the previous spec of
the same state tells you whether it moved at all.
