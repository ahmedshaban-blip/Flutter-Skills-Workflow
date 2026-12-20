---
name: web-hillclimb
description: Improve one browser-rendered web page or UI flow in reversible rounds using Playwright screenshots, independent visual reviews, interactive DOM-state capture, free design lint, blind A/B comparison, and an HTML report. Works with vanilla HTML/CSS/JavaScript, React, Next.js, and other browser-based stacks. Use for visual/responsive UI iteration, not backend work or ordinary refactors.
---

# Web UI hillclimb

Use the same evidence-first, reversible hillclimb as `flutter-hillclimb`, adapted to browser pages. The framework does not matter: vanilla HTML/CSS/JS, React, Next.js (`app/` or `pages/`), Vue, Svelte, Astro, and Angular are supported.

1. Capture a stable browser page and the agreed interactive states at fixed viewports, themes, and locale.
2. A **separate reviewer** sees only screenshots and the review prompt. It scores the baseline once, then makes one blind A/B comparison after each design change.
3. The local script checks the response, enforces the regression gate, and decides `keep` or `revert`. The builder does not score its own work.
4. Keep only a passing change. Revert a losing change; never patch a loss forward.

## Setup — agree once before editing

Ask for these together, then freeze them for the climb:

- Page, stable URL/route, target users, complaint in the user's words, exclusions, and important states (default, empty, loading, error, long content, RTL if applicable, plus dialogs/menus/drawers/tabs).
- Framework and existing dev command, so the right source files are changed without restructuring the app.
- Fixed viewports. Defaults are desktop `1440×900` and mobile `390×844`; tablet `768×1024` is optional.
- Theme behavior (`prefers-color-scheme: light/dark`) and browser locale(s) (for example `--locale ar-EG`, or `--locales en-US,ar-EG` to capture both in each round). Use deterministic URL, fixture data, or storage state for custom in-app toggles.
- One reviewer identity/window for the whole climb. Choose a reviewer mode: `manual` (default, fresh external chat), `api` (user-chosen vision provider), or `subagent` (fresh isolated reviewer subagent). Use `--reviewer-mode api --api gemini|openai|openrouter` for API mode; the provider is remembered for that run. The script refuses a configured API judge from the orchestrator's own model family. For subagent mode, choose `--subagent-model` (for example `pro` or `flash`); each pass must use a fresh, read-only subagent that receives only the prompt and screenshots.
- Three to five criteria, each with a concrete meaning of success, and a budget (4 rounds by default).

Do not show the reviewer source code, diffs, round number, or hints about which image is newer. Do not use production/private data in captures.

## Requirements and first run

Run the web project's existing dev server yourself and keep it running; this skill does not start or modify the framework's server. Run commands from the **web project root**, where Playwright is installed, so Node can resolve the package.

```sh
npm install -D playwright
npx playwright install chromium

hc start --url "http://localhost:3000" --screen "Home" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark
```

Use the actual local URL/port (Vite commonly uses `5173`; Next.js commonly uses `3000`). Python 3.9+ and Node.js 18+ are required. Pillow is optional and recommended for image resizing and directional diffs. Add `.web-hillclimb/` to the project's `.gitignore`.

Choose a different reviewer mode on the first run when wanted:

```sh
# Automated external vision provider (remembered for subsequent rounds)
hc start --url "http://localhost:3000" --screen "Home" --criteria "visual-hierarchy,responsive-layout,readability" --reviewer-mode api --api openai

# Fresh isolated reviewer subagent for every pass
hc start --url "http://localhost:3000" --screen "Home" --criteria "visual-hierarchy,responsive-layout,readability" --reviewer-mode subagent --subagent-model pro
```

For subagent mode, follow the printed `SUBAGENT REVIEWER DISPATCH` block: launch a fresh read-only reviewer for that pass, supply only its prompt file and listed upload images, save its reply to `save_reply_to`, then run the printed `hc finish` command. Do not reuse a reviewer conversation between rounds.

The zero-token design lint scans the project root by default, including vanilla entry files and Next.js `app/`/`pages/`; dependencies and generated output are excluded. Override with `--lint-path` or `hc lint --path` when needed. It is heuristic, not a substitute for visual or accessibility testing.

## Discover and register interactive states (0 tokens)

Before the baseline, inspect controls that open a modal, dialog, drawer, dropdown/popover, or tab:

```sh
hc discover --url "http://localhost:3000/dashboard" --viewport desktop
hc state add "filter-modal" --pick 2 --reset escape
hc state add "mobile-menu" --pick 1 --viewports mobile --reset escape
hc state add "details-panel" --text "Show details" --reset click_again
# Nested menus/dialogs or a synthetic multi-step form:
hc state add "profile-edit" --text "Continue" --pre-click testid:account-menu --pre-click "text:Edit profile" --fill "input[name=email]=>demo@example.test" --reset escape
hc state list
```

