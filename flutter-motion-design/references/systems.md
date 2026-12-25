# Systems

Motion tokens, choreography tables, platform conventions, audit output schema, pump and golden testing, and Figma handoff rules.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Motion tokens** | `MotionSpec` `ThemeExtension` as single source; read via `Theme.of(context).extension<MotionSpec>()` | `MotionSpec.calm`, reduced: `Duration.zero` | `MotionSpec.medium`, reduced: `Duration.zero` | `MotionSpec.bold`, reduced: `Duration.zero` |
| **Choreography table** | One table per flow: stage, start, end, element, curve, owner; see `references/brand-reveal.md` | Total ≤ 450 ms (splash 900 ms) | Total ≤ 950 ms (splash 1400 ms) | Total ≤ 1400 ms (splash 1900 ms) |
| **Platform conventions** | Material 3, Apple HIG, and Fluent 2 defaults compared in §2; obey OS back and scroll physics | Platform back + scroll | Platform back + scroll | Platform back + scroll |
| **Motion audit table** | Output columns: file, line, animation, trigger, verdict (`keep`/`quiet`/`remove`), reason | Audit every route | Audit every route | Audit every route |
| **Motion test with pump** | `pumpWidget` + `pump(Duration)` mid-frame assertion + `pumpAndSettle`; verify reduced motion too | Assert 50% + 100% frames | Assert 50% + 100% frames | Assert 50% + 100% frames |
| **Golden test for motion** | `pumpFrames` + `matchesGoldenFile` (`--update-goldens`); set `tester.view.physicalSize` with `addTearDown` | Capture start + end | Capture start + mid + end | Capture start + mid + end |
| **Figma to code handoff** | Designer delivers named interactions, trigger, easing intent, reduced-motion intent; engineer maps to `MotionSpec` | Mode tokens win | Mode tokens win | Mode tokens win |

## 2. Rules

1. **Token naming.** Add a new `MotionSpec` field only when two or more interaction rows share it; supply calm, medium, and bold consts plus `copyWith` and `lerp`.
2. **No raw widget literals.** A widget reads `MotionSpec` from the theme; a raw `Duration(milliseconds: 220)` literal inside a widget is never a token.
3. **Choreography columns.** Every multi-stage sequence gets one table with six columns: `Stage | Start | End | Element | Curve | Owner`.
4. **Platform comparison.** Material 3 uses 200 to 300 ms emphasised ease and predictive back (mandatory on Android 14+); Apple HIG uses spring physics and 20 dp swipe-back (mandatory on iOS); Fluent 2 uses 167 to 250 ms fast-out and instant focus rings (mandatory on Windows).
5. **Audit procedure link.** Run the grep and classification steps from `references/method.md` §1 (`Motion audit`) and emit the 6-column table defined here.
6. **Mid-frame assertions.** In widget tests, call `tester.pump(spec.enter ~/ 2)` and assert intermediate opacity or offset before calling `pumpAndSettle()`.
7. **Golden viewport cleanup.** Whenever a golden test sets `tester.view.physicalSize` and `devicePixelRatio`, register `addTearDown(tester.view.reset)` on the next line.
8. **Figma boundary.** Take interaction names, triggers, and reduced-motion intent from Figma; never copy Figma's default 300 ms duration or custom cubic bezier when a `MotionSpec` token applies.

## 3. Code

### Motion test with pump

```dart
// WidgetTester.pump - Motion test with pump
void verifyEnterMotion() {
  testWidgets('animates opacity at midpoint and settles', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData(extensions: const [MotionSpec.medium]),
        home: const FadeInSample(),
      ),
    );
    await tester.pump();
    await tester.pump(MotionSpec.medium.enter ~/ 2);
    final mid = tester.widget<FadeTransition>(find.byType(FadeTransition));
    expect(mid.opacity.value, greaterThan(0.0));
    expect(mid.opacity.value, lessThan(1.0));
    await tester.pumpAndSettle();
    expect(mid.opacity.value, equals(1.0));
  });
}
```

### Golden test for motion

```dart
// matchesGoldenFile - Golden test for motion
void verifyMotionGolden() {
  testWidgets('captures mid-animation frame', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData(extensions: const [MotionSpec.medium]),
        home: const FadeInSample(),
      ),
    );
    await tester.pump(MotionSpec.medium.enter ~/ 2);
    await expectLater(
      find.byType(FadeInSample),
      matchesGoldenFile('goldens/fade_in_mid.png'),
    );
  });
}
```

### Motion tokens

```dart
// Theme.of(context).extension - Motion tokens
Duration resolveMoveDuration(BuildContext context) {
  final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
  if (reduced) return Duration.zero;
  final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
  return spec.move;
}
```

## 4. Never

- Never hardcode a duration literal in a widget when a `MotionSpec` field owns that timing.
- Never verify a motion widget test using `pumpAndSettle()` alone without asserting a mid-animation frame.
- Never mutate `tester.view.physicalSize` in a golden test without calling `addTearDown(tester.view.reset)`.
- Never copy Figma's default 300 ms Smart Animate duration directly into Flutter code.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Audit procedures and Figma conversion tables live in `references/method.md`.
