# Reports

Always say: **one reviewer** (name the model and window), and which device the shots came from. Never present one opinion as consensus, and never fill in a missing number.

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

Baseline versus the final score, per criterion, with the reviewer's sentence for each. Then: fixes that stuck, findings you declined and why, the behavior checks you ran and what you could not check, and the single most worthwhile next step.

## Skeptic follow-up

A contested round - the pick was `same`, or the pick was the new capture with exactly one named regression in it - gets one skeptic pass on the same images. The skeptic only confirms or retracts breakage; it never picks a winner. Count its pass as part of the same round and the same budget. Report which of the four outcomes happened:

- `same` and the skeptic named nothing concrete -> **revert** (the tie rule); say "clean same".
- `same` and the skeptic confirmed a regression in the new capture -> **revert**, quoting its evidence.
- the single regression was retracted -> **keep**; the pick for the new capture stands.
- the single regression was confirmed -> **revert**.

## Never

- a score you invented, averaged or inferred;
- "the design is now much better" without the reviewer's sentence and the numbers;
- a comparison across different devices or content without flagging that the evidence changed.
