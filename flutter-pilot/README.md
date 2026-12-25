# flutter-pilot

## Install

Three routes. The first is the one to use.

**1. The installer, from the clone root (recommended).**

```bash
git clone https://github.com/ahmedshaban-blip/flutter-pilot
cd flutter-pilot
./fp-install.sh --antigravity      # or --claude, or --project ~/code/my_app
./fp-install.sh --check
```

It copies the whole skill **including `packages/pilot_flutter`**, which is what
`fp setup-app` needs, and puts `fp` on your PATH.

**2. `gh skill install` (generic).**

```bash
gh skill install ahmedshaban-blip/flutter-pilot SKILL.md --agent antigravity
```

Needs GitHub CLI 2.90.0 or later; `gh skill` is in public preview.

This repo's `SKILL.md` sits at the root, not under `skills/`, so the `SKILL.md`
argument is what points the CLI at it. Whether it brings `packages/` along
depends on the installer; if it copies only the skill folder, `fp setup-app`
cannot find the package. `./fp-install.sh --check` says so plainly:
`pilot_flutter: MISSING`. Use route 1 if that happens.

**3. Manual.** Copy the folder that holds `SKILL.md` into your skills directory
(`~/.gemini/config/skills/flutter-pilot/` for Antigravity, `~/.claude/skills/`
for Claude Code, `.agents/skills/` in a project) and make sure `packages/`
ends up inside it.

## One-time app setup

```bash
cd ~/code/my_app
fp setup-app .
```

It adds `pilot_flutter` as a path dependency and patches `main()` behind
`kDebugMode`, printing every change, and reports `ok` for anything already
right. Then `flutter pub get`.

## Every session

```bash
flutter run                        # keep the VM service URI it prints
fp use http://127.0.0.1:8181/AbC=/
fp snap
```

Then `fp tap #3`, `fp type #4 "a@b.io"`, `fp run "tap #3; type #4 hi"`.
`SKILL.md` is the page an agent reads; it is 124 lines.

## Tests, only when asked

```bash
fp test init . --patrol-source pub   # once per app, asks about fork vs pub
fp test record login                 # then the flow, one action per command
fp test stop && fp test gen login && fp test run login
```

`references/patrol.md` has the whole flow: recording rules, the
selector-to-finder table, the generated file, and the errors.

## What it costs

On a real 46-element screen: the default `marionette` listing is 8113
characters, its own compact mode 3751, `fp snap` 780, and each action after
that about 107. Method: `references/token-budget.md`.

## What is in the repo

- `SKILL.md` - what an agent reads. `README.ar.md` (Arabic overview),
  `START-HERE.ar.md` (first run), `INSTALL-ANTIGRAVITY.ar.md` (install).
- `scripts/flutter_pilot.py` - the `fp` command, Python 3 stdlib only.
  `fp`, `fp.cmd`, `fp-install.sh` are the wrappers and the installer.
- `references/` - setup, every flag, the test flow, troubleshooting, the
  measured token numbers. `assets/session-prompt.md` - a prompt to hand an agent.
- `test/` - 78 tests, no app and no device needed.
- `packages/pilot_flutter/` - the app-side package, a renamed fork of
  LeanCode's `marionette_flutter` 1.1.0 (Apache-2.0, see its `NOTICE`). The VM
  service extension names and the wire format are unchanged, so LeanCode's
  `marionette_cli` drives it as it drives the original. Its upstream `test/`
  and `example/` are vendored too.

The skill is Ahmed's. `marionette_flutter`, `marionette_cli` and the design
they implement are LeanCode's, Apache-2.0.
