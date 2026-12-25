# Brand reveal

Timing, choreography, and Flutter patterns for splash screens, logo reveals, wordmarks, hero exits, Windows startup, and reduced motion.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Splash staged timeline** | Single `AnimationController` + `Interval` per stage: logo 0 to 400, wordmark 400 to 700, tagline 700 to 900, home 900+ (medium) | Multiply by 0.65, cap 900 ms, reduced: 100 ms fade | Base table, cap 1400 ms, reduced: 100 ms fade | Multiply by 1.35, cap 1900 ms, reduced: 100 ms fade |
| **Splash minimum display and early cancel** | Hold to minimum if ready early; end animation at 2000 ms if still loading; tap after 400 ms skips to end | Min 600 ms, skip > 400 ms, reduced: 100 ms fade | Min 800 ms, skip > 400 ms, reduced: 100 ms fade | Min 1000 ms, skip > 400 ms, reduced: 100 ms fade |
| **Splash reduced motion** | Single 100 ms fade of final composition; no path draw, sweep, throb, or stagger | 100 ms fade, total < 200 ms | 100 ms fade, total < 200 ms | 100 ms fade, total < 200 ms |
| **Splash exit to header** | `Hero` or `AnimatedPositioned` landing at destination header's exact rect; header reserves slot before flight | 315 ms `easeOutCubic`, reduced: 100 ms fade | 750 ms `easeOutCubic`, reduced: 100 ms fade | 1190 ms `easeOutQuint`, reduced: 100 ms fade |
| **Logo as Hero** | `Hero(tag: 'brand-mark')` + `flightShuttleBuilder`; one hero per flow, no second `Hero` on first screen | 240 ms `easeOutCubic`, reduced: 100 ms fade | 380 ms `easeOutCubic`, reduced: 100 ms fade | 520 ms `easeOutQuint`, reduced: 100 ms fade |
| **Logo scale-in and settle** | `TweenSequence` over `Enter x 1.5`; waives the 48 dp overshoot rule here only | Fade only 375 ms, reduced: 100 ms fade | 0.96 to 1.01 to 1 in 900 ms, reduced: 100 ms fade | 0.92 to 1.05 to 1 in 1400 ms, reduced: 100 ms fade |
| **Logo path draw** | `CustomPainter` + `Path.computeMetrics` + `PathMetric.extractPath`; stroke `Curves.linear`, fill fades in `Enter`; stroke ≥ 1.5 px | 600 ms stroke + 250 ms fill, reduced: 100 ms fade | 800 ms stroke + 600 ms fill, reduced: 100 ms fade | 1000 ms stroke + 950 ms fill, reduced: 100 ms fade |
| **Logo assemble from parts** | Parts enter from `Travel x 2` in reading order (mirrored RTL), mode stagger max 6 parts; last 15% spring settle | No stagger, 16 px, reduced: 100 ms fade | 35 ms stagger, 32 px, spring 240/26, reduced: 100 ms fade | 55 ms stagger, 48 px, spring 300/20, reduced: 100 ms fade |
| **Logo mask reveal** | `ShaderMask` with `BlendMode.srcIn` or `ClipPath`; mask uses brand shape, not a rectangle | 375 ms `easeOutCubic`, reduced: 100 ms fade | 900 ms `easeOutCubic`, reduced: 100 ms fade | 1400 ms `easeOutQuint`, reduced: 100 ms fade |
| **Logo wipe reveal** | `ClipRect` + `Align` animated `widthFactor`; direction follows reading direction | 375 ms `easeOutCubic`, reduced: 100 ms fade | 900 ms `easeOutCubic`, reduced: 100 ms fade | 1400 ms `easeOutQuint`, reduced: 100 ms fade |
| **Logo shine sweep** | `ShaderMask` translating `LinearGradient`; one pass once; band 30% width, max 20% white | 800 ms once, reduced: Do not use | 900 ms once, reduced: Do not use | 1000 ms once, reduced: Do not use |
| **Logo blur to sharp** | `ImageFiltered` with `ImageFilter.blur` sigma 20 to 0 inside one `RepaintBoundary` | 400 ms `easeOutCubic`, reduced: 100 ms fade | 500 ms `easeOutCubic`, reduced: 100 ms fade | 600 ms `easeOutQuint`, reduced: 100 ms fade |
| **Logo rotation** | `Transform.rotate` around mark's optical centre | Do not use | -4 to 0 degrees in 600 ms, reduced: 0 deg | -12 to 0 degrees in 950 ms, reduced: 0 deg |
| **Logo Y-axis flip** | `Matrix4.rotationY` 90 to 0 degrees with `setEntry(3, 2, 0.001)`; one flip only, never on wordmark | 375 ms `easeInOutCubic`, reduced: 100 ms fade | 600 ms `easeInOutCubic`, reduced: 100 ms fade | 950 ms `easeInOutCubic`, reduced: 100 ms fade |
| **Logo glow pulse** | Max 2 pulses at `MotionSpec.loopPeriod` (1400 ms), then settle; `BoxShadow` on static child only | 1.02 amplitude, max 2, reduced: static | 1.04 amplitude, max 2, reduced: static | 1.06 amplitude, max 2, reduced: static |
| **Logo layered parallax** | 2 or 3 layers at 0.6, 1.0, 1.4 of `Travel`, total 48 px, one controller, gated on `disableAnimations` | Do not use | 16 px base, max 48 px, reduced: static | 26 px base, max 48 px, reduced: static |
| **Logo as loading indicator** | Fill rises through mark or one part rotates at 1400 ms period; stops on first interactive frame | Static fill progress, reduced: static | 1400 ms cycle, reduced: static | 1400 ms cycle, reduced: static |
| **Logo throb** | Arrives from depth (scale 0.9 to 1 + `Matrix4` Z translate), pulses 2 to 3 times with mode spring, settles at 1.0 | Spring 180/30, max 2, reduced: 100 ms fade | Spring 240/26, max 3, reduced: 100 ms fade | Spring 300/20, max 3, reduced: 100 ms fade |
| **Wordmark per-glyph stagger** | `Text.rich` + `WidgetSpan` or `TextPainter`; 20 ms per glyph (`MotionSpec.glyphStagger`), max 8 glyphs; whole words in Arabic | Do not use | 20 ms stagger, max 8, reduced: 100 ms fade | 20 ms stagger, max 8, reduced: 100 ms fade |
| **Wordmark baseline clip** | `ClipRect` growing upward from text baseline over `Enter`, never from zero height | 250 ms `easeOutCubic`, reduced: 100 ms fade | 600 ms `easeOutCubic`, reduced: 100 ms fade | 950 ms `easeOutQuint`, reduced: 100 ms fade |
| **Wordmark tracking-in** | `letterSpacing` from +8 px to token over `Enter x 1.5`; single short line only | 375 ms, single line, reduced: 100 ms fade | 900 ms, single line, reduced: 100 ms fade | 1400 ms, single line, reduced: 100 ms fade |
| **Wordmark typewriter** | Append whole graphemes via `characters`, never bytes; cursor blink 530 ms; stop at last grapheme | 40 ms per grapheme, reduced: instant text | 30 ms per grapheme, reduced: instant text | 25 ms per grapheme, reduced: instant text |
| **Wordmark fade rise tilt** | Fade + `Travel x 0.5` + 1.5 degrees tilt over `Enter`; tilt resolves to 0 before next stage | 250 ms, 4 px, reduced: 100 ms fade | 600 ms, 8 px, reduced: 100 ms fade | 950 ms, 13 px, reduced: 100 ms fade |
| **Wordmark underline draw** | 1.5 px rule from leading edge via `PathMetric` or `Align(widthFactor:)`; mirrored in RTL | 300 ms `easeOutCubic`, reduced: 100 ms fade | 350 ms `easeOutCubic`, reduced: 100 ms fade | 400 ms `easeOutQuint`, reduced: 100 ms fade |
| **Splash on Windows desktop** | No native splash; match native window background to splash; keep splash inside first route | Total ≤ 900 ms, reduced: 100 ms fade | Total ≤ 1400 ms, reduced: 100 ms fade | Total ≤ 1900 ms, reduced: 100 ms fade |
| **Splash sound and haptic** | One `HapticFeedback.lightImpact()` at settle (mobile only); short sound only if app ships audio; off by default | Haptic off, sound off | Light impact at settle, sound off | Light impact at settle, optional sound |

