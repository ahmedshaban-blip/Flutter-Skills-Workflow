# Reports

Name the single reviewer (model and chat/window) and state that the evidence is browser screenshots captured with Playwright Chromium, including the viewports and themes. One review is one opinion, not consensus; never fill in a missing score.

## Baseline

Quote the reviewer's one-sentence verdict, then list criterion scores and overall. This baseline pass is the only score in the climb until the optional final. Group open findings by severity and cite the theme and viewport. Note any obvious fixes made before the baseline separately.

## Round

Lead with one outcome: kept, reverted, pending or awaiting survivor review.

A round after the baseline is a single blind comparison, so there is no score table for it. Then give:
- the blind A/B pick and the reviewer's one-sentence reason;
- every named regression with folder, theme, viewport, and location;
- changes and commit identifiers, what stays/goes;
- open findings carried over from baseline, with severity;
- remaining budget and next step.

If the last three decided rounds all picked the same folder, repeat the position-bias warning from `hc logs` and propose a fresh reviewer session.

## Reverted round

Say plainly that the round lost, identify what was reverted, and quote the reviewer's evidence rather than inventing a rationale.

## Final

Compare baseline (`round 0`) with the final score by criterion, quote the reviewer's summary, and generate `review-summary.html` via `hc html --open` (which compares `round 0` vs the last kept build with the full progression timeline and interactive Slider / Hold / 2-Color Diff comparator). List fixes that stuck, findings declined and why, behavior/accessibility checks run and gaps, and the most worthwhile next step.

## Skeptic follow-up

A contested round (`same`, or new picked with exactly one named regression) gets one skeptic pass on the same images:
- `same` + nothing concrete -> **revert** ("clean same").
- `same` + confirmed regression -> **revert**, quoting evidence.
- single regression retracted -> **keep**.
- single regression confirmed -> **revert**.

## Never

- invent, average, infer or repair a score;
- claim improvement without the reviewer verdict and numbers;
- compare screenshots made with different routes, content, themes or viewports without flagging the change in evidence.
