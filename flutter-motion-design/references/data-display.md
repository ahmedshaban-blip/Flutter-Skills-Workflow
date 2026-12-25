# Data display

Timing, digit alignment, and Flutter patterns for number odometers, chart draw and morph, countdowns, live tickers, and sync or offline indicators.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Number odometer** | `ClipRect` + one `SlideTransition` per digit + `FontFeature.tabularFigures()`; direction follows sign | 220 ms, no stagger, reduced: instant text | 320 ms, 35 ms stagger, max 3 digits, reduced: instant text | 450 ms, 55 ms stagger, max 3 digits, reduced: instant text |
| **Chart draw in** | `CustomPainter` or `fl_chart` series reveal; axis labels fade in `Enter`; once per data load | 600 ms series + 250 ms axes, reduced: instant draw | 800 ms series + 600 ms axes, reduced: instant draw | 1000 ms series + 950 ms axes, reduced: instant draw |
| **Chart morph on data change** | Interpolate point lists in `CustomPainter` or `fl_chart` over `Move`; once per data change | 220 ms `easeInOutCubic`, reduced: instant update | 320 ms `easeInOutCubic`, reduced: instant update | 450 ms `easeInOutCubic`, reduced: instant update |
| **Countdown** | Single periodic `Timer` ticking once per second; `AnimatedSwitcher` 150 ms fade; no per-tick controller | 150 ms fade, reduced: instant swap | 150 ms fade, reduced: instant swap | 150 ms fade, reduced: instant swap |
| **Live data ticker** | `AnimatedSwitcher` sliding new value by `Travel x 0.5`; direction follows sign; silent if unchanged | 250 ms, 4 px slide, reduced: instant swap | 600 ms, 8 px slide, reduced: instant swap | 950 ms, 13 px slide, reduced: instant swap |
| **Sync indicator** | Opacity pulse at `MotionSpec.loopPeriod` (1400 ms) only while a request is in flight | Static icon + label, reduced: static icon | 1400 ms pulse while active, reduced: static icon | 1400 ms pulse while active, reduced: static icon |
| **Offline indicator** | Banner slides in by `Travel` in `Move`, sticks while offline, exits in `Exit` | 220 ms in, 8 px, 200 ms out, reduced: 100 ms fade | 320 ms in, 16 px, 400 ms out, reduced: 100 ms fade | 450 ms in, 26 px, 500 ms out, reduced: 100 ms fade |

## 2. Rules

1. **Tabular figures.** Apply `fontFeatures: [FontFeature.tabularFigures()]` on every odometer, countdown, and live ticker so widths never jitter.
2. **Odometer stagger cap.** Stagger at most 3 changing digits in medium (35 ms) and bold (55 ms); never stagger in calm.
3. **Sign direction.** Slide upward when a value increases and downward when it decreases; stay silent when old and new values match.
4. **Chart package.** `fl_chart`: provides line, bar, and pie chart widgets with animated transitions, which the SDK lacks.
5. **Animate on data change only.** Trigger chart draw or morph when the dataset identity changes, never on unrelated widget rebuilds.
6. **Countdown timer cleanup.** Cancel the countdown `Timer` in `dispose()` and never allocate a new `AnimationController` per tick.
7. **Sync stop condition.** Stop the 1400 ms sync pulse the frame the in-flight request finishes or fails.
8. **Reduced motion.** Under `disableAnimations`, swap numbers and charts instantaneously, replace the sync pulse with a static icon, and fade the offline banner in 100 ms.
9. **Existing value row.** See `references/motion.md` §1 for `Number or value change`.

## 3. Code

### Number odometer

```dart
// ClipRect + SlideTransition - Number odometer
class OdometerDigit extends StatelessWidget {
  const OdometerDigit({
    super.key,
    required this.digit,
    required this.increasing,
    required this.style,
  });
  final String digit;
  final bool increasing;
  final TextStyle style;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final beginY = increasing ? 1.0 : -1.0;
    return ClipRect(
      child: AnimatedSwitcher(
        duration: reduced ? Duration.zero : spec.move,
        transitionBuilder: (child, animation) {
          if (reduced) return child;
          return SlideTransition(
            position: Tween<Offset>(
              begin: Offset(0, beginY),
              end: Offset.zero,
            ).animate(CurvedAnimation(parent: animation, curve: Curves.easeInOutCubic)),
            child: child,
          );
        },
        child: Text(
          digit,
          key: ValueKey(digit),
          style: style.copyWith(fontFeatures: const [FontFeature.tabularFigures()]),
        ),
      ),
    );
  }
}
```

### Chart morph on data change

```dart
// TweenAnimationBuilder - Chart morph on data change
class SparklineMorph extends StatelessWidget {
  const SparklineMorph({super.key, required this.values, required this.color});
  final List<double> values;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    return TweenAnimationBuilder<double>(
      key: ValueKey(values.hashCode),
      tween: Tween(begin: 0, end: 1),
      duration: reduced ? Duration.zero : spec.move,
      curve: Curves.easeInOutCubic,
      builder: (context, t, _) => CustomPaint(painter: _SparklinePainter(values, t, color)),
    );
  }
}

class _SparklinePainter extends CustomPainter {
  _SparklinePainter(this.values, this.progress, this.color);
  final List<double> values;
  final double progress;
  final Color color;
  @override
  void paint(Canvas canvas, Size size) {
    if (values.length < 2) return;
    final path = Path();
    final step = size.width / (values.length - 1);
    for (var i = 0; i < values.length; i++) {
      final y = size.height * (1 - values[i].clamp(0, 1) * progress);
      i == 0 ? path.moveTo(0, y) : path.lineTo(i * step, y);
    }
    canvas.drawPath(path, Paint()..color = color..style = PaintingStyle.stroke..strokeWidth = 2);
  }
  @override
  bool shouldRepaint(_SparklinePainter old) => old.progress != progress;
}
```

### Offline indicator

```dart
// AnimatedSlide - Offline indicator
class OfflineBanner extends StatelessWidget {
  const OfflineBanner({super.key, required this.offline, required this.label});
  final bool offline;
  final String label;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final duration = reduced
        ? const Duration(milliseconds: 100)
        : (offline ? spec.move : spec.exit);
    return AnimatedSlide(
      offset: (offline || reduced) ? Offset.zero : const Offset(0, -1),
      duration: duration,
      curve: offline ? spec.curveIn : spec.curveOut,
      child: AnimatedOpacity(
        opacity: offline ? 1 : 0,
        duration: duration,
        child: Material(
          color: Theme.of(context).colorScheme.errorContainer,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Text(label),
          ),
        ),
      ),
    );
  }
}
```

## 4. Never

- Never animate digits without `FontFeature.tabularFigures()`.
- Never re-run a chart draw-in animation on a parent rebuild when data did not change.
- Never allocate a new `AnimationController` for each countdown tick.
- Never keep a sync indicator pulsing after the network request completes.
- Never fire a live ticker transition when the incoming value equals the displayed value.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Keep numeric values LTR inside RTL sentences using `Directionality(textDirection: TextDirection.ltr)`.
