---
name: web-hillclimb
description: Improve one web page or UI flow in reversible rounds using Playwright screenshots, independent screenshot reviews, noise measurement, and blind A/B comparison. Works across HTML/CSS/JS, React, Next.js, Vue, Svelte, and other browser-served frontend stacks. Use for visual and responsive UI iteration, not ordinary backend work or code refactors.
---

# Web UI hillclimb

A framework-agnostic loop. The app runs in the user's project; Playwright opens its URL and captures fixed browser viewports. A separate review chat sees only screenshots and a brief. The local Python script validates replies, measures reviewer noise, randomizes A/B identity, and decides keep or revert. The agent builds; it never invents a score.

## Setup (ask once, then work)

Before changing files, establish together:
- The URL/route, page and state to review, exclusions, user complaint, expected content, languages/locales, and whether authentication is needed.
- Target browsers/viewports. Defaults are Chromium desktop (1440×900) and mobile (390×844); tablet is available. Keep these fixed through the climb.
- Theme behavior: CSS `prefers-color-scheme` or an in-app toggle. Screenshots emulate light/dark media preference; custom toggles may require a stable URL/storage state.
- Reviewer identity/window, 3–5 criteria with concrete success definitions, and a budget (4 rounds by default).

The review chat must be fresh for every pass, receive images and prompt only, and not receive source, diff, round number, or hints. Confirm the capture contains no private or production data.

## Requirements

Run the site's existing dev server yourself. In the web project install Playwright and Chromium once:

```sh
npm install -D playwright
npx playwright install chromium
```

The capture tool resolves `playwright` from the current project directory. Python 3.9+ and Node.js 18+ are required. Pillow is optional.

## First run

From the web project root:

```sh
python3 <skill-dir>/scripts/hillclimb.py start .web-hillclimb/<page> \
  --url "http://localhost:3000/path" --screen "<page>" \
  --criteria "visual-hierarchy,responsive-layout,readability" \
  --viewports desktop,mobile --themes light,dark
```

`start` captures Playwright screenshots, creates resized upload copies, writes the prompt, and prints one next action. For pages needing an explicit readiness signal, add `--wait-selector "main"`. `--full-page` captures the full document; use viewport captures by default for comparable responsive layouts.

After the first run, the config remembers URL, criteria, theme and viewports:

```sh
python3 <skill-dir>/scripts/hillclimb.py start .web-hillclimb/<page>
```

Save the reviewer's whole reply and run the printed `finish` command. A valid scoring pass creates the blind comparison prompt; after the comparison reply, `finish ... --compare` prints keep/revert. Use `next`, `status` and `logs` rather than guessing the next step.

## Decision rule

Keep only if the blind reviewer prefers the candidate and no criterion drops by more than measured baseline noise. `same` and ties revert. Fast mode skips the score guard and should be limited to tiny, low-risk changes. Stop after two consecutive losses; do not patch a losing design forward.

Before final reporting, manually test keyboard/focus, zoom, responsive breakpoints, reduced motion, loading/error/empty states, navigation and any changed interactions. Screenshots cannot prove behavior or accessibility.

## Capture invariants

Same URL, route, content, browser, viewport sizes, fonts, locale, theme and application state on every round. Wait for animations/data to settle. Avoid clocks, random content, banners, toasts and private data. Inspect screenshots before sending them. Playwright's `prefers-color-scheme` does not force an application's custom theme toggle.

## Files

- `scripts/hillclimb.py`: Playwright capture, prompt generation, validation, noise, blind compare, logs and HTML report.
- `assets/score.md`, `assets/compare.md`: reviewer prompts.
- `references/capture.md`: setup and reliable capture guidance.
- `references/behavior-pass.md`: checks screenshots cannot establish.
- `references/reporting.md`: report format.
- `references/troubleshooting.md`: setup and capture issues.
- `references/unscored.md`: manual checklist if no image-capable reviewer is available.
