# Reports

Always say: **one reviewer** (name the model and window), and which device the shots came from. Never present one opinion as consensus, and never fill in a missing number.

## Baseline

The reviewer's sentence in words, then a table: criterion rows, values, `overall`. State the noise from the two passes and the value used (floor 1). List open findings grouped by severity, with the image they point at. If you fixed obvious measurable defects before the baseline, say so separately.

## Round

Lead with the outcome in one line: kept, reverted, pending, or survivors awaiting review.

Then:

- the reviewer's sentence for the candidate;
- a table of each criterion: kept round → candidate → change, and every value that moved beyond the noise;
- the blind pick in words: what it preferred, and its one-sentence reason;
- each change with its commit id and what stays or goes;
- open findings that were not addressed, with severity;
- remaining budget, and what happens next.

## Reverted round

Say plainly that the round lost, which commits were reverted, and why — quoting the reviewer, not paraphrasing it into a judgement of your own. If you tried a survivor pass, report it as part of the same round.

## Final

Baseline versus last kept, per criterion, with the reviewer's sentence for each. Then: fixes that stuck, findings you declined and why, the behavior checks you ran and what you could not check, and the single most worthwhile next step.

## Never

- a score you invented, averaged or inferred;
- "the design is now much better" without the reviewer's sentence and the numbers;
- a comparison across different devices or content without flagging that the evidence changed.
