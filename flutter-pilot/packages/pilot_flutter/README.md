# pilot_flutter

Debug-only bindings that let an AI agent see and drive a Flutter app: tap,
type, swipe, scroll, read the widget tree, read logs, hot reload.

This is a **modified fork of [`marionette_flutter`](https://pub.dev/packages/marionette_flutter)
1.1.0 by LeanCode**, renamed. See `NOTICE` for exactly what changed and what
did not. The VM service extension names (`ext.flutter.marionette.*`) and the
wire format are unchanged, so the upstream `marionette_cli` works with it.

## Use it

In the app's `pubspec.yaml`:

```yaml
dependencies:
  pilot_flutter:
    path: ../flutter-pilot/packages/pilot_flutter
```

In `main.dart`:

```dart
import 'package:flutter/foundation.dart';
import 'package:pilot_flutter/pilot_flutter.dart';

void main() {
  if (kDebugMode) {
    PilotBinding.ensureInitialized();
  } else {
    WidgetsFlutterBinding.ensureInitialized();
  }
  runApp(const MyApp());
}
```

`fp setup-app <app-path>` does both of those edits for you.

## A custom design system

Zero config recognizes Flutter's own widgets and reads text from `Text`,
`RichText`, `EditableText`, `TextField` and `TextFormField`. For the app's own
buttons and fields:

```dart
PilotBinding.ensureInitialized(
  PilotConfiguration(
    isInteractiveElement: (element) => switch (element.widget) {
      MyButton() || MyTextField() => true,
      _ => false,
    },
    extractText: (element) {
      final widget = element.widget;
      if (widget is MyText) return widget.data;
      return null;
    },
  ),
);
```

## LeanCode's own tests and example

`test/` and `example/` are vendored from upstream with the same rename, so
the fork can be checked against the original suite:

```bash
cd packages/pilot_flutter
flutter pub get
flutter test                     # upstream's tests, renamed
cd example && flutter run        # upstream's example app as a drive target
```

## Licence

Apache License 2.0, as upstream. See `LICENSE` and `NOTICE`.
