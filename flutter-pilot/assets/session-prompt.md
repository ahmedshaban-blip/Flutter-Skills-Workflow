# A prompt to hand an agent

Paste this at the start of a session, with the app already running:

```
Use the `fp` skill to drive the running Flutter app.

App: <vm-service uri from flutter run>   (or: registered instance name)
Goal: <one sentence: the flow to walk, or the bug to reproduce>
Done when: <the observable end state>

Rules: snap once, then act on refs. If you know the sequence, use
`fp run "tap #3; type #4 ...; key enter"` and read the single diff. Do not
re-print the screen. Finish with one line per step you took, plus anything
that failed.
```

And this, when the agent reports a screen instead of doing the work:

```
Do not paste the screen. Snap once, then act: fp tap <ref> / fp type <ref>,
and read only the lines that come back.
```