## 2. Rules

1. **Splash timeline cap.** Keep total splash time from first frame to first interactive frame within `MotionSpec.splashTotal` (900 / 1400 / 1900 ms).
2. **First-frame start.** Start the splash `AnimationController` inside `WidgetsBinding.instance.addPostFrameCallback` so native splash handoff never drops opening frames.
3. **Overshoot waiver.** `Logo scale-in and settle` waives the 48 dp overshoot limit from `references/motion.md` §1 because the mark is the single splash hero.
4. **Arabic shaping.** Never split Arabic words into per-glyph spans or bytes; stagger whole words and iterate `String.characters` for typewriter reveals.
5. **Tracking relayout cost.** Animating `letterSpacing` triggers text layout each frame; restrict `Wordmark tracking-in` to one short single line.
6. **Blur raster cost.** Wrap `Logo blur to sharp` in one `RepaintBoundary` and remove `ImageFiltered` from the tree once sigma reaches 0.
7. **Timeout and skip.** Allow tapping to skip after 400 ms, hold until `MotionSpec.splashMinDisplay` (600 / 800 / 1000 ms), and switch to the app's own loader at 2000 ms.
8. **Windows first frame.** Set the Win32 window background colour to the splash background in `windows/runner` so no white flash precedes Flutter's first frame.
9. **Haptic and sound guard.** Fire `HapticFeedback.lightImpact()` only at the settle frame on mobile, never before the first frame.
10. **Reduced motion.** Under `disableAnimations`, run `Splash reduced motion`: one 100 ms fade of the final composition, under 200 ms total.

