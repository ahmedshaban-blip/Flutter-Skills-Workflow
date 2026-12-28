---
name: flutter-hillclimb
description: Improve one Flutter screen in reversible rounds, using screenshots judged by a separate chat session and tallied by a small local script. Use when the user wants to improve or polish a Flutter screen's design with screenshot-based reviews, compare before/after captures, or run a design hillclimb on a mobile app. Do not use for ordinary code refactors or backend work.
---

# Flutter UI hillclimb

A small loop, no council, no delegation, no extra model accounts:

1. You capture the screen (automatically scrolling full scrollable pages with exact 0px overlap — Pillow is what makes that exact, see Requirements — plus any configured BottomSheets, Dialogs, or inline interactive states) from the emulator or a real phone.
2. A **separate chat session** — the user's other model window — sees only the images plus a brief: it scores the screen once at the baseline and, in each later round, makes one blind before/after comparison.
3. The local script `scripts/hillclimb.py` tallies the reply, compares before/after blindly, gates on named regressions, and prints keep or revert.
4. You keep the change or revert the commits. Never patch a losing change forward.

You do the building. You never produce a score.

## Requirements

- **Python 3.9+**, standard library only (the script compiles and runs on 3.9, 3.10, 3.11 and 3.12).
- **`adb` on PATH** to capture from Android. Not needed when the images come from golden/widget tests.
- **Pillow for exact scroll capture.** It is what produces the seamless 0px-overlap pages and the stitched preview. Without it the climb still runs, but scroll capture is **approximate**: pages are sliced at fixed offsets, so they may overlap or leave a gap, and the script prints `APPROXIMATE_SCROLL` at capture time. Install with `python3 -m pip install Pillow`. Pillow also powers the upload downscale (`hc size`), the diff heatmap and the light/dark duplicate check; without it those degrade instead of failing.

## Setup (ask once, then work)

Ask for these together and wait for the answers before capturing or editing:

