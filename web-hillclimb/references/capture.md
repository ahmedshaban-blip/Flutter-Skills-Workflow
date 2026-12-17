# Capture a web page reliably

The app must be running and reachable at a stable URL. The script does not start the framework's dev server. Install Playwright in the web project once:

```sh
npm install -D playwright
npx playwright install chromium
```

Then, from the project root, start the capture:

```sh
hc start --url "http://localhost:3000/" \
  --screen "Home" --criteria "hierarchy,responsive,readability" \
  --viewports desktop,mobile --themes light,dark
```

Use the actual URL and port from your dev server (e.g. Vite `5173`, Next.js `3000`, Astro `4321`). Keep the server running during capture.

## Discovering & capturing interactive states (Modals, Drawers, Dropdowns, Tabs)

When a page has interactive triggers, discover them via Playwright DOM inspection (0 tokens) before the baseline capture:

```sh
hc discover --url "http://localhost:3000/" --viewport desktop
hc state add "filter-modal" --pick 1 --reset escape
hc state add "mobile-nav" --pick 2 --viewports mobile --reset escape
hc state add "faq-item" --text "How does billing work?" --reset click_again
hc state list
```

Priority selector resolution: `data-testid` / `data-test` / `data-cy` -> `id` -> `aria-label` / visible text -> normalized viewport coordinates `rel`.

During blind comparison rounds (`Rounds >= 1`), `hc start` automatically stages only the captures that changed relative to the kept round **plus** the base `<theme>/<viewport>.png` so the judge keeps full theme/typography context (pass `--strict-delta` for changed images only, or `--all-states` for all images).

## Viewports and themes

| Name | CSS pixel size |
|---|---:|
| `desktop` | 1440 × 900 |
| `tablet` | 768 × 1024 |
| `mobile` | 390 × 844 |

The browser emulates `prefers-color-scheme` for `light`/`dark`. For custom in-app theme toggles, arrange a deterministic URL/storage state.

By default, screenshots capture the viewport. Use `--full-page` for the full scrollable document, and `--wait-selector "main"` for delayed routes.

## Repeatability

- Same URL/route, browser engine, viewport dimensions, locale, content, theme, and state in every round.
- Use deterministic fixture data; avoid live production data, rotating banners, clocks, and transient toasts.
- Never send secrets or private customer data to a reviewer.
- Original shots stay untouched under `shots/<label>/`; resized copies live under `upload/<label>/`.

## Smart settle (animations, lazy content, fonts)

`hc shots` / `hc start` never capture after a fixed sleep alone. For every capture the script:

1. Waits the configured settle time (`settleMs`, default 900ms) for the base page, `wait_ms` (default 500ms) after opening an interactive state.
2. On base captures only, scrolls down the page in steps and back to the top first, so scroll-triggered animations and lazy-loaded content appear.
3. Waits for network idle (capped at 4s) and `document.fonts.ready`.
4. Fast-forwards every animation/transition to its end state (`finish()`), so entrance animations (e.g. `opacity: 0` intros) render their final visible frame; infinite animations (spinners, marquees) cannot finish and are canceled to their initial frame.

Known limit: scroll-linked animations (progress bars tied to scroll position) reset when canceled; if one matters to your review, note it in the brief for the reviewer.

## Inspect, manifest, and evidence folders

After every capture, before any image reaches the reviewer:

1. **Inspect every screenshot.** Reject and recapture (same label, same paths) when you find: a blank or half-loaded page, a spinner or skeleton still visible, broken layout, wrong viewport/theme, or an interactive state that did not open (or opened the wrong one).
2. **Read `shots/<label>/manifest.json`.** It is neutral evidence metadata: label, timestamp, url, themes, viewports, states, language, capture engine, full-page flag, and one entry per image (`file`, `theme`, `viewport`, `state`, `width`, `height`). Confirm it matches what you agreed to capture.
3. **Keep evidence folders immutable and path-matched.** Every round uses the same `<theme>/<viewport>.png` layout, so rounds compare like-for-like. Never edit or delete a captured original; stage uploads into `upload/<label>/` instead. Strip private data and version clues from the page before capture, not after.

Set the page language once at plan time with `--locale` (e.g. `en-US`, `ar-EG` for RTL); it applies to the browser context, is saved in `config.json`, and is recorded as `language` in every manifest.
