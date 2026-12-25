# When something goes wrong

`fp` prints one line starting with `err:` and exits non-zero. Exit `1` is the
app or the connection, `2` is how you called it.

| Line | Cause | Fix |
| --- | --- | --- |
| `err: no ref #12 (last snap had 21 refs)` | the screen changed, or the state file is from another session | `fp snap` |
| `err: marionette CLI not found` | not installed, or not on PATH | `dart pub global activate marionette_cli` |
| `err: no app selected` | no `fp use` yet | `fp use <uri>` or `fp use -i <name>` |
| `err: ... Connection refused` / `SocketException` | the app stopped, or the URI is from an earlier run | restart `flutter run`, `fp use` the new URI |
| `err: timed out after 40s` | the app is paused at a breakpoint, or busy hot reloading | resume the app, retry, raise with `--timeout` |
| `err: Instance "x" not found` | the name is not registered | `marionette list`, then `marionette register` |
| `err: Missing required selector` | a matcher flag was empty | pass a real `--key`/`--text` |
| `err: ... service extension not available` | `pilot_flutter` and the CLI are on different lines, or the binding is missing | align versions; check `main()` |
| `err: run: unknown step 'x'` | a typo inside `fp run` | tap, type, swipe, back, key, snap |

## No error, but the result is wrong

**The listing is sparse.** The app wraps its own widgets and has no
`PilotConfiguration`: see `references/setup.md` step 3.

**`! app not in front (paused)`** A system dialog, the notification shade, a
biometric prompt or another app covers it. Taps land nowhere useful. Dismiss
it, or use the native lane.

**A tap says ok and nothing happens.** In order: the element is `off`
(disabled), or `out` (off screen - scroll to it), or the tap landed on a
covering overlay, or the widget handles a different gesture (long press,
double tap). Try `fp tap --x .. --y ..` on the centre of the visible control.

**Two elements share one text.** `fp` will not use `--text` for an ambiguous
label; it taps the centre of the ref's box instead. If that is wrong, use
`--ancestor` with the key of the repeated container.

**A text field cannot be typed into.** It has no key, no identifier and no
unique text. Tap the field, then `fp type --focused "..."`. A field with only
a hint or label shows `lbl=...` and can be tapped by its ref.

**A label was folded into the wrong control.** `fp snap --no-pair` gives one
line per element again, and `fp tap --text "the label"` still works.

**Refs jump around between runs.** The state file was deleted or another
target is in use. Refs are per target (`tgt=...` in `fp state`).

## Patrol tests

| Line | Cause | Fix |
| --- | --- | --- |
| `err: no app for tests` | `fp test record` before `fp test init` | `fp test init <app>` |
| `err: no recorded flow 'x'` | the flow was never saved | `fp test record x`, act, `fp test stop` |
| `err: nothing was recorded` | `fp test stop` with no action in between | record at least one action |
| `err: ... exists; pass --force` | the test file is already there | regenerate with `--force`, or edit the file by hand and stop using `gen` for it |
| `err: patrol CLI not found` | `patrol_cli` is not installed | `dart pub global activate patrol_cli` |
| `fail <name> (...): Expected: ...` | the test ran and the screen did not match | that is a real finding: fix the app, or re-record the flow |
| `// TODO(fp):` in the generated test | a step had no selector a finder can use | give the widget a `Key`, then re-record |

A generated test that fails because the app changed is doing its job. A
generated test that fails because a step lost its selector shows up as a
`TODO` line, not as a wrong action.

## Cost regressions

If a snap suddenly costs thousands of characters, the app is returning a
listing `fp` cannot compact: check `fp snap --raw` for elements that are huge
(a `Text` holding a whole document, for instance). `--scope` on one container
cuts the payload down.
