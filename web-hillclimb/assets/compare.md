Two captures of the same web page/flow are attached in folders `A` and `B`. One is newer. You are not told which. Judge only the screenshots.

Page: {{SCREEN}}

## What to decide

For every criterion, say which capture is better: `A`, `B`, or `same`. Then say which is better overall for the person using the site. Answer `same` when you cannot identify a concrete difference that matters to a real user.

{{CRITERIA}}

Name every visible regression: something present in one capture that is broken or worse in the other. Identify folder, theme, viewport, and location.

## Settled decisions

{{SETTLED}}
A difference that only follows one of these is not a reason to prefer either capture.

## Output

End with exactly one fenced json block and nothing after it:

```json
{
  "better": { "<criterion>": "A | B | same", "overall": "A | B | same" },
  "why": "one or two sentences",
  "regressions": [
    { "worse_in": "A | B", "evidence": "folder, theme, viewport and location", "what": "what is worse" }
  ]
}
```
