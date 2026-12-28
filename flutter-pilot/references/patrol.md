# Patrol tests: record a flow, generate the test, run it

Only when the user asks for a test. Nothing here runs on its own: `fp test`
is a separate set of commands, and no `fp` command starts one for you.

The trigger, in the agent's own words: *he asked for a test on a screen, a
flow, or a bug* ("make a test for the login screen", "cover this with a Patrol
test", "write a test that does X"). If he asked to *check* something once, use
`fp snap` / `fp tap` and report; do not leave a test behind.

## 1. Once per app: `fp test init`

```bash
fp test init ../my_app --patrol-source pub   # --dry-run to look first
```

It checks each piece before touching it and prints `ok` / `added` / `warn`:

| Piece | What it does |
| --- | --- |
| `patrol` dev_dependency | adds `patrol: ^4.12.0` under `dev_dependencies:` if missing |
| `patrol:` section | adds `app_name`, `android.package_name`, `ios.bundle_id`, read from the app's own pubspec, `build.gradle(.kts)` and `project.pbxproj` |
| `patrol_test/` | creates the directory the CLI looks in |
| `.gitignore` | adds `patrol_test/` at the start of the session so generated test folders stay untracked (any other test folder created during a session should also be added to `.gitignore` upfront) |
| `patrol_cli` | reports whether the `patrol` binary is on PATH; if not it prints the one command |

A second run prints `nothing to change` and leaves the pubspec byte-identical.
A `patrol:` section that exists but lacks a field is reported as `warn` and
left alone.

It also remembers the app, its package name and its entry widget
(`runApp(const MyApp())` -> `MyApp`) for the next commands.

## The patrol source: fork or pub

`fp test init` will not guess. With no `--patrol-source` and nothing stored it
prints the two choices and exits `3`, so the agent asks him once:

```
patrol source: fork = his own copy of patrol, survives an upstream deletion; pub = pub.dev, pinned in pubspec.lock
ask him, then: fp test init <app> --patrol-source fork|pub
```

The answer is stored in the state file and reused; passing the flag again
switches the dependency in one clean replacement.

**pub** writes `patrol: ^4.12.0`.

**fork** writes a git dependency on his fork, pinned to the release tag:

```yaml
dev_dependencies:
  patrol:
    git:
      url: https://github.com/ahmedshaban-blip/patrol.git
      ref: patrol-v4.12.0
      path: packages/patrol
```

Why that form, from the fork's own pubspec at that tag
(`packages/patrol/pubspec.yaml`, commit `af05ed80`): it has no `path:`
dependencies and no `resolution: workspace`, so a git dependency on the
package folder resolves on its own. Its two LeanCode dependencies are version
constraints, not paths - `patrol_finders: ^3.6.0` and `patrol_log: ^0.10.2` -
so they still come from pub.dev. The fork therefore protects `patrol` itself,
not the whole chain. To take those from the fork as well, add two more entries
with the same `url` and `ref` and `path: packages/patrol_finders` and
`path: packages/patrol_log`; both exist in that tag.

## 2. Record: `fp test record <name>`

```bash
fp test record login
fp snap
fp tap #4
fp type #5 "ahmed@x.io"
fp key enter
fp test stop
```

- Every action that follows is recorded: tap, type, swipe, key, back.
- Each step keeps the **selector** the action used (key, identifier, text,
  type or point), never the ref: refs do not exist in another run.
- Each step also keeps the words that appeared after it, which become the
  assertion.
- One action per command while recording: `fp run` is refused, because a
  batch would give every step the same change to assert.
- `fp snap`, `fp find` and `fp state` are not recorded.
- `--success "text"` stores the one thing that must be on screen at the end.
  **Always pass it.** Without it the flow has no end-state check: replay then
  proves the steps ran, not that the app ended right, and `record`, `stop` and
  `replay` all say so. `gen` appends it as the last `expect`. `--one-off`
  marks the flow as a check rather than a test, and `fp test gen` then
  refuses to write anything.
- `--device ID` (on `init`, `record` or `run`) pins the device; the flow keeps
  it and `fp test run` passes `--device` on.

Flows live in `~/.flutter-pilot/flows/<name>.json` (`FP_STATE` moves the
folder). `fp test list` shows them. Recording also saves `start_expect`
(from `--start "text"` or the first visible label on the current snap) so
`replay` can verify you are on the right starting screen.

## 2b. Fast live replay: `fp test replay <name>`

```bash
fp test replay login              # runs on the live flutter run session (seconds, no rebuild)
fp test replay login --no-start-check --verbose
```

- Replays every recorded step and checks each step's `expect` plus the flow's
  `--success` text against the **already-running** `flutter run` session.
- A check means: the words are on screen, on an element that is not hidden,
  and as many times as they were when recorded. A recorded coordinate is also
  checked before it is tapped, so a layout shift fails with `the point 66,310
  now holds Text "Info", not DsTile "Info"` instead of tapping the wrong row.
- A screen that settles late is re-read a few times before it fails.
- Keeps the app open and the VM service URI valid (unlike `patrol test`,
  which builds a separate instrumentation APK and stops `flutter run` on the
  same device).
- If the app is not on the flow's starting screen, it exits `1` with
  `err: not on start screen (expected "...")`: navigate there with `fp` first
  (e.g. switch tab or log out) and run `fp test replay <name>` again.
- Use `replay` during active development (after hot reload/restart); reserve
  `fp test run` (Patrol) for final verification, CI, or native system dialogs.

### What a replay pass proves, and what it does not

It proves: every step's selector resolved and ran, the words recorded after
each step are on screen again (visible, and the same number of times), and the
`--success` text is there at the end.

It does not prove: a value that is not on screen, a number that is not in
`--success`, state saved behind the screen, a value that was already right
before the step, or anything that changes a second later. For those, put the
value in `--success` or generate a Patrol test and write a real `expect`.

## 3. Generate: `fp test gen <name>`

```bash
fp test gen login                 # --widget "MyApp(auth: false)" when the entry
                                  #   widget needs arguments, --force to overwrite
```

Writes `patrol_test/<name>_test.dart` in the app:

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:patrol/patrol.dart';
import 'package:demo_app/main.dart';

void main() {
  patrolTest(
    'login',
    ($) async {
      await $.pumpWidgetAndSettle(const MyApp());

      await $(#email_field).enterText('ahmed@x.io');
      await $(#submit_button).tap();
      expect(await $('Welcome').waitUntilVisible(), findsOneWidget);
    },
  );
}
```

How a recorded step becomes a finder:

| Recorded selector | Generated |
| --- | --- |
| `--key ds_primary_button` | `$(#ds_primary_button)` |
| `--key item-3` (not a Dart symbol) | `$(find.byKey(const ValueKey('item-3')))` |
| `--id login_form` | `$(find.bySemanticsIdentifier('login_form'))` |
| `--text Save` | `$('Save')` |
| `--type ElevatedButton` | `$(ElevatedButton)` (Flutter built-ins only) |
| `--x 200 --y 400` | `await $.tester.tapAt(const Offset(200, 400));` |
| swipe | `await $.tester.dragFrom(const Offset(x, y), const Offset(dx, dy));` |
| key / key + modifiers | `sendKeyEvent` / `sendKeyDownEvent` + `sendKeyUpEvent` |
| back | `await $.tester.binding.handlePopRoute();` |
| the change after a step | `expect(await $('...').waitUntilVisible(), findsOneWidget);` |

`findsWidgets` is used instead of `findsOneWidget` when the words were on
screen more than once, so a correct screen never fails on a duplicate label.

A step that cannot be mapped (a field typed into through `--focused`, a swipe
recorded without bounds) becomes a `// TODO(fp):` comment rather than a wrong
line, so the file always compiles; the command says how many steps it wrote.

## 4. Run: `fp test run <name>`

```bash
fp test run login                 # --verbose for the whole patrol log
fp test run login --device emulator-5554
```

It warns first that patrol builds its own APK and stops `flutter run` on the
same device, then runs `patrol test --target patrol_test/<name>_test.dart` in
the app folder, prints the verdict, and checks whether the session `fp` was
using still answers (`session: alive, fp use it again` or `session: dead
(...); restart flutter run, then fp use the new URI`). One line per fact:

```
pass login (37s)
fail login (41s): Expected: exactly one matching candidate | Actual: _TextWidgetFinder:<Found 0 widgets with text "Welcome">
```

Exit code `0` pass, `1` fail, `2` usage or a missing file. Without
`--verbose` the build log stays out of the context.

## Limits

- Needs the `patrol` CLI (`dart pub global activate patrol_cli`) and a device
  or emulator; `fp test init` tells you if the CLI is missing.
- The generated test starts the app with the widget it detected. An app whose
  entry needs arguments or a provider tree gets `--widget` with the real
  expression.
- A flow is a snapshot of one path through the app. When the UI changes,
  re-record and regenerate instead of editing the generated file.
