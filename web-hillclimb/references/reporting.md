# Reports

Name the single reviewer (model and chat/window) and state that the evidence is browser screenshots captured with Playwright Chromium, including the viewports and themes. One review is one opinion, not consensus; never fill in a missing score.

## Baseline

Quote the reviewer's one-sentence verdict, then list criterion scores and overall. State the two-pass noise measurement and applied floor (1). Group open findings by severity and cite the viewport/theme. Note any obvious fixes made before the baseline separately.

## Round

Lead with one outcome: kept, reverted, pending or awaiting survivor review. Then give:
- the candidate's reviewer verdict;
- each criterion's kept score → candidate score → change, including drops beyond noise;
- the blind A/B pick and the reviewer's reason;
- changes and commit identifiers, what stays/goes;
- unresolved findings and severity;
- remaining budget and next step.

## Reverted round

Say plainly that the round lost, identify what was reverted, and quote the reviewer's evidence rather than inventing a rationale. Any survivor pass stays within the same round.

## Final

Compare baseline with last kept scores by criterion, quote the reviewer's summary, list fixes that stuck, findings declined and why, behavior/accessibility checks run and gaps, and the most worthwhile next step.

## Never

- invent, average, infer or repair a score;
- claim improvement without the reviewer verdict and numbers;
- compare screenshots made with different routes, content, themes or viewports without flagging the change in evidence.
