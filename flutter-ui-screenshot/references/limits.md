# What this cannot measure, and what to do instead

Every item here is something to say out loud in the report, not something to
paper over with a guess.

| Not measurable | Why | Do instead |
| --- | --- | --- |
| What a `CustomPainter`, `Canvas`, shader or platform view draws | it is pixels inside one box; the tree stops at the box | measure the box; read the picture for the inside, cropped to that box, and say you did |
| A chart's series, axes and labels | same | box from the spec, the rest from the picture or the data source |
| An image's content | `Image` reports its box, not its pixels | crop and look, or ask for the asset |
| Font family and weight from a screenshot | a picture has glyphs, not a font name | measure the tree; from a picture, record the family as unknown |
| Letter spacing and line height from a screenshot | sub-pixel, indistinguishable from glyph shape | estimate, mark `inferred`, tolerance 1.5 px, and confirm from the tree when the app can run |
| Gradients' stops and angles | a flat colour sample per node | record the two end colours by sampling, and say the interpolation is unknown |
| Blur, backdrop filter, glass | the tree reports the blur radius, not the result | report the radius and the layer; do not claim the appearance |
| Shadows that spread past their box | only the box is measured | report the shadow parameters from the decoration |
| Below the fold, behind an animation, another tab | not built, not on screen | capture that state, or list it as uncovered |
| Anything the OS draws | status bar, gesture bar, notch, window frame | exclude with `--crop`, or keep identical across captures |
| Focus rings, hover, pressed states | transient, platform-dependent | capture them as states if the user cares |
| Exact pixel colour under a JPEG | compression noise | the measurer takes a median over a flat run; still state the tolerance |
| Text rendered by a third-party engine (web views, embedded HTML) | outside the Flutter tree | box only; the content needs its own capture |

## Two traps worth naming

**A 3x image read as 1x.** The most common failure in this whole workflow.
Every number comes out 3x and the rebuild is nine times the area. Always pass
`--dpr`; `fspec measure` prints the dpr it used, and `fspec show` prints it
again on the first line. If those two disagree with the device you captured
from, stop and fix it.

**A wrapper counted twice.** A `Container` with `padding: 16` builds a
`Padding` with `padding: 16`. Summing both gives 32 and a card that is 32px
too wide inside. The spec derives padding from measured rects precisely so
this cannot happen; if you compute padding by hand, do not add the two.

## What to write in the report

For each thing that could not be measured:

- what it is, in the user's terms ("the revenue chart inside the card"),
- why (one clause: "it is painted by a CustomPainter, so the tree reports only
  its box"),
- what you did instead (measured the box, looked at the cropped picture),
- what is therefore unverified.
