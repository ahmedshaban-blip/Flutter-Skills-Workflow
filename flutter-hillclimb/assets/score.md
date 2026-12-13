You are reviewing screenshots of one screen of a mobile app. Score what the images show. Do not write code, do not ask for the repository.

Screen: {{SCREEN}}
App: {{PRODUCT}}
Themes captured: {{THEMES}}

## Rubric

Whole numbers 0–10 for each criterion and for overall. Anchors:
- 10: you cannot name a concrete defect in the images for this criterion.
- 8–9: minor polish only.
- 5–7: a careful person would notice it in normal use.
- 2–4: it defeats the criterion's purpose in common cases.
- 0–1: it fails broadly.

Only a defect you can point at in an image counts. Every score below 10 needs at least one finding.

{{CRITERIA}}

Also give one **overall** score and a one-sentence verdict in plain words.

## Settled decisions

Do not deduct for these and do not propose reversing them. If one is implemented wrongly, that is a defect.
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
      "evidence": "which image (theme) and where in it",
      "defect": "what is wrong, concretely",
      "fix": "a concrete design change that removes it"
    }
  ],
  "strengths": ["up to three things to keep"]
}
```