- The screen and the route that opens it. Exclusions. The complaint in the user's own words. Languages and target sizes. Which states matter (empty, loading, error, long text, RTL if the app ships Arabic, plus any BottomSheets, Dialogs, or expandable widgets inside the screen).
- **Reviewer Mode**: let the user choose one of three modes:
  1. `manual` (default) — user pastes into a fresh external chat window (strongest independence).
  2. `api` — automated vision API call. The provider is inferred from whichever key is in the environment (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`); `--api gemini|openai|openrouter` names one explicitly. With no key and no `--api`, the run stops with an actionable message instead of waiting for a manual paste.
  3. `subagent` — orchestrator spawns a **fresh, isolated read-only subagent per pass** (no code, no diff, no git, no round number, images + prompt file only) and lets the user choose a distinct `--subagent-model` (e.g. `pro` vs `flash` to separate judge and builder tiers).
- **Reload Method** (how code edits are recompiled & reloaded between rounds — let the user choose):
  1. `flutter-run` (recommended on Windows, 100% automatic) — user stops external IDE Run & Debug; orchestrator runs `flutter run -d <device>` as a background daemon and sends `r` (Hot Reload) / `R` (Hot Restart) to its stdin after every edit (full host recompile in <1s, zero manual clicks).
  2. `dds` (works with VS Code / Antigravity Run & Debug) — user pastes the session's VM Service URI from Debug Console (`--vm-service-uri <URI>`); `hc reload` calls Flutter Tooling's `s0.reloadSources` / `hotReload` on DDS to trigger real host-side recompilation without stopping Run & Debug. **Self-healing (0 tokens):** whenever `hc reload` fails, it automatically runs `dart analyze --no-fatal-infos` only on `git diff` modified `.dart` files and prints `ANALYZER_PROBLEMS` — fix those exact errors and retry `hc reload` once automatically before asking the user for a new URI or manual reload.
  3. `manual` (default) — user presses Hot Reload (`r` / ⚡) in their IDE/terminal after each edit.
- **Return-to-Screen Mode** (optional, 0 tokens between rounds): let the user choose how to return to the exact screen/tab after reload/restart:
  - `manual` (default) — user returns to the screen manually.
  - `hook` — invokes generic Dart VM Service extensions `ext.hillclimb.navigate` (after Hot Restart) / `ext.hillclimb.resetView` (after Hot Reload) in <50ms at 0 tokens.
  - `nav-steps` — zero-code deterministic `adb` tap/back/scroll macro stored in `config.json` via `hc nav add` (works on **any** Flutter app without editing Dart code).
  - `auto` — tries `hook` first if registered, falls back to `nav-steps` if configured, otherwise pauses for the user.
- **Criteria**: propose 3–5 for this screen, each with a one-line meaning of success. Get agreement. Frozen for the whole climb.
- **Budget**: 4 rounds by default.

Then:

```sh
run=".hillclimb/<screen>"
python3 <skill-dir>/scripts/hillclimb.py plan "$run" --screen "<screen>" --criteria "clarity,layout,spacing" --rounds 4 \
  --reviewer-mode subagent --subagent-model pro --reload-method flutter-run --return-mode auto --route "/target-route" --base-tab "0"
# Or with VS Code Run & Debug (DDS):
# ... --reload-method dds --vm-service-uri "http://127.0.0.1:54321/abc=/"
```

If the screen contains interactive elements (a button opening a `BottomSheet`, `Dialog`, `Dropdown`, `Tab`, or inline card) or a **multi-step form** (inputs + `Continue`/`Next`), discover and register them at 0 tokens before the baseline capture:

```sh
hc discover                                        # lists clickable Flutter Semantics nodes, [input] fields + scrollable bounds
hc state add "filter-sheet" --pick 2 --reset back  # registers state #2; captures light/dark and presses BACK
hc state add "details-card" --tap "Details" --reset tap_again
hc state add "footer-sheet" --tap "Terms" --scroll-before 1 --reset back   # for triggers below the fold
hc state add "step-2" --pick 4 --fill "#2=Ahmed Test" --fill "#3=a@b.com" --hide-keyboard --reset back  # multi-step form
hc state add "delete-cv-dialog" --pre-tap "More Options" --tap "Delete CV" --reset back:2  # nested dialog/sheet/drawer/menu/tab
hc state add "save-sheet" --tap "Save|حفظ" --reset back                                     # multi-locale aliases (LTR + RTL)
```

**Interactive state safety & reliability (enforced at 0 tokens):** `--pre-tap` works for **any** nested UI (sheets, dialogs, drawers, popup menus, tabs, sub-screens) and accepts `rel:X,Y`, `X,Y`, `#N`, or multi-locale `|` aliases (`"Save|حفظ"`). Relative coordinates mirror automatically across LTR/RTL locales, frames wait until visually settled (preventing blank async PDF/animation captures), unchanged taps retry once and skip fake captures, `back:N` stops early as soon as the base screen returns, and a failed reset aborts remaining states so wrong screens are never tapped. For buttons whose label matches a destructive keyword (`Delete`, `Logout`, `Sign Out`, `حذف`, `خروج`), `hc state add` **blocks** `--reset none` / `--reset tap_again` and requires a safe dismiss (`--reset back`, `--reset back:2`, or `--reset "tap:Cancel"`). Always confirm the button opens a confirmation dialog/sheet first — never automate a direct delete/logout action.

**Transient / auto-navigating screens (any screen that navigates away on a timer, countdown, or animation completion — e.g. splash, intro, OTP redirect, or success screen):** `hc preflight` flags timed navigation with `[transient-screen]`. Always detect this before capturing the baseline and hold the screen frozen using whichever path fits the active session:
1. **Active normal session (default — zero restart from IDE, works without `--dart-define`):**
   - Temporarily guard the timed navigation callback inside the target screen (with `package:flutter/foundation.dart`):
     ```dart
     if (kDebugMode) return; // hillclimb: temporary hold — remove after climb
     ```
   - Push the change with **`hc reload` first** (`reloadSources`, compiles the new guard into the running session), **then** run **`hc reload --restart`** (`hotRestart`) so the screen restarts into the held state. (Always run both in that order — calling `hotRestart` alone can restart the previously compiled kernel without the guard. If the target screen is not the app's `initialRoute`, navigate back to it via `hook` or `nav-steps` after restart.)
   - Always inspect the captured baseline image before sending it to the reviewer to confirm the held screen (and not the destination route) is actually shown.
   - **Mandatory cleanup:** Immediately after the final round (or if the climb stops early), remove the temporary `if (kDebugMode) return;` line and any unused `foundation.dart` import, then run `hc reload` once so timed navigation works normally again.
2. **Fresh `flutter-run` launch (optional zero-revert path):** guard the navigation with a compile-time define that compiles out in release builds:
   ```dart
   if (const bool.fromEnvironment('HILLCLIMB_HOLD')) return;
   ```
   Then launch with `flutter run --dart-define=HILLCLIMB_HOLD=true` during the climb so the screen stays frozen with zero code reverts needed afterward.

**In-app theme, locale & generic return-to-screen hooks (0 tokens, works on any Flutter app):** `hc start` / `hc nav run` / `hc reload` automatically look for debug-only Dart VM Service extensions:
- `ext.hillclimb.setTheme` (`mode`: `light` | `dark` | `system`) — switches themes inside the running app on any screen (even Login or Splash).
- `ext.hillclimb.setLocale` (`code`: e.g. `en` | `ar`) — activated when `--locales en,ar` is passed to `plan`/`start`/`shots`, capturing LTR + RTL automatically in the same run (silently falls back to the current locale if not registered).
- `ext.hillclimb.navigate` (`route`, optional `tab`) — generic callback wired by the host app to jump straight to `--route` after a **Hot Restart** (0 tokens; for screens needing domain data, the app's callback or zero-code `hc nav add` steps supply it).
- `ext.hillclimb.resetView` (`route`, optional `tab`) — generic callback wired by the host app to pop open modals/dialogs, switch back to `--base-tab`, and scroll to top after a **Hot Reload** (0 tokens; Hot Reload preserves all in-memory app data automatically).

When the user chooses `--return-mode hook` (or `auto`) and `ext.hillclimb.navigate` / `ext.hillclimb.resetView` are not yet registered in the project, **automatically create and wire them right after `plan`**, and also do the same when `hc preflight` flags `[missing-theme-hook]` or `hc start` warns that `dark` matched `light`, following these strict non-destructive rules:
1. **Never overwrite or remove** any existing `kDebugMode` blocks, `registerExtension(...)` calls, or debug setup in the project — always append additively.
2. Create a dedicated standalone helper file (e.g. `lib/app/hillclimb_debug_extensions.dart`) guarded by `if (!kDebugMode) return;` and a `bool _registered = false;` idempotency guard (so Hot Reload never throws an already-registered error).
3. Wire all needed callbacks via a single additive call next to `MaterialApp`:
   - `ext.hillclimb.navigate` & `ext.hillclimb.resetView` (when `--return-mode hook|auto`) wired to the app's existing `NavigatorKey` / router (`go_router`, `onGenerateRoute`, etc.) and bottom-nav tab controller if present.
   - `ext.hillclimb.setTheme` (when `dark` is tested) and `ext.hillclimb.setLocale` (when multiple locales are tested) wired to the repo's existing state manager (`Cubit`/`Bloc`, `Riverpod`, `Provider`/`ChangeNotifier`, `ValueNotifier`, or `GetX`).
4. Note in one line which file was created and remind the user to do one Hot Restart (or full run) once if the app was already running so the new `kDebugMode` extensions register.
```dart
bool _registered = false;
void registerHillclimbDebugExtensions({
  void Function(String mode)? onThemeMode,
  void Function(String code)? onLocale,
  void Function(String route, String? tab)? onNavigate,
  void Function(String route, String? tab)? onResetView,
}) {
  if (!kDebugMode || _registered) return;
  _registered = true;
  if (onThemeMode != null) {
    developer.registerExtension('ext.hillclimb.setTheme', (_, p) async {
      onThemeMode(p['mode'] ?? 'light');
      return developer.ServiceExtensionResponse.result('{"ok":true}');
    });
  }
  if (onLocale != null) {
    developer.registerExtension('ext.hillclimb.setLocale', (_, p) async {
      onLocale(p['code'] ?? 'en');
      return developer.ServiceExtensionResponse.result('{"ok":true}');
    });
  }
  if (onNavigate != null) {
    developer.registerExtension('ext.hillclimb.navigate', (_, p) async {
      onNavigate(p['route'] ?? '/', p['tab']);
      return developer.ServiceExtensionResponse.result('{"ok":true}');
    });
  }
  if (onResetView != null) {
    developer.registerExtension('ext.hillclimb.resetView', (_, p) async {
      onResetView(p['route'] ?? '/', p['tab']);
      return developer.ServiceExtensionResponse.result('{"ok":true}');
    });
  }
}
```
If the extension is not registered in the project, `hc start` silently falls back to Android `cmd uimode night yes/no`. If the app also ignores system `uimode` and `dark` is >98.5% identical to `light` (ignoring OS status/nav bars and edge handles), the duplicate `dark` capture is dropped automatically so reviewer vision tokens are not wasted (pass `--keep-duplicate-dark` to retain).

**Interactive state safety:** Before registering a button whose label suggests a mutating or destructive action (e.g. `Delete`, `Logout`, `Submit`), confirm with the user whether it opens a safe confirmation dialog first. If it does, register it with `--reset back` or `--reset "tap:Cancel"` — never automate tapping the destructive confirm action.

Add `.hillclimb/` to `.gitignore`.

Before the first capture, send the reviewer **one** image and ask what it shows. If it cannot describe it, review is impossible: stop and offer the unscored route ([references/unscored.md](references/unscored.md)).

## The loop is three commands, and only one of them needs the user

Run the script; do not hand-build folders or copy files around. `start` plans (first time only), captures
(with `--scroll auto` by default: automatically detects vertical `scrollable="true"` Flutter containers, locks
their exact `bounds`, and slices seamless 0px-overlap pages up to 5 extra viewports — exact overlap needs
Pillow, without it the slices are approximate and the script says `APPROXIMATE_SCROLL`), writes the prompt, and
prints the single command that comes next.

Preferred: the `hc` wrapper in the skill folder, which knows the python path and the run dir (`hc` on macOS/Linux, `hc.cmd` on Windows).

```sh
hc preflight lib/features/<screen>/        # 0-token static Flutter UI check before capturing
hc lint [--path lib] [--strict]            # 0-token design lint; reports before the judge sees anything
hc discover [--emu|--device] [--limit 25]  # 0-token Accessibility XML discovery of interactive widgets
hc state list | add | remove | clear       # register BottomSheet / Dialog / inline UI states
hc nav list | add | remove | clear | run   # 0-token return-to-screen steps (hook or zero-code adb replay)
hc reload [--restart] [--reload-method flutter-run|dds|manual] [--vm-service-uri <URI>] [--emu|--device]  # recompile + Hot Reload + return to screen/tab
hc start --screen "<screen>" --criteria "a,b,c" --themes light,dark   # first time only (auto-scrolls long screens)
hc start --scroll 0                        # disable auto-scroll (capture top viewport only)
hc start --scroll N [--stitch]             # force up to N exact 0px-overlap pages (+ optional stitched preview)
hc start --resume --scroll [N]             # continue scrolling from last saved position
hc start --strict-delta | --all-states     # override default delta filter (changed states + base screen context)
hc start --api gemini                      # optional automated vision API (user-chosen; uses GEMINI_API_KEY)
hc start --reviewer-mode api               # same, but the provider is inferred from the key that is set
hc start --golden-from test/goldens        # stage golden/widget-test images into shots/<label>/<theme>/ and judge them
hc start --golden                          # judge images you already staged in shots/<label>/<theme>/
hc start --label final                     # optional final score, reusing the last kept captures
hc finish 0 <reply-file>                   # the baseline score (the only per-round score)
hc finish <round> --compare <reply-file>   # the blind A/B verdict -> keep or revert
hc finish <round> --skeptic <reply-file>   # contested round: one skeptic follow-up, then keep or revert
hc settle "<decision>"                     # record a settled design decision so reviewer stops flagging it
hc next | hc status | hc logs
hc html [round] [--summary] [--embed] [--open]  # Slider + Hold + 2-Color Diff report (auto-summarizes 0 vs final at end)
```

Use `hc logs` before reporting a round: it lists each round's state, the blind pick, the named regressions, and
every finding that is still open. Use `hc html` at the end of a climb to generate `review-summary.html` comparing
the baseline (`round 0`) against the final kept build with the full progression timeline and multi-state gallery;
pass `hc html <round>` to inspect a single round. `--embed` makes one shareable file, `--open` opens it.

Without the wrapper:

```sh
H="python3 <skill-dir>/scripts/hillclimb.py"; run=".hillclimb/<screen>"

# first time only: pass the screen and the agreed criteria, they are remembered after this
$H start "$run" --screen "<screen>" --criteria "clarity,layout,spacing"

# after each design change: capture + prompt again
$H start "$run"
```

Every `start` ends with **one** thing for the user: open a new chat with the listed images, paste the prompt
file, save the reply, then run the single `finish` line it printed. The script advances itself: `start` writes
the round's one brief (a score at the baseline, a blind comparison otherwise), and `finish --compare` prints
keep or revert.

```sh
$H finish "$run" 0 reply-0.txt        # baseline score -> prints the next command
$H finish "$run" 1 --compare reply-1c.txt   # -> PASS (keep) or FAIL (revert)
$H next "$run"                        # stuck? prints the one command that comes next
$H status "$run"                      # where the climb stands
```

Do not ask the user to choose criteria keys per round, edit JSON, or assemble paths. The only questions
they answer are the ones at setup, and the only manual step per pass is carrying the reply back.

Optional automation:
- `--api gemini|openai|openrouter` dispatches the brief to a vision API (keys from `GEMINI_API_KEY` / `OPENAI_API_KEY` / `OPENROUTER_API_KEY`) and saves the reply itself. `--reviewer-mode api` does the same without naming a provider: it uses whichever key is set, and stops with a clear message when none is. The judge must not share the builder's model family: set `HILLCLIMB_ORCHESTRATOR` (e.g. `gemini`, `codex`, `claude-code`) and the script refuses a judge from the same family.
- `--reviewer-mode subagent --subagent-model <model>` (e.g. `pro` vs `flash`) prints a machine-friendly `SUBAGENT REVIEWER DISPATCH` block instead of pausing for clipboard paste. When active, the orchestrator MUST launch a **fresh, isolated read-only subagent per pass** (`invoke_subagent` with `TypeName: "research"` and `Model: <subagent_model>`), giving it **ONLY** the prompt text from `prompt_file` and the resized image paths (`images_dir` or `folder_A` + `folder_B`) — never code, diffs, round numbers, or hints — save its JSON reply to `save_reply_to`, run `hc finish`, apply edits, run `hc reload` (which triggers 0-token Hot Reload + `hc nav run`), and loop automatically until budget or stop condition.

**Keep** only if the reviewer picked the new capture in the blind comparison **and** named no regression in it.
A regression in the new capture is a hard block regardless of the pick. `same` counts as revert, a tie counts as revert.
**Revert** otherwise, never patch a losing change forward.
If separable fixes survive, recapture and judge them once as `<n>r`; if attribution is unclear, revert the round.

To minimize vision tokens without losing theme context when multiple states are configured, `start` / `brief`
automatically stages only the captures that changed relative to the kept round **plus** the base `screen.png`
of any theme where a secondary state changed (so the judge can verify overall theme consistency). Pass
`--strict-delta` for strictly changed images only, or `--all-states` to upload every state.

The blind comparison alternates sides so position cannot carry a preference: odd rounds stage the new capture
as `A` and the kept one as `B`; even rounds do the reverse. The reviewer is never told which is newer. `hc logs`
warns when the last three decided rounds all picked the same folder — a likely position bias in the reviewer.

A contested comparison — the pick is `same`, or the new capture is picked with exactly one named regression in it —
gets one skeptic pass on the same images. The skeptic only confirms or retracts breakage; it never picks a winner.

Capture rules that the script cannot check for you: same device type as the kept round, same content, no
private data, no clock or version clue that gives away which capture is newer, and inspect every image before
spending a reviewer pass. The script refuses a round whose captures are identical to the kept round (`PHANTOM`).
Read [references/capture.md](references/capture.md) when a platform needs a
different command, and [references/troubleshooting.md](references/troubleshooting.md) when a reply is refused.

## Stop, pause, finish

**Stop early** when a round's blind pick is `same` and the skeptic names nothing concrete: the judge is saying there is nothing meaningful left to improve.

**Stop** when the budget is spent (4 rounds by default). Run the optional final score (`hc start --label final`, then `hc finish final <reply-file>`), report what remains, and ask before extending.

**Pause after two consecutive rounds with nothing kept**, even if told to continue automatically. One reviewer holds one repeated opinion; two losses is that opinion settling. Say what you would try differently and wait.

Judge calls per climb: one baseline score, one blind comparison per round, a few skeptic passes only on contested rounds, and one optional final score — at most six plus skeptics for a four-round climb.

Before reporting, run the behavior pass in [references/behavior-pass.md](references/behavior-pass.md): keyboard and focus, 320pt width, font scale 1.3, RTL, long strings, sheet and dialog placement. A still image cannot show any of those.

Report in [references/reporting.md](references/reporting.md) format: the reviewer's sentence first, the score table, the blind pick, the named regressions, what changed, what stays open. Name the reviewer and the device used.

## Rules that do not change

- You never write, guess, average or "sanity-check" a score.
- One reviewer identity for the climb; a different model or window means a fresh directory and a new baseline.
- Run lint (free) before every capture; fix in-scope findings first; the judge only sees what remains.
- The reviewer sees images and the brief only: no code, no diff, no round number, no hint.
- Evidence folders are immutable per round; never overwrite `shots/<label>/`.
- Flutter-specific defaults unless the user says otherwise: Material 3, respect `MediaQuery.textScalerOf`, test at 320dp wide, dark theme is a first-class state not an afterthought.

## Files

| File | Holds |
| --- | --- |
| `scripts/hillclimb.py` | plan, discover, state, capture (auto-scroll + exact 0px overlap), prompt, tally, blind compare, lint, diff. Standard library only; Pillow is required for exact 0px-overlap scroll capture and optional everywhere else. |
| `assets/score.md` | The scoring prompt, used only for the baseline and the optional final. |
| `assets/compare.md` | The blind A/B prompt. |
| `assets/skeptic.md` | The skeptical follow-up prompt for a contested round. |
| `references/capture.md` | Flutter capture per platform: adb, iOS simulator, Flutter tests, golden tests, and the exact staging path `--golden` reads. |
| `references/behavior-pass.md` | What screenshots cannot show. |
| `references/reporting.md` | Report shapes. |
| `references/unscored.md` | The no-reviewer route: a concrete Flutter design checklist. |
