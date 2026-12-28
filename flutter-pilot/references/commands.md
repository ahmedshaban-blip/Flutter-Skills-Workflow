# Every command

`fp` forwards to `marionette`; each call reconnects, so one action per call
unless you batch with `fp run`. `FP_MARIONETTE` points at a different binary,
`FP_TIMEOUT` changes the default 40 s, `FP_STATE` moves the state file.

| Command | What it prints | Behind it |
| --- | --- | --- |
| `fp use <uri>` / `fp use -i <name>` | `tgt=...` | remembered, no call |
| `fp snap` | `snap 21/46` and one line per control | `get-interactive-elements --compaction=compact` |
| `fp snap --bounds` | adds `@x,y,wxh` per line | same |
| `fp snap --no-pair` | one line per element, labels not folded | same |
| `fp snap --raw` | the untouched listing | same, unparsed |
| `fp snap --scope KEY` (repeatable) | only inside that key's subtree; the rest of the screen stays stored, so earlier refs keep working | `--ancestor-keys` |
| `fp tap <ref>` | `ok #3` + the change | `tap` |
| `fp type <ref> "text"` | `ok #4` + the change | `enter-text --input` |
| `fp type --focused "text"` | same, into the focused field | `enter-text --focused` |
| `fp type <ref> "text" --submit` | types, then presses enter | `enter-text`, `press-key` |
| `fp swipe <ref> <dir> [px]` | `ok #5` + the change | `swipe --direction --distance` |
| `fp swipe x1,y1 x2,y2` | same, between screen points | `swipe --start-x ...` |
| `fp back` | `ok back` + the change | `press-back-button` |
| `fp key <name> [--modifiers a,b]` | `ok key enter` + the change | `press-key` |
| `fp run "<step; step>"` | one `ok` per step, then one combined diff | the same commands, one process |
| `fp find <words>` | matching lines, or `none` | reads the last snapshot |
| `fp state` | `tgt=... refs=... age=... last=...` | reads the state file |
| `fp state --check` | `refs=21 changed=0` | re-reads the app, prints no lines |
| `fp setup-app <app>` | one `ok`/`added`/`warn` line per piece, plus a diff | edits pubspec.yaml and main.dart |
| `fp test init <app>` | `ok`/`added`/`warn` per piece, plus a diff | edits pubspec.yaml, makes patrol_test/ |
| `fp test record <name>` | `rec <name>` | starts recording the next actions |
| `fp test stop` | `saved <name>: N steps -> path` | writes `~/.flutter-pilot/flows/<name>.json` |
| `fp test gen <name>` | `wrote patrol_test/<name>_test.dart: N steps, M lines` | writes the Dart test |
| `fp test run <name>` | a warning that patrol stops `flutter run`, then `pass <name> (37s)` or `fail <name> (41s): <assertion>`, then whether the old endpoint still answers | `patrol test --target ...` |
| `fp test list` | one line per recorded flow | reads the flows folder |
| `fp --help` | usage | - |

## Flags

| Flag | Where | What |
| --- | --- | --- |
| `--verbose` | actions | full action line, e.g. `ok tap #3 (Tapped element matching: {key: submit})` |
| `--bounds` | snap, actions | show boxes; off by default because they cost the most |
| `--no-pair` | snap | do not fold labels into controls |
| `--raw` | snap | the uncompacted marionette listing |
| `--scope KEY` | snap | repeatable; only that subtree is re-read and printed, everything else stays in the session |
| `--no-verify` | run | do not flag a step that changed nothing |
| `--no-coord-check` | test replay | do not check that a recorded point still holds the element it was recorded on |
| `--ancestor KEY` | actions | repeatable, outermost first; scope the search |
| `--dry-run` | setup-app, test init | print the diff, write nothing |
| `--package PATH` | setup-app | a different `pilot_flutter` folder |
| `--widget EXPR` | test gen | the app's entry widget, e.g. `"MyApp(auth: false)"` |
| `--force` | test gen | overwrite an existing test file |
| `--device ID` | test run | pass `--device` through to patrol |
| `--verbose` | test run | print the whole patrol log |

## Selectors instead of a ref

Every action accepts the matcher flags directly, when there is no snapshot or
the element is not in it:

```
--key K          ValueKey<String>
--id I           Semantics identifier
--text T         visible text
--type T         widget type name, e.g. ElevatedButton
--x X --y Y      a point
--ancestor KEY   repeatable, outermost first: scope the search
```

A ref is translated to the strongest selector it has: key, then identifier,
then text when that text is unique on screen, then the element's centre as
coordinates. A selector on the command line needs no snapshot at all. Nothing is ever guessed: if none of those exist, `fp` refuses and
tells you what to do.

## run

```bash
fp run "tap #3; type #4 ahmed@x.io; key enter"
fp run "tap #3" "type #4 hi"          # same, one argument per step
fp run "tap #3; snap; tap #12"        # snap between steps after a navigation
```

- One process, one final diff against the screen you started from.
- The screen is read after **every** step, so a step that fails, or that
  changes nothing, is named where it happened: `! step 2 (tap) changed nothing`.
  The per-step reads cost latency, not output: only warnings print.
- A step whose ref is not in the snapshot refreshes once and retries.
- A failing step stops the run, prints the steps that ran, what changed so
  far, and exits 1.
- `snap` as a step refreshes silently; use it when the next step targets the
  new screen.

## Behind the wrapper

```bash
fp tap #3
# becomes:
marionette --uri <uri> --timeout 40 tap --key ds_primary_button
```

Useful marionette commands `fp` does not wrap (call them directly):

- `marionette -i <name> get-logs`
- `marionette -i <name> scroll-to --key list --text "Item 40"`
- `marionette -i <name> take-screenshots --output dir`
- `marionette -i <name> hot-reload` / `hot-restart`
- `marionette -i <name> set-device-config --text-scale 1.3 --dark-mode`
- `marionette native-connect --platform android`, then `native-get-elements`,
  `native-tap` for system dialogs and webviews.
