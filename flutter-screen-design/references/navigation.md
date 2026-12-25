# Navigation

Timing, curves, and Flutter patterns for route transitions, Material Motion, tabs, steppers, carousels, back gestures, and theme switches.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Container transform** | `OpenContainer` from `animations`, or `Hero` + `flightShuttleBuilder`; scrim full at 50%; corner radius interpolates | 315 ms `easeOutCubic`, reduced: 100 ms fade | 750 ms `easeOutCubic`, reduced: 100 ms fade | 1190 ms `easeOutQuint`, reduced: 100 ms fade |
| **Shared axis X** | `SharedAxisTransition` or `SlideTransition` + `FadeTransition`; direction follows reading direction, mirrored in RTL | 250 ms, fade + 8 px, `easeOutCubic`, reduced: fade | 600 ms, fade + 16 px, `easeOutCubic`, reduced: fade | 950 ms, fade + 30 px, `easeOutQuint`, reduced: fade |
| **Shared axis Y** | `SharedAxisTransition` or `SlideTransition` + `FadeTransition`; vertical for steps or level changes only | 250 ms, fade + 8 px, `easeOutCubic`, reduced: fade | 600 ms, fade + 16 px, `easeOutCubic`, reduced: fade | 950 ms, fade + 26 px, `easeOutQuint`, reduced: fade |
| **Shared axis Z** | Scale 0.92 to 1 arriving, 1 to 1.08 leaving, with fade; deepest flow level only | 250 ms `easeOutCubic`, reduced: fade | 600 ms `easeOutCubic`, reduced: fade | 950 ms `easeOutQuint`, reduced: fade |
| **Fade through** | `FadeThroughTransition`; outgoing fades first, incoming scales from 0.92; overlap 30% maximum | 250 ms `easeOutCubic`, reduced: 100 ms fade | 600 ms `easeOutCubic`, reduced: 100 ms fade | 950 ms `easeOutQuint`, reduced: 100 ms fade |
| **Tab content transition** | `TabBarView` + `FadeThroughTransition`; dispose `TabController`; indicator moves in `Move` | 220 ms indicator, 250 ms fade, reduced: instant switch | 320 ms indicator, 600 ms fade, reduced: instant switch | 450 ms indicator, 950 ms fade, reduced: instant switch |
| **Bottom nav content transition** | `NavigationBar` + `AnimatedSwitcher` fade through; `IndexedStack` + `TickerMode` keeps state | 250 ms fade, reduced: instant switch | 600 ms fade through, reduced: instant switch | 950 ms fade through, reduced: instant switch |
| **Stepper and wizard** | Forward slides out leading and in trailing; back mirrors; progress bar in `Move` | 250 ms step, 220 ms bar, reduced: fade | 600 ms step, 320 ms bar, reduced: fade | 950 ms step, 450 ms bar, reduced: fade |
| **Page indicator** | `AnimatedContainer` on size and colour; above 6 pages show a fraction label instead of dots | 220 ms, active scale 1.0, reduced: instant tint | 320 ms, active scale 1.25, reduced: instant tint | 450 ms, active scale 1.4, reduced: instant tint |
| **Carousel** | `PageView` or `CarouselView`; autoplay only when `accessibleNavigation` is false; period 4000 ms | No autoplay, 220 ms settle, reduced: instant snap | 4000 ms autoplay, pause on touch, reduced: no autoplay | 4000 ms autoplay, pause on touch, reduced: no autoplay |
| **Theme transition** | `MaterialApp(themeAnimationDuration:, themeAnimationCurve:)` or `AnimatedTheme`; single cross-fade | 220 ms `easeInOutCubic`, reduced: instant | 320 ms `easeInOutCubic`, reduced: instant | 450 ms `easeInOutCubic`, reduced: instant |
| **Predictive back** | `PredictiveBackPageTransitionsBuilder` + `PopScope`; Android 14+ with `enableOnBackInvokedCallback="true"` | Scale to 0.9 with rounded corners, reduced: plain pop | Scale to 0.9 with rounded corners, reduced: plain pop | Scale to 0.9 with rounded corners, reduced: plain pop |
| **iOS swipe back** | `CupertinoPageRoute` or `CupertinoPageTransitionsBuilder`; 20 dp edge; rear page slides at 0.3 drag | 1:1 drag, 250 ms settle, reduced: instant pop | 1:1 drag, 600 ms settle, reduced: instant pop | 1:1 drag, 950 ms settle, reduced: instant pop |

## 2. Rules

