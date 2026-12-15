# Reports

Always say: **one reviewer** (name the model and window), and which device the screenshots came from (e.g. `emulator-5554`, `Pixel 7`, or `golden test`). One review is one opinion, not consensus — never fill in a score when a reply is missing.

## Baseline

The reviewer's sentence in words, then a table: criterion rows, values, `overall`. This baseline pass is the only score in the climb until the optional final. List open findings grouped by severity, with the image they point at. If you fixed obvious measurable defects before the baseline, say so separately.

## Round

Lead with the outcome in one line: kept, reverted, pending, or survivors awaiting review.

A round after the baseline is a single blind comparison, so there is no score table for it. Then:

- the blind pick in words: what it preferred, and its one-sentence reason;
- every named regression, with its folder and where in the image;
- each change with its commit id and what stays or goes;
- open findings carried over from the baseline, with severity;
- remaining budget, and what happens next.

If the last three decided rounds all picked the same folder, say so and repeat the position-bias warning that
`hc logs` prints; propose a fresh reviewer session before trusting the next pick.

## Reverted round

Say plainly that the round lost, which commits were reverted, and why — quoting the reviewer, not paraphrasing it into a judgement of your own. If you tried a survivor pass, report it as part of the same round.

## Final

Baseline versus the final score, per criterion, with the reviewer's sentence for each. Generate `review-summary.html` via `hc html --open` (which automatically compares `round 0` against the last kept build, renders the full progression timeline across every round, and groups the base screen and all interactive states with diff heatmaps). Then: fixes that stuck, findings you declined and why, the behavior checks you ran and what you could not check, and the single most worthwhile next step.

## Skeptic follow-up

A contested round - the pick was `same`, or the pick was the new capture with exactly one named regression in it - gets one skeptic pass on the same images. The skeptic only confirms or retracts breakage; it never picks a winner. Count its pass as part of the same round and the same budget. Report which of the four outcomes happened:

- `same` and the skeptic named nothing concrete -> **revert** (the tie rule); say "clean same".
- `same` and the skeptic confirmed a regression in the new capture -> **revert**, quoting its evidence.
- the single regression was retracted -> **keep**; the pick for the new capture stands.
- the single regression was confirmed -> **revert**.

## Never

- invent, average, infer or repair a score;
- claim improvement without the reviewer's numbers and verdict;
- compare shots taken with different content, theme, font scale or device without flagging the change in evidence.
