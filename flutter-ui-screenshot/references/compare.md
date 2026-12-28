# Checking the build against the approved spec

`fspec check` compares the spec you approved with the spec measured from the
build and reports named differences. It never reports a percentage of
differing pixels: a percentage tells you something moved, not what to change.

## The loop

```sh
fspec approve uispec-out/checkout.default.json      # before writing widgets
# ... build ...
fspec check uispec-out/checkout.default.json        # after
```

```
hard  size    col / row / text "Total"              size 18, expected 16 (+2, tol 0.5)
hard  pad     col / card                            pad-left 12, expected 16 (-4)
soft  text    col / text "EGB 240"                  text "EGB 240", expected "EGP 240"
soft  extra   col / row / icon                      node icon not in the reference

{"reference_nodes": 41, "candidate_nodes": 42, "matched": 40, "hard": 2, "soft": 2}
```

Fix the hard findings from the largest cause down - environment, then bounds,
then type, then spacing, then colour, then the sub-pixel. Re-measure after each
change; do not batch five edits and guess which one worked.

## Tolerances

Default, and why:

| Property | Tolerance | Reason |
| --- | --- | --- |
| `x`, `y`, `w`, `h` | 1.0 px | layout rounding, sub-pixel text metrics |
| `s` font size | 0.5 px | text scaling rounds differently per platform |
| `lh` line height | 0.5 px | |
| `ls` letter spacing | 0.15 px | |
| `rad` radius | 0.5 px | |
| `sw` stroke | 0.25 px | |
| `gap`, `pad` | 1.0 px | |
| colour | 2 per channel | 8-bit rounding, JPEG noise |

Override one at a time when the platform justifies it:
`fspec diff a.json b.json --prop s --tolerance 1`. Do not raise a tolerance to
make a finding disappear; if the difference is real, it is a fix or a decision
the user makes.

## Severity

`hard` fails the check and the exit code: geometry, size, line height, colour,
radius, padding. `soft` is reported and does not fail: text content, kind, an
extra or missing node. `--strict` promotes everything, for a final pass.

## How to state accuracy

Report three numbers, not an adjective:

- nodes matched out of the reference's total,
- hard findings remaining, and the largest one in pixels,
- what was not measurable, named.

"38 of 41 nodes match within tolerance, 3 hard findings, largest 2px on a
card's radius; the chart inside the card is a CustomPainter and was not
measured" is a claim someone can check. "Pixel perfect" is not.

## When the reference is a screenshot

The pixel measurer cannot see font family, weight or z-order, so a check
against it can only be as strict as those numbers allow. Two rules:

- Approve a spec from the tree whenever the app can be run. A screenshot
  reference is the fallback, not the default.
- When the reference is a screenshot, run the first check with
  `--prop s --tolerance 1.5` for the type pass, and treat colour and geometry
  as hard. Say in your report which numbers came from a picture.
