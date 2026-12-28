# Measuring the app itself

The probe is four small Dart files in `probe/`. They read the element tree and
the render boxes behind it, using only the Flutter framework - no package, no
dependency, nothing to install beyond your own Flutter SDK.

| File | What it does |
| --- | --- |
| `ui_spec_probe.dart` | walks the element tree, emits one raw element per render box |
| `ui_spec_style.dart` | text style, fill, radius, stroke, shadow, padding |
| `ui_spec_kind.dart` | what each element is: text, box, row, input, button... |
| `ui_spec_emit.dart` | JSON, plus the optional live service extension |
| `spec_harness.dart` | the test-side helper: pump at a fixed viewport, write the spec |

## Install (once per project)

```sh
mkdir -p test/uispec
cp <skill>/probe/ui_spec_*.dart <skill>/probe/spec_harness.dart test/uispec/
```

Nothing else. No `pubspec.yaml` change, no dependency, no code in `lib/`.

## Run it from a widget test

```dart
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:my_app/main.dart';
import 'uispec/spec_harness.dart';

void main() {
  testWidgets('checkout, default', (tester) async {
    await captureSpec(
      tester,
      app: const MyApp(),
      screen: 'checkout',
      size: const Size(390, 844),
      dpr: 3,
      outDir: 'uispec-out',
    );
  });
}
```

```sh
flutter test test/uispec/ --update-goldens    # --update-goldens writes the PNGs too
fspec measure --in uispec-out/checkout.default.json --from tree --screen checkout
```

The harness pins the viewport, the dpr, the text scale, the brightness and the
text direction, so the same screen measured twice gives the same numbers. Pass
`direction: TextDirection.rtl` with an Arabic `locale` on your `MaterialApp`
for the RTL variant.

## Run it against a live app

When you want the numbers of the real running app - a device, a desktop
window, a browser - register the extension once and read it over the VM
service, which is the same channel the debugger uses:

```dart
// lib/main.dart, debug builds only
import 'package:flutter/foundation.dart';
import '../test/uispec/ui_spec_emit.dart';

void main() {
  if (kDebugMode) registerUiSpecExtension();
  runApp(const MyApp());
}
```

```sh
flutter run -d chrome --web-port=8080
# copy the VM service URI from the console, then:
curl -s "http://127.0.0.1:PORT/AUTH/ext.uispec.capture?screen=checkout" \
  | jq -r '.result.spec' | jq . > uispec-out/checkout.live.json
```

The extension answers only while the app is running in debug. Remove the call
for release; it costs nothing when it is not registered.

## What the dump contains

One entry per element that owns a render box, in tree order:

```json
{"id":7,"parent":5,"type":"Container","kind":"box",
 "rect":{"x":16,"y":400,"w":358,"h":96},
 "z":0,"children":1,"fill":"#1E2026","radius":12,
 "padding":[16,16,16,16],"visible":true}
```

Elements whose render object is the one their parent already reports are
skipped: they are composition wrappers and would duplicate the same rect.
Everything else is kept, including wrappers that do have their own render box
- `Padding`, `DecoratedBox`, `ConstrainedBox`. Collapsing those is
`spec_elements.py`'s job, so the dump stays lossless and the collapse stays
testable.

## Why not read the tree with the framework's inspector extensions directly

You can - `ext.flutter.inspector.getRootWidgetSummaryTree` and
`getDetailsSubtree` are reachable over the same VM service, and
`debugDumpApp` / `debugDumpRenderTree` print the same information. They are
useful for a quick look. They are not enough to build a spec: the summary tree
carries no geometry, and the detail subtree reports text and widget properties
but not resolved bounds, padding, radius or the resolved `TextStyle` of a
`Text` that inherits its style. The probe exists to report those numbers, and
it reports them in the shape the diff needs.
