---
name: web-hillclimb
description: Improve one web page or UI flow in reversible rounds using Playwright Chromium screenshots, independent screenshot reviews, interactive DOM state capture (modals, drawers, dropdowns, tabs), 0-token design lint, and blind A/B comparison. Works across React, Next.js, Vue, Svelte, Astro, Angular, and vanilla HTML/CSS/JS. Use for visual and responsive UI iteration, not ordinary backend work or code refactors.
---

# Web UI hillclimb

A framework-agnostic loop for any browser-served frontend stack (React.js, Next.js, Vue, Svelte, Astro, Angular, HTML/CSS/JS):

1. You capture the page (plus any configured Modals, Dialogs, Drawers, Dropdowns, or Tabs) across fixed viewports and themes using Playwright Chromium.
2. A **separate chat session** — the user's other model window — sees only the images plus a brief: it scores the page once at the baseline (`round 0`) and, in each later round, makes one blind before/after comparison.
3. The local script `scripts/hillclimb.py` runs 0-token design lint, blocks phantom rounds, tallies the reply, gates on named regressions (with a skeptic pass on contested rounds), and prints keep or revert.
4. You keep the change or revert the commits. Never patch a losing change forward.

You do the building. You never produce a score.

## Setup (ask once, then work)

Before changing files, establish together:
- The URL/route, page and states to review (empty, loading, error, RTL if supported, plus any Modals, Drawers, Dropdowns, or Tabs inside the page), exclusions, and the user's complaint.
- Target viewports: defaults are Chromium `desktop` (1440×900) and `mobile` (390×844); `tablet` (768×1024) is available. Keep these fixed through the climb.
- Theme behavior: CSS `prefers-color-scheme` (`light,dark`). Custom in-app toggles may need a deterministic route/storage state.
- Capture language/locale (`--locale en-US`, `--locale ar-EG`); the browser context and `manifest.json` record it per capture.
- Reviewer identity/window, 3–5 criteria with concrete success definitions, and a budget (4 rounds by default).

The review chat must be fresh for every pass, receive images and prompt only, and never receive source code, diffs, round numbers, or hints. Confirm captures contain no private or production data.

## Requirements

Run the site's existing dev server yourself (`npm run dev`, `next dev`, `vite`, etc.). In the web project install Playwright and Chromium once:

```sh
npm install -D playwright
npx playwright install chromium
```

Python 3.9+ and Node.js 18+ are required. Pillow is optional (recommended for downscaling, 2-color diff heatmaps, and percent-changed calculation). Add `.web-hillclimb/` to `.gitignore`.

## Discovering & registering interactive states (0 tokens)

If the page contains interactive controls (buttons opening a Modal, Dialog, Drawer, Dropdown, Popover, or Tab), discover and register them at 0 tokens before the baseline capture:

```sh
hc discover --url "http://localhost:3000/dashboard" --viewport desktop
hc state add "filter-modal" --pick 2 --reset escape
hc state add "mobile-drawer" --pick 1 --viewports mobile --reset escape
hc state add "details-panel" --text "Show details" --reset click_again
```

**Interactive state safety:** Before registering a button whose label suggests a mutating or destructive action (e.g. `Delete`, `Logout`, `Submit`), confirm with the user whether it opens a safe confirmation dialog first. If it does, register it with `--reset escape` or `--reset "click:[data-testid='cancel']"` — never automate clicking the destructive confirm action.

## The loop

Preferred: the `hc` wrapper (`hc` on macOS/Linux, `hc.cmd` on Windows):

```sh
hc lint [--path src] [--strict]                    # 0-token web design lint; writes lint.json
hc discover [--url URL] [--limit 25]               # 0-token Playwright DOM discovery
hc state list | add | remove | clear               # manage interactive UI states
hc start --url "http://localhost:3000" --screen "Home" --criteria "visual-hierarchy,responsive-layout,readability" --viewports desktop,mobile --themes light,dark
hc start                                           # capture + delta filter + prompt + clipboard
hc start --strict-delta | --all-states             # override default delta filter (changed states + base viewport context)
hc start --api openai                              # optional user-chosen vision API (refuses same model family)
hc start --label final                             # optional final score reusing last kept captures
hc finish 0 --clip                                 # baseline score (the only per-round score)
hc finish <round> --compare --clip                 # blind A/B verdict -> keep or revert
hc finish <round> --skeptic <reply-file>           # contested round: skeptic follow-up -> keep or revert
hc settle "<decision>"                             # record a settled design decision
hc next | hc status | hc logs
hc html [round] [--summary] [--embed] [--open]     # Slider + Hold + 2-Color Diff report (auto-summarizes 0 vs final at end)
```

**Inspect every capture before it reaches the reviewer.** After `hc start` / `hc shots`, open each PNG and reject blank pages, loading spinners, broken layouts, or the wrong interactive state; recapture failures into the same label so paths stay identical across rounds. Captures are smart-settled first: pre-scroll to trigger lazy/scroll content, network+fonts idle, and animations fast-forwarded to their end state — but still verify visually. Every capture writes a neutral `manifest.json` (state, language, theme, viewport, capture settings) next to the images. Originals are immutable evidence under `shots/<label>/`; only resized staging copies live under `upload/<label>/`. Never send private data or version clues.

## Decision rule

- **Keep** only if the reviewer picked the new capture in the blind comparison **and** named no regression in it. A named regression in the new capture is a hard block. `same` and ties revert.
- Blind comparison alternates sides per round (odd rounds: `A=new, B=kept`; even rounds: `A=kept, B=new`). `hc logs` warns on possible position bias after 3 consecutive identical folder picks.
- A contested round (`same`, or new picked with exactly 1 named regression) gets one **skeptic** pass on the same images (`hc finish <round> --skeptic`).
- To save vision tokens without losing theme context, `start` / `brief` on rounds `>= 1` automatically stages only changed captures **plus** the base `<theme>/<viewport>.png` for any changed state (use `--strict-delta` or `--all-states` to override).
- Stop early on `clean same`, pause after **two consecutive losses**, or stop at budget and run optional `--label final`.

Optional automation: `--api gemini|openai|openrouter` dispatches the brief to a vision API (`GEMINI_API_KEY` / `OPENAI_API_KEY` / `OPENROUTER_API_KEY`). Set `HILLCLIMB_ORCHESTRATOR` (e.g. `gemini`, `codex`, `claude-code`) and the script refuses a judge from the same model family.

Before final reporting, manually test keyboard/focus, 200% zoom, responsive breakpoints, `prefers-reduced-motion`, loading/error/empty states, and changed interactions ([references/behavior-pass.md](references/behavior-pass.md)).

## Files

| File | Holds |
| --- | --- |
| `scripts/hillclimb.py` | plan, discover, state, Playwright capture, lint, prompt, tally, blind compare, skeptic, diff, HTML comparator. |
| `assets/score.md` | Baseline & optional final scoring prompt. |
| `assets/compare.md` | Evidence-first blind A/B prompt (`regressions` before `better`). |
| `assets/skeptic.md` | Skeptic follow-up prompt for contested rounds. |
| `references/capture.md` | Playwright setup, viewports, themes, interactive states, manifest, and evidence-folder rules. |
| `references/behavior-pass.md` | Checks screenshots cannot prove. |
| `references/reporting.md` | Report shapes. |
| `references/troubleshooting.md` | Setup, capture, and PENDING reply fixes. |
| `references/unscored.md` | Manual checklist if no image-capable reviewer is available. |
