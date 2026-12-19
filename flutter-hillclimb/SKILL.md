---
name: flutter-hillclimb
description: Improve one Flutter screen in reversible rounds, using screenshots judged by a separate chat session and tallied by a small local script. Use when the user wants to improve or polish a Flutter screen's design with screenshot-based reviews, compare before/after captures, or run a design hillclimb on a mobile app. Do not use for ordinary code refactors or backend work.
---

# Flutter UI hillclimb

A small loop, no council, no delegation, no extra model accounts:

1. You capture the screen (automatically scrolling full scrollable pages with exact 0px overlap, plus any configured BottomSheets, Dialogs, or inline interactive states) from the emulator or a real phone.
2. A **separate chat session** — the user's other model window — sees only the images plus a brief: it scores the screen once at the baseline and, in each later round, makes one blind before/after comparison.
3. The local script `scripts/hillclimb.py` tallies the reply, compares before/after blindly, gates on named regressions, and prints keep or revert.
4. You keep the change or revert the commits. Never patch a losing change forward.

You do the building. You never produce a score.

## Setup (ask once, then work)

Ask for these together and wait for the answers before capturing or editing:

- The screen and the route that opens it. Exclusions. The complaint in the user's own words. Languages and target sizes. Which states matter (empty, loading, error, long text, RTL if the app ships Arabic, plus any BottomSheets, Dialogs, or expandable widgets inside the screen).
- **Reviewer**: which model and window will judge. Emphasise: a fresh chat per pass, images only, no repository link, no mention of what changed.
- **Criteria**: propose 3–5 for this screen, each with a one-line meaning of success. Get agreement. Frozen for the whole climb.
- **Budget**: 4 rounds by default.

Then:

