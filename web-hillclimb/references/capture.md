# Capture a web page reliably

The app must be running and reachable at a stable URL. The script does not start the framework's dev server. Install Playwright in the web project once:

```sh
npm install -D playwright
npx playwright install chromium
```

Then, from the project root, start the capture:

```sh
python3 <skill-dir>/scripts/hillclimb.py start .web-hillclimb/home \
  --url http://localhost:3000/ \
  --screen "Home" --criteria "hierarchy,responsive,readability" \
  --viewports desktop,mobile --themes light,dark
```

Use the correct route and port: Vite commonly uses `5173`, Next.js `3000`, but use the actual URL shown by your dev server. Keep the server running during capture. Playwright resolves the installed `playwright` package from the current working directory.

## Viewports and themes

Available fixed viewports:

| Name | CSS pixel size |
|---|---:|
| `desktop` | 1440 × 900 |
| `tablet` | 768 × 1024 |
| `mobile` | 390 × 844 |

Choose a stable set with `--viewports desktop,tablet,mobile`. The browser emulates `prefers-color-scheme` for `light`/`dark`; this works when the site honors that media feature. If the app uses a custom theme toggle, arrange a stable state separately (for example a documented local storage key/route) and do not assume media emulation will click the toggle.

By default, screenshots capture the viewport. Use `--full-page` to capture the full scrollable document; full-page images can be very tall and may make cross-viewport comparison harder. For a delayed route, add `--wait-selector "main"` or another stable visible selector. Avoid capturing during animations, skeleton loading or data refresh.

## Repeatability

- Same URL/route, browser engine, viewport dimensions, device scale, locale, content, theme and state in every round.
- Use deterministic fixture data; avoid live production data, rotating banners, random avatars, clocks and transient toasts.
- Authenticate only with a safe test account. Never send secrets or private customer data to a reviewer.
- Inspect each PNG before spending a review pass. The `manifest.json` records URL, viewport, theme and capture time.
- Original shots stay untouched; resized copies are written under `upload/<label>/`.
- `--wait-selector` only waits for visibility. If the app has asynchronous data, use a deterministic test route/fixture and ensure it is loaded before capture.
