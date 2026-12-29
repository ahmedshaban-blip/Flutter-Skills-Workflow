# The measuring probe

Four Dart files that read a Flutter screen and report what is on it, measured:
bounds, padding, gaps, radii, colours, and the resolved text style. No package,
no dependency, no code in `lib/`.

| File | Job |
| --- | --- |
| `ui_spec_probe.dart` | walks the element tree, one raw element per render box |
| `ui_spec_style.dart` | text style, fill, radius, stroke, shadow, padding |
| `ui_spec_kind.dart` | classifies each element |
| `ui_spec_emit.dart` | JSON, and the optional live service extension |
| `spec_harness.dart` | pump at a fixed viewport and write the spec |

## Use it

```sh
mkdir -p test/uispec
cp ui_spec_*.dart spec_harness.dart /path/to/project/test/uispec/
```

Then a test that pumps the screen and calls `captureSpec()` - the template is
in `references/measure.md`, and `fixture/` in this folder is a complete working
example:

```sh
cd fixture && flutter pub get && flutter test --update-goldens
# writes uispec-out/fixture.default.json and .png
```

`fixture/` is a screen with deliberately exact values - 16px page padding, 12px
gaps, a 12px radius, a 1px border, 20/16/13 type - so a measured spec can be
checked against the truth rather than against an impression. That is the
accuracy test for this skill, and CI runs it on every change to `probe/`
(`.github/workflows/uispec-probe.yml`): it compiles the probe, measures the
fixture, compares the golden, and asserts the spec's numbers.

## What it needs

- Flutter 3.16 or newer (for `TextScaler` in the harness).
- Nothing else. `flutter test` needs no device.

## What it does not do

It does not read a screenshot; `scripts/spec_image.py` does that. It does not
collapse wrappers; `scripts/spec_elements.py` does that, so the dump stays
lossless and the collapsing stays testable in plain Python. It does not send
anything anywhere.
