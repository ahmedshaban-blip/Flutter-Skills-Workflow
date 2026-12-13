Two captures of the same screen of a mobile app are attached, in folders `A` and `B`. One is newer. You are not told which. Judge only the images.

Screen: {{SCREEN}}

## What to decide

For each criterion say which capture is better: `A`, `B`, or `same`. Then say which is better **overall** for the person using the app. Answer `same` when you cannot name a concrete difference that matters to a real user.

{{CRITERIA}}

Name every **regression**: something that works in one capture and is broken or worse in the other. Say which folder and where.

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
    { "worse_in": "A | B", "evidence": "folder and where", "what": "what is worse" }
  ]
}
```
