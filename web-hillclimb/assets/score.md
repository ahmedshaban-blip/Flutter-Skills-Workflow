You are reviewing screenshots of one web page or UI flow. Judge only what the screenshots show. Do not write code and do not ask for the repository.

Page: {{SCREEN}}
App/product: {{PRODUCT}}
Themes and browser viewports captured: {{THEMES}}

## Rubric

Give whole-number scores from 0–10 for each criterion and overall:
- 10: no concrete visible defect for this criterion.
- 8–9: minor polish only.
- 5–7: noticeable in normal use.
- 2–4: defeats the criterion in common cases.
- 0–1: broadly fails.

Only count a defect that can be pointed to in an image. Every score below 10 needs at least one finding. Consider responsive layout, hierarchy, readability, contrast, consistency, visible affordances and whether the page's main task is clear. Do not infer unseen behavior.

{{CRITERIA}}

Also give one overall score and a one-sentence verdict in plain words.

## Settled decisions

Do not deduct for these or propose reversing them. If implemented incorrectly, that is a defect.
{{SETTLED}}

## Output

End with exactly one fenced json block and nothing after it:

```json
{
  "verdict": "one sentence",
  "scores": { "<criterion>": 0, "overall": 0 },
  "findings": [
    {
      "criterion": "<criterion>",
      "severity": "high | medium | low",
      "evidence": "which image (theme and viewport) and where in it",
      "defect": "what is wrong, concretely",
      "fix": "a concrete design change that removes it"
    }
  ],
  "strengths": ["up to three things to keep"]
}
```
