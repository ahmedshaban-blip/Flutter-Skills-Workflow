Two captures of the same web page/flow are attached in folders `A` and `B`. One is newer. You are not told which. Judge only the screenshots.

Page: {{SCREEN}}

## Step 1 - name every regression first

Before any preference, list every **regression** you can name: something that works in one capture and is broken or worse in the other. For each one give the folder it is **worse in** (`worse_in`: `A` or `B`), `evidence` (folder, theme, viewport, and location in the image), and `what` is worse. If you can name none, your `regressions` array is empty (`[]`). Do not put a preference here - only breakage.

## Step 2 - only then, the pick

For every criterion, say which capture is better: `A`, `B`, or `same`. Then say which is better **overall** for the person using the site. Answer `same` only when you cannot identify a concrete difference that matters to a real user.

{{CRITERIA}}

## Settled decisions

{{SETTLED}}
A difference that only follows one of these is not a reason to prefer either capture.

## Output

Write the `regressions` array before the `better` object as you compose your reply. End with exactly one fenced json block and nothing after it:

```json
{
  "regressions": [
    { "worse_in": "A | B", "evidence": "folder, theme, viewport and location", "what": "what is worse" }
  ],
  "better": { "<criterion>": "A | B | same", "overall": "A | B | same" },
  "why": "one or two sentences"
}
```