1. **Material Motion package.** `animations`: provides `OpenContainer`, `SharedAxisTransition`, `FadeThroughTransition`, and `PageTransitionSwitcher`, which the SDK lacks.
2. **Container transform pacing.** Reach full scrim opacity at 50% of the duration and interpolate `BorderRadius` from source to destination.
3. **Shared axis direction.** Mirror `Shared axis X` in RTL using `Directionality.of(context)`. Use the 30 px offset in bold mode only.
4. **Shared axis placement.** Use `Shared axis Y` for vertical steps or hierarchy changes, and `Shared axis Z` on the deepest flow level only.
5. **Fade through overlap.** Outgoing content exits before incoming content scales from 0.92; overlap never exceeds 30% of duration.
6. **Shell preservation.** Keep bottom-navigation tabs in `IndexedStack` wrapped with `TickerMode(enabled: isSelected)` so offscreen tickers stop.
7. **Stepper height.** Keep stepper container height fixed between steps so surrounding controls do not jump.
8. **Carousel limits.** Pause autoplay on touch and on route change; never autoplay when `accessibleNavigation` is true or pages exceed 6.
9. **Page indicator cap.** Switch from animated dots to a numeric fraction (`3 / 9`) when page count exceeds 6.
10. **Predictive back guard.** Enable `android:enableOnBackInvokedCallback="true"` in `AndroidManifest.xml` (Flutter 3.16+, Android 14+); fall back to plain pop below Android 14.
11. **Reduced motion.** Under `disableAnimations`, replace route and tab slides with a 100 ms fade or instant swap, and make `Theme transition` instant.
12. **Existing route row.** See `references/motion.md` §1 for `Screen push / pop` and `Shared element`.

## 3. Code

### Bottom nav content transition

```dart
// NavigationBar + TickerMode - Bottom nav content transition
class AppShell extends StatefulWidget {
  const AppShell({super.key, required this.pages, required this.destinations});
  final List<Widget> pages;
  final List<NavigationDestination> destinations;
  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    return Scaffold(
      body: AnimatedSwitcher(
        duration: reduced ? Duration.zero : spec.enter,
        child: KeyedSubtree(
          key: ValueKey(_index),
          child: IndexedStack(
            index: _index,
            children: [
              for (var i = 0; i < widget.pages.length; i++)
                TickerMode(enabled: i == _index, child: widget.pages[i]),
            ],
          ),
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: widget.destinations,
      ),
    );
  }
}
```

### Shared axis X

```dart
// PageRouteBuilder - Shared axis X
Route<T> buildSharedAxisXRoute<T>(Widget page) {
  return PageRouteBuilder<T>(
    pageBuilder: (context, animation, secondary) => page,
    transitionDuration: MotionSpec.medium.enter,
    reverseTransitionDuration: MotionSpec.medium.exit,
    transitionsBuilder: (context, animation, secondary, child) {
      final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
      final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
      if (reduced) return FadeTransition(opacity: animation, child: child);
      final rtl = Directionality.of(context) == TextDirection.rtl;
      final dir = rtl ? -1.0 : 1.0;
      final curved = CurvedAnimation(parent: animation, curve: spec.curveIn);
      return FadeTransition(
        opacity: curved,
        child: SlideTransition(
          position: Tween<Offset>(
            begin: Offset(dir * 0.08, 0),
            end: Offset.zero,
          ).animate(curved),
          child: child,
        ),
      );
    },
  );
}
```

### Theme transition

```dart
// MaterialApp - Theme transition
class ThemedApp extends StatelessWidget {
  const ThemedApp({
    super.key,
    required this.mode,
    required this.light,
    required this.dark,
    required this.home,
  });
  final ThemeMode mode;
  final ThemeData light;
  final ThemeData dark;
  final Widget home;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    return MaterialApp(
      themeMode: mode,
      theme: light,
      darkTheme: dark,
      themeAnimationDuration: reduced
          ? Duration.zero
          : (Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium).move,
      themeAnimationCurve: Curves.easeInOutCubic,
      home: home,
    );
  }
}
```

## 4. Never

- Never use `Shared axis Y` on a horizontal tab switch.
- Never slide content sideways between sibling tabs; use fade through.
- Never rebuild the whole `Scaffold` shell when switching bottom-navigation tabs.
- Never enable `CupertinoPageTransitionsBuilder` swipe-back on an Android-only route.
- Never animate page height between stepper or wizard steps.
- Never run per-widget colour animations alongside `AnimatedTheme` during a theme switch.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Predictive back applies to Android 14+ only; iOS swipe-back applies to iOS and macOS Cupertino routes. Foldables and split-screen posture changes reflow in `Move` with no animation across the fold.
