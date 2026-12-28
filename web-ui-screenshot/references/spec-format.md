# The layout spec

One JSON object per screen variant. Flat list of nodes in paint order, geometry
in logical pixels. Short keys, because every character here is paid for.

```json
{
  "v": 1, "screen": "checkout", "src": "tree",
  "vp": {"w": 390, "h": 844, "dpr": 3},
  "loc": "ar", "dir": "rtl", "theme": "dark", "state": "default", "scroll": 0,
  "n": [
    {"i": 0, "p": null, "k": "screen", "r": [0, 0, 390, 844], "fill": "#0E0F12"},
    {"i": 1, "p": 0, "k": "col", "r": [16, 16, 358, 200], "gap": 16},
    {"i": 2, "p": 1, "k": "text", "r": [16, 16, 358, 24], "t": "المجموع",
     "f": "Cairo", "s": 16, "w": 600, "lh": 24, "c": "#EDEDED"}
  ]
}
```

## Node fields

| Key | Meaning | Unit |
| --- | --- | --- |
| `i` | node id, unique, referenced by children | int |
| `p` | parent id, `null` on the single root | int / null |
| `k` | kind, one of the closed set below | string |
| `r` | `[x, y, width, height]`, top-left origin | logical px |
| `t` | text content, exactly as rendered | string |
| `f` `s` `w` | font family, size, weight (100-900) | string, px, int |
| `lh` `ls` | line height, letter spacing | px |
| `c` | text colour | `#RRGGBB` or `#RRGGBBAA` |
| `fill` `st` `sw` | background, stroke colour, stroke width | colour, px |
| `rad` | corner radius, one value | px |
| `sh` | shadow `{colour, blur, spread, dx, dy}` | object |
| `op` | opacity 0-1, omitted when 1 | float |
| `z` | paint order inside the parent, 0 is first | int |
| `pad` | `[left, top, right, bottom]`, from measured rects | px |
| `gap` | the gap between siblings along the layout axis | px |
| `al` | text alignment: `start`, `center`, `end` | string |
| `fl` | flags: `offscreen`, `clipped`, `scrollable`, `interactive` | list |
| `conf` | confidence 0-1, set by the pixel measurer | float |
| `m` | measured by: `tree`, `dom`, `pixels` | string |

Kinds: `screen`, `box`, `text`, `image`, `icon`, `input`, `button`, `divider`,
`scroll`, `row`, `col`, `stack`, `spacer`, `chart`, `canvas`, `unknown`.

Top-level keys: `v` format version, `screen`, `src`, `vp` viewport, `loc`,
`dir`, `theme`, `state`, `scroll`, `fonts` (families seen), `inferred` (what
was estimated rather than measured).

## Where the numbers come from

From the element tree, all of it is measured: `r` from the render box's global
offset and size, `s`/`w`/`lh`/`ls` from the resolved `TextStyle`, `fill`/`rad`/
`st` from the `BoxDecoration`, `pad` and `gap` from the distance between
measured rects (so a `Container` that reports padding and the `Padding` it
builds cannot double it).

From a screenshot, geometry and colour are measured and the rest is not:
`f`, `w`, `ls` are absent, `s` is a band-height estimate at about +/-20%, and
every node carries a low `conf`. `inferred` lists exactly what was estimated.
Never present those as measured.

## The raw dump the tree produces

The probe writes a different, lossless shape; `fspec measure --from tree`
converts it. One entry per element that owns a render box:

```json
{"id":7,"parent":5,"type":"Container","kind":"box",
 "rect":{"x":16,"y":400,"w":358,"h":96},"z":0,"children":1,
 "text":null,"style":{"family":"Cairo","size":16,"weight":600,
 "lineHeight":24,"letterSpacing":0,"colour":"#EDEDED"},
 "fill":"#1E2026","radius":12,"padding":[16,16,16,16],
 "visible":true,"interactive":false,"scrollable":false}
```

`spec_elements.py` collapses it: an element that paints nothing, holds one
child, and is not interactive or a layout container is dropped, and its
children re-parent onto the nearest kept ancestor. A `Padding` around one
`Text` therefore costs zero nodes, not one.

## Budget

The table `fspec show` prints is what you read. It is about 60-90 characters
per node, so roughly 15-22 tokens per node:

| Nodes | Table | Tokens (chars/4) |
| --- | --- | --- |
| 20 | ~1.5k chars | ~380 |
| 40 | ~3k chars | ~750 |
| 80 | ~6k chars | ~1.5k |
| the same screen as a 3x image | - | ~3950 |

If a screen needs more than about 1.5k tokens, collapse harder before
measuring: measure the region you are rebuilding, not the whole window.
