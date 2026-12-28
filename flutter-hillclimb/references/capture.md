# Capturing a Flutter screen

Same content, same theme, same font scale, same device type in every round. Write down which one you used.

**Pillow is not optional for scroll capture.** `--scroll auto` and `--scroll N` stitch pages with a 0px overlap
by matching pixel strips, which is Pillow work. Without Pillow the script still captures, but it slices at fixed
offsets: pages may repeat content or skip a band, and it prints `APPROXIMATE_SCROLL` on stderr at capture time.
Install it (`python3 -m pip install Pillow`) whenever the screen scrolls. Everything else (single viewport
captures, prompts, tally) runs without it.

## Decide the target

| Situation | Use |
| --- | --- |
| App is running on an Android emulator or phone | `adb` screencap (below) |
| Interactive BottomSheets, Dialogs, or inline cards (Android) | `hc discover` + `hc state add` (below) |
| Interactive BottomSheets / Dialogs on iOS or CI without a device | `flutter test` with `tester.tap()` + `matchesGoldenFile` + `hc start --golden` |
| iOS simulator (static screens) | `xcrun simctl io booted screenshot` |
| Want both phones side by side in one command | attach two devices and pass `--both` |

`adb` and `simctl` capture the **whole screen**, so anything the OS draws (status bar, gesture bar, a debug banner) is in the image. That is usually fine — but keep it consistent, and remove the debug banner first:

```dart
MaterialApp(debugShowCheckedModeBanner: false, ...)
```

## Discovering & capturing interactive states (BottomSheet, Dialog, inline widgets)

When a screen has interactive triggers (a button opening a `BottomSheet`, `AlertDialog`, `DropdownButton`, `Tab`, or expandable card), register them once before the baseline capture using Android's `uiautomator` Accessibility XML (0 tokens):

```sh
hc discover                                           # lists clickable Flutter Semantics nodes + relative bounds
hc state add "filter-sheet" --pick 1 --reset back     # taps element #1, captures light/dark, presses BACK
hc state add "details-card" --tap "Details" --reset tap_again   # taps again to collapse an inline card
hc state add "done-tab" --tap "Completed" --reset "tap:Active"  # switches back to default tab
hc state add "terms-sheet" --tap "Terms" --scroll-before 1 --reset back  # scrolls down 1 viewport first
hc state list                                         # inspect registered states
```

In Flutter, text labels and `Tooltip`s map to `content-desc`, and `Semantics(identifier: '...')` maps to `resource-id`. For unlabeled icon buttons (`IconButton` without `tooltip`), `hc discover` records normalized coordinates (`--tap-rel X,Y`) as a resolution-independent fallback.

If a continuous animation (`CircularProgressIndicator` / `Shimmer`) blocks `uiautomator dump` from reaching idle state, either pause the animation / use a static fixture, or register the state directly with `--tap-rel X,Y` (which does not call `uiautomator`).

During blind comparison rounds (`Rounds >= 1`), `hc start` automatically stages only the captures that changed relative to the kept round **plus** the base `screen.png` of any changed theme so the judge keeps full theme/typography context (pass `--strict-delta` for changed images only, or `--all-states` to include every state).

## Android: emulator or real phone

```sh
adb devices                       # confirm the target is listed as "device"
adb -s emulator-5554 exec-out screencap -p > shot.png
adb -s <serial> exec-out screencap -p > shot.png   # real phone, USB debugging on
```

Or let the script do light and dark, with a manifest:

```sh
python3 scripts/hillclimb.py shots "$run" 0            # picks the only attached device
python3 scripts/hillclimb.py shots "$run" 0 --emu      # force the emulator
python3 scripts/hillclimb.py shots "$run" 0 --device   # force the physical phone
python3 scripts/hillclimb.py shots "$run" 0 --both     # one emulator + one phone attached
```

The script flips system dark mode with `adb shell cmd uimode night yes|no`. That only works if the app follows the platform brightness; if it has its own theme switch, set it inside the app instead and capture the two states by hand.

## iOS simulator

```sh
xcrun simctl list devices booted
xcrun simctl io booted screenshot shot.png
xcrun simctl ui booted appearance dark     # or light
```

Note on interactive states on iOS Simulator: `xcrun simctl` does not provide a native UI tap or accessibility-tree dump CLI. To automate `BottomSheet` / `Dialog` captures on macOS/iOS without third-party tools, use Flutter widget/golden tests (`tester.tap(...)` + `matchesGoldenFile(...)`) and pass `--golden` to `hc start`.

`simctl` writes a PNG wherever you point it; the climb reads it only from the run directory. Stage it before
`hc start`:

