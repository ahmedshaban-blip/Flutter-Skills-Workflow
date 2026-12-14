Two captures of the same screen, in folders `A` and `B`, are attached again. One is newer. You are not told which. Judge only the images.

Screen: {{SCREEN}}

{{QUESTION}}

Answer from the images only. You may confirm or retract breakage. You do not pick a winner - you only decide whether the breakage is real.

## Output

End with exactly one fenced json block and nothing after it:

```json
{
  "confirmed": [ { "evidence": "which folder and where in the image", "what": "the breakage" } ],
  "retracted": [ { "evidence": "which folder and where in the image", "why": "why it is not real" } ],
  "notes": "one line"
}
```
