# Scroll

Timing, physics, and Flutter patterns for pull-to-refresh, scroll physics, scroll reveals, parallax, and FLIP reflow.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Pull to refresh** | `RefreshIndicator` with `onRefresh` returning `Future<void>`; threshold 80 dp; indicator travels `Travel` and holds at 1.0 until completion | 375 ms in, 375 ms snap, `easeOutCubic`, reduced: 100 ms fade | 900 ms in, 900 ms snap, `easeOutCubic`, reduced: 100 ms fade | 1400 ms in, 1400 ms snap, `easeOutQuint`, reduced: 100 ms fade |
| **Scroll physics** | `BouncingScrollPhysics` iOS, `ClampingScrollPhysics` Android; `RangeMaintainingScrollPhysics` for shrinking lists | Platform default, stretch Android 12+, reduced: platform default | Platform default, stretch Android 12+, reduced: platform default | Platform default, stretch Android 12+, reduced: platform default |
| **Scroll reveal** | One shot per item, first screenful only, `Enter` + `Travel x 0.5`; never during a fling | 250 ms, 4 px rise, reduced: instant show | 600 ms, 8 px rise, reduced: instant show | 950 ms, 13 px rise, reduced: instant show |
| **Parallax** | `Transform.translate` driven by `ScrollUpdateNotification`; travel capped at 48 px; gated on `disableAnimations` | Factor 0 (Do not use), reduced: 0 | Factor 0.15, max 48 px, reduced: 0 | Factor 0.3, max 48 px, reduced: 0 |
| **FLIP and reflow** | Measure with `GlobalKey` + `RenderBox.localToGlobal` before and after; paint old offset with `Transform.translate`, animate to 0 over `Move` | 220 ms, no stagger, reduced: instant reflow | 320 ms, no stagger, reduced: instant reflow | 450 ms, no stagger, reduced: instant reflow |

## 2. Rules

1. **Snap on completion.** Return the pull-to-refresh indicator when the `Future<void>` completes, never on a timer. Use `AlwaysScrollableScrollPhysics` so short lists still pull.
2. **Pull threshold.** Keep the pull-to-refresh trigger displacement at 80 dp to match platform muscle memory.
3. **Platform scroll physics.** Let `ScrollConfiguration` choose `BouncingScrollPhysics` on iOS and `ClampingScrollPhysics` on Android; override only with an explicit product reason.
4. **Android overscroll.** Use overscroll stretch on Android 12+ (`TargetPlatform.android` Material 3 default) and glow below Android 12.
5. **Shrinking lists.** Apply `RangeMaintainingScrollPhysics` when items are removed dynamically so the scroll offset does not jump.
6. **First screenful only.** Trigger `Scroll reveal` once per item on the first screenful; an item revealed once stays revealed and never animates during a fling.
7. **Parallax cap.** Read `MotionSpec.parallaxFactor` (0 / 0.15 / 0.3) and clamp total parallax travel to 48 px for vestibular safety.
8. **FLIP item cap.** Skip the FLIP reflow pass whenever more than 30 items move in one update; snap them directly to final positions.
9. **Reduced motion.** Under `disableAnimations`, set parallax factor to 0, show scroll-revealed items instantaneously, and skip FLIP translation.
10. **Drag reorder ownership.** See `references/gestures.md` §1 for `Drag to reorder list` and `Drag to reorder grid`.

## 3. Code

### Pull to refresh

```dart
// RefreshIndicator - Pull to refresh
class RefreshableFeed extends StatelessWidget {
  const RefreshableFeed({
    super.key,
    required this.items,
    required this.onRefresh,
  });
  final List<String> items;
  final Future<void> Function() onRefresh;

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      displacement: 80,
      onRefresh: onRefresh,
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        itemCount: items.length,
        itemBuilder: (context, index) => ListTile(title: Text(items[index])),
      ),
    );
  }
}
```

### Parallax

```dart
// ScrollUpdateNotification + Transform.translate - Parallax
class ParallaxBanner extends StatefulWidget {
  const ParallaxBanner({super.key, required this.child});
  final Widget child;
  @override
  State<ParallaxBanner> createState() => _ParallaxBannerState();
}

class _ParallaxBannerState extends State<ParallaxBanner> {
  final _offset = ValueNotifier<double>(0);

  @override
  void dispose() {
    _offset.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final factor = reduced ? 0.0 : spec.parallaxFactor;
    return NotificationListener<ScrollUpdateNotification>(
      onNotification: (n) {
        _offset.value = (n.metrics.pixels * factor).clamp(-48.0, 48.0);
        return false;
      },
      child: ValueListenableBuilder<double>(
        valueListenable: _offset,
        child: widget.child,
        builder: (context, dy, child) => Transform.translate(
          offset: Offset(0, dy),
          child: child,
        ),
      ),
    );
  }
}
```

### FLIP and reflow

```dart
// RenderBox.localToGlobal + Transform.translate - FLIP and reflow
class FlipTile extends StatefulWidget {
  const FlipTile({super.key, required this.delta, required this.child});
  final Offset delta;
  final Widget child;
  @override
  State<FlipTile> createState() => _FlipTileState();
}

class _FlipTileState extends State<FlipTile> {
  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    if (reduced || widget.delta == Offset.zero) return widget.child;
    return TweenAnimationBuilder<Offset>(
      key: ValueKey(widget.delta),
      tween: Tween(begin: widget.delta, end: Offset.zero),
      duration: spec.move,
      curve: Curves.easeInOutCubic,
      child: widget.child,
      builder: (context, offset, child) => Transform.translate(
        offset: offset,
        child: child,
      ),
    );
  }
}
```

## 4. Never

- Never snap a pull-to-refresh indicator back on a hardcoded `Timer` instead of the `Future` completion.
- Never run `Scroll reveal` on items below the first screenful or while a fling is in progress.
- Never exceed 48 px of parallax travel or run parallax in calm mode.
- Never run a FLIP measurement and transform pass on more than 30 moved items.
- Never call `setState` inside a `ScrollUpdateNotification` listener; use a `ValueNotifier`.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Reorder gestures belong in `references/gestures.md`.