```sh
label=0                                   # 0 = baseline, then 1, 1r, 2, ...
mkdir -p ".hillclimb/ui/shots/$label/light"
xcrun simctl io booted screenshot ".hillclimb/ui/shots/$label/light/screen.png"
xcrun simctl ui booted appearance dark
xcrun simctl io booted screenshot ".hillclimb/ui/shots/$label/dark/screen.png"
hc start --golden
```

## Set the states you will screenshot

Use a fixed launch for each state so every round matches. Three cheap options:

1. `--dart-define` flags read at startup:
   ```dart
   const state = String.fromEnvironment('DEMO_STATE', defaultValue: 'normal');
   ```
   then `flutter run --dart-define=DEMO_STATE=empty`.
2. A debug-only route guard that jumps straight to the screen.
3. Golden tests with injected widgets — most reproducible, least effort to keep stable.

Also pin what changes layout: font scale (`adb shell settings put system font_scale 1.0`, restore after), locale (`--dart-define` with `MaterialApp(locale: ...)`), and text length (a long-content fixture, not real user data).

## Flutter without a device

Widget tests can render and save PNGs, which makes the whole climb device-free (and works identically for interactive `BottomSheet` / `Dialog` states via `tester.tap()`):

```dart
testWidgets('settings/baseline', (tester) async {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 3.0;
  await tester.pumpWidget(const MyApp(theme: ThemeMode.light));
  await tester.pumpAndSettle();
  await expectLater(
    find.byType(MaterialApp),
    matchesGoldenFile('goldens/settings-light.png'),
  );
});
```

Update the golden with `flutter test --update-goldens`. Caveat: goldens capture widgets only — no status bar, no system dialogs, and they hide nothing but also show nothing about the real shell. Good for tight iteration, weaker evidence for the reviewer than a real device shot.

## Where staged images have to go (`--golden`, iOS, golden tests)

`hc start --golden` captures nothing. It judges images that are already inside the run directory, at exactly:

```
.hillclimb/<run>/shots/<label>/<theme>/<any-name>.png
```

- `<run>` is the run dir. `hc use <dir>` prints the current one; the default is `.hillclimb/ui`.
- `<label>` is the round the images belong to: `0` for the baseline, then `1`, `1r`, `2`, … Each round gets its
own folder, and an existing folder is never overwritten.
- `<theme>` is `light` or `dark`. A folder named `light` or `dark` anywhere under `<label>/` sets the theme.
  With no such folder the first path segment is used as the theme name, which is almost always wrong, so always
  put the files in a `light/` or `dark/` folder.
- `.png`, `.jpg` and `.jpeg` only, at any depth, with any file name. The relative path is the label the reviewer
  sees next to the image, so name them after the state: `screen.png`, `state-filter-sheet.png`.

Three ways to fill it:

```sh
# 1. Let the script stage them (recommended). The theme comes from a light|dark folder,
#    else from the file name (settings-light.png -> light/settings-light.png).
hc start --golden-from test/goldens        # or --golden-from build/simshots

# 2. Copy by hand.
mkdir -p .hillclimb/ui/shots/0/light
cp /tmp/shot.png .hillclimb/ui/shots/0/light/screen.png
hc start --golden

# 3. Flutter golden tests write into the project first, then stage as in 1.
flutter test --update-goldens              # writes test/goldens/*.png
hc start --golden-from test/goldens
```

`--golden-from` copies, so the project's golden folder is never modified, and it removes the `adb` requirement:
it works on a CI box with no device attached. Every round needs freshly generated images in its own `<label>/`
folder; reusing the previous round's folder is what the phantom guard catches as a round that did not land.

## Golden test diff

If the project keeps golden tests, run them without `--update-goldens` and keep the `failures/` diff images. That
pixel diff is objective, zero-token evidence of what changed and where. Use it before a reviewer pass to confirm
the change landed - and to catch a phantom round, where the screen was captured twice with nothing actually
different. The script refuses a phantom round (`PHANTOM`) instead of spending a judge call on it.

## Before judging a round

- Same device type as the kept round. Mixing emulator and phone changes density and aspect ratio, and the reviewer will score the frame instead of the design.
- Same content: no lorem ipsum in one round and real names in the next.
- No private data, no version numbers, no clock that gives away which is newer, no toasts or snackbars that will be gone by the next capture.
- Inspect every image. A blank or half-rendered frame costs a reviewer pass and tells you nothing.
- Shrink before uploading: `python3 scripts/hillclimb.py size <img> 1100`. Keep the originals in `shots/<label>/` untouched.
