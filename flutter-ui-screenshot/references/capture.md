# Capturing a Flutter screen

Two things are being captured: the numbers, and optionally a picture. The
numbers always come first. Decide which source you have:

| Situation | Source | Command |
| --- | --- | --- |
| You can run the app (any platform) | element tree | `probe/` + `flutter test` |
| The app runs on a device now | element tree, live | `ext.uispec.capture` over the VM service |
| Only a picture exists | pixels | `fspec measure --in shot.png --dpr N` |
| A design file exists | neither | ask for a screenshot or the app; do not guess |

Record these six facts with every capture, or the numbers mean nothing:
viewport width and height, device pixel ratio, locale, text direction, theme
brightness, and the state or scroll position on screen.

## Resolution and crop policy

- **A 3x screenshot is not a 3x screen.** A 1170x2532 PNG is a 390x844 screen
  at dpr 3. Pass `--dpr 3`; without it every number comes out three times too
  big and the rebuild is wrong by a factor of nine in area.
- Derive the ratio, do not assume it: `dpr = density / 160` on Android,
  `backingScaleFactor` on macOS, the display scale on Windows, `1` or `2` in a
  browser unless emulated.
- **Crop to the region you are rebuilding.** `--crop x,y,w,h` in physical
  pixels. A header is 64 logical pixels; sending the whole phone to measure a
  header wastes the read.
- For a picture you must read with your own eyes (a chart, an illustration),
  downscale to at most 2x and crop to the region. Everything else goes through
  the table, not the image.
- Exclude OS chrome - status bar, gesture bar, notch, window frame - or keep
  it identical across every capture. Mixed chrome makes two identical screens
  compare as different.

## Mobile

```sh
# no device needed: the harness measures the tree at a fixed viewport
flutter test test/uispec/spec_test.dart          # writes uispec-out/*.json

# a running device, screenshot only
adb devices
adb -s emulator-5554 shell wm size              # physical, e.g. 1080x2400
adb -s emulator-5554 shell wm density           # e.g. 420 -> dpr 2.625
adb -s emulator-5554 exec-out screencap -p > shot.png
fspec measure --in shot.png --dpr 2.625 --screen checkout

# flutter's own screenshot of a running app
flutter screenshot --out shot.png                # add --device-id when several
```

Turn the debug banner off before capturing: `MaterialApp(debugShowCheckedModeBanner: false)`.

## Flutter web

Flutter web paints into a canvas. The DOM tells you almost nothing about the
layout - `getBoundingClientRect` on a canvas returns one big box - so measure
the tree, not the page. For a picture, drive Chrome with device emulation:

```sh
flutter run -d chrome --web-port=8080
# then, with Chrome DevTools Protocol (playwright-core / puppeteer-core,
# or chrome --remote-debugging-port=9222):
#   set viewport 390x844, deviceScaleFactor 3, screenshot
```

Capture at the widths you support - typically 390, 768, 1280 - and at the same
dpr for all of them, or the comparison is meaningless. The tree path works
here too: `flutter test` runs the same widgets, so the harness gives you the
same numbers as the browser at that viewport.

## Desktop

```sh
# Windows: the window rect, then PowerShell
powershell -c "Add-Type -AssemblyName System.Windows.Forms; \
  $b=New-Object Drawing.Bitmap 1280,800; \
  [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); \
  $b.Save('shot.png')"

# macOS: one window by id, or the frontmost window
screencapture -o -l $(osascript -e 'tell app "System Events" to id of window 1 of process "MyApp"') shot.png
screencapture -o -R 0,0,1280,800 shot.png

# Linux, X11
import -window "$(xdotool search --name 'MyApp' | head -1)" shot.png
# Linux, Wayland
grim -g "$(slurp)" shot.png
```

Desktop DPR is the OS scale factor: 100% is 1, 125% is 1.25, 150% is 1.5,
200% is 2. Pass it. A 150% Windows screenshot measured at dpr 1 is a rebuild
that is 50% too large.

## What to capture for each state

One capture per row of the matrix in `states-and-rtl.md`. Name them
`<screen>.<state>.json` and `<screen>.<state>.png` so the cache, the diff and
the state list all find them without a manifest.
