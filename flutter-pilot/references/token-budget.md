# What this costs, measured

The fixture is a real 46-element screen from LeanCode's own example app
(`website/demo/xray.json` in `marionette_mcp`). Character counts are exact;
token counts are `chars / 4`, the usual rough estimate for mixed English and
code.

| Payload | Characters | ~Tokens |
| --- | --- | --- |
| `marionette get-interactive-elements` (default, `--compaction=none`) | 8113 | 2028 |
| the same with `--compaction=compact` | 3751 | 938 |
| `fp snap` before label pairing (the first cut) | 879 | 220 |
| `fp snap` with label pairing | 780 | 195 |
| `fp tap #3` after that, with the change | 107 | 27 |
| `fp run "tap #3; type #4 hi"`, two steps, one diff | 111 | 28 |
| `fp run` where nothing changed | 14 | 4 |
| `fp find one` | 77 | 19 |
| `fp state` | 62 | 16 |

## 0.3.0, measured on the same fixture

The changes that move these numbers: a changed row now prints only what
changed, a scoped snap keeps the rows outside it, and the run/record warnings
add lines where they are worth it.

| Payload | 0.2.0 chars | 0.3.0 chars | Why |
| --- | --- | --- | --- |
| `fp snap` | 236 | 236 | unchanged |
| `fp tap #3` (one changed row) | 282 | 269 | the `~` line drops the type and key it already had |
| `fp run`, three steps | 327 | 384 | one `ok` line per step now carries the step number and the selector |
| scoped snap, then act on an outside ref, to the same end state | 580, 6 calls, 2 failed | 386, 4 calls, 0 failed | the scoped snap no longer drops the rows it did not read |
| record + replay a three-step flow | 1434 | 1409 | `saved <name>: 3 steps` no longer prints the flows path |
| `fp test run` | 1502 | 1573 | warns that patrol stops `flutter run`, and says whether the old endpoint still answers |

One screen read costs 10% of the default listing, and every action after it
costs about 27 tokens instead of another full screen.

## Where the savings come from

1. **Refs instead of payload.** `#3` replaces a key, a type, a text and four
   numbers. The agent repeats `#3`, not `DsPrimaryButton key=ds_primary_button`.
2. **Bounds dropped.** Boxes are the single biggest per-line cost and are only
   needed for coordinate taps. `--bounds` puts them back.
3. **Wrappers dropped.** A `GestureDetector` that sits in exactly the box of
   the button it wraps adds nothing; on the fixture that is 9 of 46 lines.
4. **Icon glyphs dropped.** `RichText` lines carrying a private-use character
   say nothing.
5. **Labels folded into their control.** `#12 Radio<int> key=radio_1` plus
   `#13 Text "One"` becomes `#12 Radio<int> key=radio_1 "One"`: 33 lines
   become 22 on the fixture, and the words survive on the line you would act
   on. A label is folded only into a control that has no text of its own, and
   a label beside a control (a radio and its text are siblings, not parent and
   child) only into a control that carries a key or identifier, so a screen
   title next to a back button is never mistaken for its label.
6. **Deltas.** After an action the tool prints `-`, `+`, `~` lines only, and
   `=` when nothing moved. A navigation is the exception: when most of the
   screen changed, printing the new screen is cheaper than printing the diff,
   so it prints `full N` and the lines.
7. **Batching.** `fp run` does several actions in one process and prints one
   combined diff, so a five-step flow costs one `ok` line per step plus the
   diff, not five screens.
8. **No envelope.** No JSON, no repeated `Found N interactive element(s)`,
   no per-call boilerplate. One line per control, one line per action.

## The baseline this replaces

LeanCode's MCP server is the thing to beat: its tool catalog alone is about
25-30 KB of descriptions (~6-8k tokens) sitting in context before any work,
and one tool call returns the listing twice, as text and as
`structuredContent` (about 1,900 tokens for this same screen). The CLI plus
`fp` removes the catalog and keeps one copy of the listing.

`SKILL.md` itself is about 5.2 KB (~1,300 tokens) and is the only part loaded
up front; `references/` is read only when something needs it.