Prefer stable `data-testid`, `id`, or CSS selectors if visible text can vary by locale. Use repeatable `--pre-click` for nested menus/dialogs and `--fill CSS=>TEST_VALUE` for multi-step form states; use synthetic fixture data only (password inputs are refused), never real credentials or customer data. State actions are replayed for every agreed viewport/theme. Verify the trigger opens only the intended state and that its reset safely returns to the base page. Never automate a destructive confirmation, payment, logout, or submission action; register only a safe trigger that opens a dismissible confirmation, and dismiss it without activating the destructive control.

## The loop

```sh
hc start                         # baseline: capture + prompt + one full score
hc finish 0 --clip               # record baseline reviewer response

# Make one focused design change in the existing stack, then:
hc start                         # capture + blind A/B prompt (round 1+)
hc finish 1 --compare --clip     # keep/revert gate

hc start --label final           # optional final score, reuses last kept captures
hc finish final --clip
hc html --open                    # interactive report, timeline, and image comparison
```

`hc start` captures with Playwright Chromium. `hc start --manual` is only for pre-captured evidence placed under `shots/<label>/`. Inspect every screenshot and `manifest.json` before sending anything to a reviewer: reject blank/loading pages, the wrong route/theme/viewport, broken layout, or an unopened state. Original evidence is kept under `shots/<label>/`; downscaled upload copies go under `upload/<label>/`. Never overwrite an earlier label or edit original captures.

Web replaces Flutter's explicit reload/navigation hooks with a deterministic browser cycle: each `hc start` launches a fresh Chromium context and navigates to the configured URL, then replays registered state actions. That restores the route/base page automatically without app-specific hooks. Keep the dev server running; let its HMR finish after edits before the next capture. Keep route, content, viewport, theme, locale, browser engine, and state identical across rounds. For pages that need domain data or an authenticated state, use a safe deterministic local fixture/route and never pass secrets to the reviewer.

## Decision rule — do not relax

- Keep **only** when the reviewer chooses the new capture in the blind comparison **and** reports no regression in it. `same`, ties, choosing the kept version, or a named regression in the new version means revert.
- Blind sides alternate automatically (odd rounds: new is `A`; even rounds: new is `B`). The script warns about possible position bias after three consecutive identical folder picks.
- A contested outcome (`same`, or new selected with exactly one named regression) gets one skeptic pass on the same evidence. The skeptic can confirm or retract the regression; it does not pick a winner. `same` with no concrete difference remains a revert.
- Identical screenshots are blocked as a phantom round. By default, only changed captures plus their base viewport/theme context are staged to reduce review cost; use `--strict-delta` or `--all-states` to override.
- Pause after **two consecutive rounds with no change kept**, even if asked to continue automatically. Explain what you would try differently and wait. Stop at the agreed budget; ask before extending it.

A clean baseline score is not a reason to invent a change. Keep criteria frozen and focus on one meaningful, reversible improvement per round.

## Before reporting

Run the behavior pass in [references/behavior-pass.md](references/behavior-pass.md): keyboard-only operation and visible focus, zoom/reflow, responsive breakpoints, reduced motion, RTL and long strings where supported, loading/error/empty states, and changed interactions. Screenshots alone cannot prove behavior or accessibility.

Use [references/reporting.md](references/reporting.md). Report the reviewer’s sentence first, then the score table, blind pick, named regressions, what changed, what remains, and the reviewer identity. Run `hc logs` and `hc html --open` for the round history and final comparison.

## Commands and files

| Item | Purpose |
|---|---|
| `hc discover` / `hc state` | Inspect the DOM and register safe repeatable interactive states. |
| `hc lint` / `hc preflight` | Free heuristic checks before visual review. |
| `hc start` / `hc finish` | Capture, prepare reviewer prompts, store replies, and apply the decision gate. |
| `hc next` / `hc status` / `hc logs` | Resume the next step and review round history. |
| `hc html` | Interactive baseline/final comparison and round timeline. |
| `scripts/hillclimb.py` | Playwright capture, validation, blind mapping, scoring, regression gate, and report generation. |
| `assets/score.md`, `assets/compare.md`, `assets/skeptic.md` | Reviewer prompts. |
| `references/capture.md` | Browser setup, viewport/theme/locale consistency, evidence handling. |
| `references/behavior-pass.md`, `references/reporting.md` | Non-visual checks and final report format. |
| `references/troubleshooting.md`, `references/unscored.md` | Recovery steps and manual review fallback. |
