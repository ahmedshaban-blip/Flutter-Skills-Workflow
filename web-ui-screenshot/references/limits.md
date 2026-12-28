# What this cannot measure, and what to do instead

Every item here is something to say out loud in the report, not something to
paper over with a guess.

| Not measurable | Why | Do instead |
| --- | --- | --- |
| What a `<canvas>` draws | it is one box in the DOM | measure the box; read the picture cropped to that box, and say you did |
| A chart, a map, a 3D scene | usually canvas or WebGL | box from the spec, the rest from the data source or the picture |
| A closed shadow root | `el.shadowRoot` is null by design | measure the host box; the component must be measured from inside, or from its own story |
| An iframe's content | cross-origin isolation | one box; capture the iframe's URL separately |
| `::before` / `::after` | no element, so no rect | read the stylesheet, or note it as unmeasured |
| The result of `transform`, `filter`, `backdrop-filter`, `mix-blend-mode` | the box is measured, the rendered result is not | report the declared value; do not claim the appearance |
| A gradient's stops | computed style gives the string | record the string, and say the interpolation is unverified |
| An image's content | `<img>` reports a box | crop and look, or ask for the asset |
| Font family and weight from a screenshot | a picture has glyphs, not a font name | measure the DOM; from a picture, record the family as unknown |
| Letter spacing and line height from a screenshot | sub-pixel | estimate, mark `inferred`, tolerance 1.5px |
| Text in a virtualised list | only rendered rows exist | scroll to the rows you need, capture as a state |
| Hover-only content | it is not on screen until hovered | drive the hover, then capture as a state |
| What the user sees at 200% zoom | a different layout | capture at that zoom as a state |
| OS-drawn scrollbars | the browser draws them | exclude, or keep the same browser across captures |

## Two traps worth naming

**A 3x screenshot read as 1x.** The most common failure in this workflow. Every
number comes out 3x and the rebuild is nine times the area. `wspec measure`
prints the dpr it used, and `wspec show` prints it again on the first line. If
those disagree with the device you captured from, stop and fix it.

**A wrapper counted twice.** A card with `padding: 16` and an inner div with
`padding: 16` is 32 of inset, and both are real. This is not the Flutter
double-count problem; on the web the padding is reported once per element, and
the collapse keeps the one that paints. If you compute padding by hand from
rects, do not add the wrapper's padding to the child's.

## What to write in the report

For each thing that could not be measured:

- what it is, in the user's terms ("the revenue chart in the summary card"),
- why (one clause: "it is a canvas, so the DOM reports only its box"),
- what you did instead (measured the box, looked at the cropped picture),
- what is therefore unverified.
