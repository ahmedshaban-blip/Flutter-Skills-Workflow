---
name: flutter-pilot
description: Drive a running Flutter app (debug) from the shell - see the screen, tap, type, swipe, back, keys, batch steps - through the `marionette` CLI, with numbered controls, labels folded into their control and a diff instead of a widget tree. Use when an agent must operate a Flutter app and context cost matters.
---

# flutter-pilot

`fp` talks to a running Flutter app through LeanCode's `marionette` CLI and
prints the minimum an agent needs: the screen as numbered lines, then only
what changed after each action.

## Setup, once per app

```bash
fp setup-app ../my_app        # adds pilot_flutter, patches main(), prints every change
```

It checks before it writes: a piece that is already right is reported `ok` and
left byte-identical, and `--dry-run` shows the diff without touching anything.
Then `flutter pub get` and `flutter run`.

By hand (or in a monorepo where the path differs): `references/setup.md`.

## Once per machine, once per session

```bash
dart pub global activate marionette_cli   # the bridge fp drives
fp use http://127.0.0.1:8181/AbC=/        # the URI flutter run prints
fp use -i iphone                          # or a registered instance name
fp snap
```

## The loop

```bash
fp snap                 # the screen, numbered
fp tap #3               # act, then only the change
fp type #4 "a@b.io"     # replaces the field's value; --submit presses enter
fp swipe #5 up 300      # drag inside an element; or: fp swipe 200,700 200,200
fp back
fp key enter            # enter, tab, escape, arrows, a-z; --modifiers control,shift
fp find save            # matching lines only, from the last snapshot
fp run "tap #3; type #4 a@b.io; key enter"   # several steps, one diff
fp snap --scope form    # re-read one subtree; refs outside it still work
fp state                # what this session remembers
```

## Refs and selectors

- A ref (`#3`) is a number, not a key. Never type a key, a bound or a
  coordinate unless a ref cannot work.
- Already know the element? Skip the snap: every action takes `--key`,
  `--id`, `--text` or `--type` instead of a ref, and needs no snapshot at
  all. `fp tap --key save`, `fp type --text Email "a@b.io"`. The `ok` line
  names the selector, so a batch stays readable.
- An element keeps its number while it exists, even when its text changes;
  new ones get new numbers, and numbers are never reused. A ref that no
  longer exists is an error, not a guess: `fp snap` again.
- Know a label and not a ref? `fp find <label>`.

## Reading the output

```
snap 21/46                  21 lines for 46 elements: labels are folded in
#12 Radio<int> key=radio_1 "One"   the control and its label, one line
ok #3                       the action ran (--verbose adds marionette's line)
- #8 Text "Static tile"     gone          + #22 Text "x"  new
~ #1 Text key=last_action "Last action: Primary"   text changed
=                           nothing changed
full 21                     most of the screen changed: here is the new screen
off / out / on   disabled / off screen / toggled on    ! app not in front
```

`fp run` reads the screen after each step. A step that fails, or that changes
nothing, is named where it happened (`! step 2 (tap) changed nothing`) and the
run stops there, so batching never hides a dead step.

Exit codes: `0` ok, `1` app or connection failure, `2` usage or bad ref.
Every failure is one line on stderr starting with `err:`.

## Tests, only when he asks

He asked for a test when he says "make a test for the login screen", "cover
this with a Patrol test", "write a test that does X". Ask these five once,
before any work, and keep the answers with the flow:

1. which app (when the repo holds more than one)
2. which device (attached phone or emulator)
3. what counts as success (what must appear or change for the test to pass)
4. patrol source: fork or pub (`fp test init` asks once, then remembers)
5. a permanent test, or a one-off check (one-off: drive it, generate nothing)

Record every flow with `--success "text that must be on screen at the end"`:
without it a replay has no end-state check at all and only proves the steps
ran. `fp test record` and `fp test stop` warn when it is missing.

Then `fp test init`, `record`, `stop`, `replay` (fast check on the live
`flutter run` session without rebuilding or dropping the VM service URI),
or `gen` + `run` (permanent Patrol test, stops the active `flutter run` on
the same device, and says afterwards whether the old endpoint still answers),
as `references/patrol.md` lays out.

What a `replay` pass proves: every step's selector resolved and ran, the words
recorded after each step are on screen again (on a visible element, the same
number of times), and the `--success` text is there at the end. It does not
prove a value that is not on screen, a number that is not in `--success`,
state saved behind the screen, or anything a second later. Put the value you
care about in `--success`, or generate a Patrol test and write a real expect. Whenever you create a
test folder for the session (such as `patrol_test/`), add it to `.gitignore`
at the start of the session (`fp test init` does this automatically for
`patrol_test/`). If `fp test replay`
reports `not on start screen`, navigate there with `fp` first and replay
again. Never start this on your own: a check he asked for once is `fp snap`
plus a report, not a test file.

## Rules that keep it cheap

1. One action per command, and do not snap again after it: the action already
   returned the change.
2. Know the sequence? `fp run` it: one command, one diff, no per-step screen.
3. Snap at the start, and only when the change was `full` or a ref was
   rejected. `fp run` reads the screen after every step, so a batch is safe,
   but each step is still one round trip inside one command.
4. Never pass `--raw` (the uncompacted listing) unless a listing looks wrong,
   and never echo the screen back to the user: say what you did in one line.
5. Prefer `fp find` over a fresh snap when you know the words on screen.

## When it fails

- `err: no ref #12` - the screen changed. `fp snap`.
- `err: marionette CLI not found` - `dart pub global activate marionette_cli`.
- `err: ... Connection refused` - the app stopped, or the URI is from an
  earlier run. Restart `flutter run` and `fp use` the new URI.
- `err: timed out` - the app is paused at a breakpoint or busy in a reload.
- `err: no recorded flow 'x'` / `err: patrol CLI not found` - `fp test
  record x` first, and `dart pub global activate patrol_cli`.
- Anything else: `references/troubleshooting.md`.

## Limits

- Debug and profile builds only; a release build has no VM service.
- Only Flutter widgets. System dialogs, permission sheets, keyboards and
  webviews are outside the tree: marionette's native lane covers those
  (`marionette native-connect --platform android`).
- A tap is a real pointer event at the widget's centre: what a finger would
  hit is what gets hit. `pilot_flutter` is a renamed fork of LeanCode's
  `marionette_flutter` 1.1.0; an app on `material_ui` or `cupertino_ui` would
  need those integrations forked too (`packages/pilot_flutter/NOTICE`).

## Files

`references/`: setup.md (app side), commands.md (every flag), patrol.md (the
test flow), troubleshooting.md, token-budget.md.