```sh
run=".hillclimb/<screen>"
python3 <skill-dir>/scripts/hillclimb.py plan "$run" --screen "<screen>" --criteria "clarity,layout,spacing" --rounds 4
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

**Transient / auto-navigating screens (e.g. `SplashScreen`):** `hc preflight` flags timed navigation with `[transient-screen]`. Guard the navigation with a compile-time define that compiles out in release builds:
```dart
if (const bool.fromEnvironment('HILLCLIMB_HOLD')) return;
```
Then run with `flutter run --dart-define=HILLCLIMB_HOLD=true` during the climb so the screen stays frozen for clean capture with zero manual code edits or reverts.

**In-app theme & locale switching (0 tokens, works on any Flutter app):** `hc start` automatically looks for debug-only Dart VM Service extensions:
- `ext.hillclimb.setTheme` (`mode`: `light` | `dark` | `system`) — switches themes inside the running app on any screen (even Login or Splash).
- `ext.hillclimb.setLocale` (`code`: e.g. `en` | `ar`) — activated when `--locales en,ar` is passed to `plan`/`start`/`shots`, capturing LTR + RTL automatically in the same run (silently falls back to the current locale if not registered).

When `hc preflight` flags `[missing-theme-hook]` or `hc start` warns that `dark` matched `light`, **offer to add the hook automatically** following these strict non-destructive rules:
1. **Never overwrite or remove** any existing `kDebugMode` blocks, `registerExtension(...)` calls, or debug setup in the project — always append additively.
2. Create a dedicated standalone helper file (e.g. `lib/app/hillclimb_debug_extensions.dart`) guarded by `if (!kDebugMode) return;` and a `bool _registered = false;` idempotency guard (so Hot Reload never throws an already-registered error).
3. Wire both `ext.hillclimb.setTheme` and (if the app is localized) `ext.hillclimb.setLocale` to the repo's existing state manager (`Cubit`/`Bloc`, `Riverpod`, `Provider`/`ChangeNotifier`, `ValueNotifier`, or `GetX`) via a single additive call next to `MaterialApp`.
```dart
if (kDebugMode) {
  developer.registerExtension('ext.hillclimb.setTheme', (_, params) async {
    onThemeMode(params['mode'] ?? 'light');
    return developer.ServiceExtensionResponse.result('{"ok":true}');
  });
  developer.registerExtension('ext.hillclimb.setLocale', (_, params) async {
    onLocale(params['code'] ?? 'en');
    return developer.ServiceExtensionResponse.result('{"ok":true}');
  });
}
```
If the extension is not registered in the project, `hc start` silently falls back to Android `cmd uimode night yes/no`. If the app also ignores system `uimode` and `dark` is >98.5% identical to `light` (ignoring OS status/nav bars and edge handles), the duplicate `dark` capture is dropped automatically so reviewer vision tokens are not wasted (pass `--keep-duplicate-dark` to retain).

**Interactive state safety:** Before registering a button whose label suggests a mutating or destructive action (e.g. `Delete`, `Logout`, `Submit`), confirm with the user whether it opens a safe confirmation dialog first. If it does, register it with `--reset back` or `--reset "tap:Cancel"` — never automate tapping the destructive confirm action.

Add `.hillclimb/` to `.gitignore`.

Before the first capture, send the reviewer **one** image and ask what it shows. If it cannot describe it, review is impossible: stop and offer the unscored route ([references/unscored.md](references/unscored.md)).

## The loop is three commands, and only one of them needs the user

Run the script; do not hand-build folders or copy files around. `start` plans (first time only), captures
(with `--scroll auto` by default: automatically detects vertical `scrollable="true"` Flutter containers, locks
their exact `bounds`, and slices seamless 0px-overlap pages up to 5 extra viewports), writes the prompt, and
prints the single command that comes next.

Preferred: the `hc` wrapper in the skill folder, which knows the python path and the run dir (`hc` on macOS/Linux, `hc.cmd` on Windows).

```sh
hc preflight lib/features/<screen>/        # 0-token static Flutter UI check before capturing
hc lint [--path lib] [--strict]            # 0-token design lint; reports before the judge sees anything
hc discover [--emu|--device] [--limit 25]  # 0-token Accessibility XML discovery of interactive widgets
hc state list | add | remove | clear       # register BottomSheet / Dialog / inline UI states
hc start --screen "<screen>" --criteria "a,b,c" --themes light,dark   # first time only (auto-scrolls long screens)
hc start --scroll 0                        # disable auto-scroll (capture top viewport only)
hc start --scroll N [--stitch]             # force up to N exact 0px-overlap pages (+ optional stitched preview)
hc start --resume --scroll [N]             # continue scrolling from last saved position
hc start --strict-delta | --all-states     # override default delta filter (changed states + base screen context)
hc start --api gemini                      # optional automated vision API (user-chosen; uses GEMINI_API_KEY)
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

Optional automation: `--api gemini|openai|openrouter` dispatches the brief to a vision API (keys from
`GEMINI_API_KEY` / `OPENAI_API_KEY` / `OPENROUTER_API_KEY`) and saves the reply itself. The brief is
still the script's, and the reply still passes the same tally and validation — nothing the orchestrator
writes reaches the judge. The judge must not share the builder's model family: set `HILLCLIMB_ORCHESTRATOR`
(e.g. `gemini`, `codex`, `claude-code`) and the script refuses a judge from the same family.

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
| `scripts/hillclimb.py` | plan, discover, state, capture (auto-scroll + exact 0px overlap), prompt, tally, blind compare, lint, diff. Standard library only (+ optional Pillow). |
| `assets/score.md` | The scoring prompt, used only for the baseline and the optional final. |
| `assets/compare.md` | The blind A/B prompt. |
| `assets/skeptic.md` | The skeptical follow-up prompt for a contested round. |
| `references/capture.md` | Flutter capture per platform: adb, iOS simulator, Flutter tests, golden tests. |
| `references/behavior-pass.md` | What screenshots cannot show. |
| `references/reporting.md` | Report shapes. |
| `references/unscored.md` | The no-reviewer route: a concrete Flutter design checklist. |