## 3. Code

### Splash staged timeline

```dart
// AnimationController + Interval - Splash staged timeline
class SplashStageHost extends StatefulWidget {
  const SplashStageHost({super.key, required this.logo, required this.wordmark, required this.onDone});
  final Widget logo;
  final Widget wordmark;
  final VoidCallback onDone;
  @override
  State<SplashStageHost> createState() => _SplashStageHostState();
}

class _SplashStageHostState extends State<SplashStageHost> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(vsync: this);
  bool _skipped = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
      final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
      _controller.duration = reduced ? const Duration(milliseconds: 100) : spec.splashTotal;
      _controller.forward().whenComplete(() { if (mounted && !_skipped) widget.onDone(); });
    });
  }

  @override
  void dispose() { _controller.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final logoAnim = CurvedAnimation(parent: _controller, curve: const Interval(0.0, 0.45, curve: Curves.easeOutCubic));
    final wordAnim = CurvedAnimation(parent: _controller, curve: const Interval(0.45, 0.78, curve: Curves.easeOutCubic));
    return GestureDetector(
      onTap: () { if ((_controller.lastElapsedDuration?.inMilliseconds ?? 0) > 400) { _skipped = true; widget.onDone(); } },
      child: Column(mainAxisSize: MainAxisSize.min, children: [FadeTransition(opacity: logoAnim, child: widget.logo), FadeTransition(opacity: wordAnim, child: widget.wordmark)]),
    );
  }
}
```

### Logo scale-in and settle

```dart
// TweenSequence - Logo scale-in and settle
class LogoScaleSettle extends StatelessWidget {
  const LogoScaleSettle({super.key, required this.animation, required this.child});
  final Animation<double> animation;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    if (reduced) return FadeTransition(opacity: animation, child: child);
    final scale = TweenSequence<double>([
      TweenSequenceItem(tween: Tween(begin: 0.96, end: 1.01).chain(CurveTween(curve: Curves.easeOutCubic)), weight: 70),
      TweenSequenceItem(tween: Tween(begin: 1.01, end: 1.0).chain(CurveTween(curve: Curves.easeInOutCubic)), weight: 30),
    ]).animate(animation);
    return FadeTransition(
      opacity: animation,
      child: ScaleTransition(scale: scale, child: child),
    );
  }
}
```

### Wordmark baseline clip

```dart
// ClipRect + SlideTransition - Wordmark baseline clip
class BaselineClipReveal extends StatelessWidget {
  const BaselineClipReveal({super.key, required this.animation, required this.child});
  final Animation<double> animation;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    if (reduced) return FadeTransition(opacity: animation, child: child);
    return ClipRect(
      child: SlideTransition(
        position: Tween<Offset>(
          begin: const Offset(0, 1),
          end: Offset.zero,
        ).animate(CurvedAnimation(parent: animation, curve: Curves.easeOutCubic)),
        child: child,
      ),
    );
  }
}
```

## 4. Never

- Never place a spinner next to the logo when the logo itself can show loading progress.
- Never loop `Logo throb` or `Logo glow pulse` infinitely.
- Never apply `Logo Y-axis flip` to the wordmark after flipping the mark.
- Never split Arabic text into individual glyphs or bytes during wordmark animation.
- Never leave a white Windows window flash before the first Flutter splash frame.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Windows has no native splash, so the first Flutter frame is the splash. App icons and native launch-screen asset files are out of scope.
