# Animation principles

The nine motion principles, their Flutter expressions, mode amounts, and failure modes.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Principle | Flutter expression | Calm | Medium | Bold |
|---|---|---|---|---|
| **Anticipation** | `TweenSequence` counter-move before main travel, or 0.98 pre-scale; never on scroll-driven motion | Do not use | 4 px counter-move or 0.98 pre-scale, reduced: none | 8 px counter-move or 0.98 pre-scale, reduced: none |
| **Squash and stretch** | `Transform.scale` with non-uniform `scaleX` and `scaleY` on non-text shapes only | Do not use | 2% max axis delta, reduced: none | 5% max axis delta, reduced: none |
| **Follow-through** | One trailing element on the same `AnimationController` via `Interval`, settling after the lead | 40 ms lag, reduced: 0 ms | 60 ms lag, reduced: 0 ms | 80 ms lag, reduced: 0 ms |
| **Arcs** | `Path` or two-axis `Tween` (`MaterialPointArcTween`) curving travel instead of a straight line | Do not use | 16 px arc height, reduced: straight fade | 26 px arc height, reduced: straight fade |
| **Slow in and slow out** | `curveIn`, `curveOut`, and `Curves.easeInOutCubic`; `Curves.linear` only for progress | `easeOutCubic` / `easeInCubic`, reduced: instant | `easeOutCubic` / `easeInCubic`, reduced: instant | `easeOutQuint` / `easeInCubic`, reduced: instant |
| **Timing and spacing** | Same duration with wider travel reads faster; timing carries weight, spacing carries speed | 8 px travel, light weight | 16 px travel, balanced weight | 26 px travel, heavy emphasis |
| **Exaggeration** | Peak scale overshoot via `Curves.easeOutBack` or `TweenSequence`; elements 48 dp or under only | 1.0 (Do not use), reduced: 1.0 | 1.01 peak scale, reduced: 1.0 | 1.05 peak scale, reduced: 1.0 |
| **Secondary action** | One supporting element moving at 30% of the primary amplitude, never competing for attention | Do not use | 30% of primary amplitude, reduced: none | 30% of primary amplitude, reduced: none |
| **Staging** | One hero element moves while surrounding elements stay still so hierarchy reads immediately | 1 hero, rest static | 1 hero, rest static | 1 hero, rest static |

## 2. Rules

1. **Anticipation guard.** Keep anticipation to 4 px (medium) or 8 px (bold) before an initiated action; never add anticipation to a scroll-driven move.
2. **Squash and stretch target.** Restrict non-uniform `scaleX` and `scaleY` to pure shapes or badges (2% medium, 5% bold); distorting text or icons blurs strokes.
3. **Single follower.** Drive at most one follow-through element from the lead's `AnimationController` with a 40 / 60 / 80 ms `Interval` lag.
4. **Arc naturalness.** Use `MaterialPointArcTween` or a quadratic `Path` when an element crosses two axes; straight diagonals look mechanical.
5. **Linear exception.** Apply `Curves.linear` exclusively to progress bars, spinners, and stroke path drawing; every other move eases.
6. **Exaggeration limit.** Keep overshoot at 1.0 / 1.01 / 1.05 on non-hit-target elements 48 dp or smaller (the splash logo waiver lives in `references/brand-reveal.md`).
7. **Staging discipline.** Hold background cards, headers, and sibling controls still while the single staged hero completes its motion.
8. **Reduced motion.** Under `disableAnimations`, remove anticipation, squash, arcs, overshoot, and secondary action, leaving only staged state transitions.

## 3. Code

### Anticipation

```dart
// TweenSequence - Anticipation
class AnticipatedButton extends StatelessWidget {
  const AnticipatedButton({super.key, required this.animation, required this.child});
  final Animation<double> animation;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    if (reduced) return child;
    final offsetY = TweenSequence<double>([
      TweenSequenceItem(tween: Tween(begin: 0, end: 4), weight: 20),
      TweenSequenceItem(tween: Tween(begin: 4, end: -12).chain(CurveTween(curve: Curves.easeOutCubic)), weight: 80),
    ]).animate(animation);
    return AnimatedBuilder(
      animation: offsetY,
      child: child,
      builder: (context, c) => Transform.translate(offset: Offset(0, offsetY.value), child: c),
    );
  }
}
```

### Squash and stretch

```dart
// Transform.scale - Squash and stretch
class SquashBadge extends StatelessWidget {
  const SquashBadge({super.key, required this.progress, required this.child});
  final Animation<double> progress;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    if (reduced) return child;
    return AnimatedBuilder(
      animation: progress,
      child: child,
      builder: (context, c) {
        final wave = math.sin(progress.value * math.pi) * 0.05;
        return Transform.scale(scaleX: 1 + wave, scaleY: 1 - wave, child: c);
      },
    );
  }
}
```

### Arcs

```dart
// MaterialPointArcTween - Arcs
class ArcMover extends StatelessWidget {
  const ArcMover({
    super.key,
    required this.animation,
    required this.begin,
    required this.end,
    required this.child,
  });
  final Animation<double> animation;
  final Offset begin;
  final Offset end;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final arc = MaterialPointArcTween(begin: begin, end: end);
    return AnimatedBuilder(
      animation: animation,
      child: child,
      builder: (context, c) {
        final pos = reduced ? end : (arc.lerp(animation.value) ?? end);
        return Transform.translate(offset: pos, child: c);
      },
    );
  }
}
```

## 4. Never

- Never apply squash and stretch to text labels or crisp UI icons.
- Never add anticipation to a scroll-linked or gesture-tracked offset.
- Never animate two competing secondary actions at full primary amplitude.
- Never use `Curves.linear` for an arriving or departing UI surface.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Technique implementations live in `references/technique.md`.
