# Media

Timing, painters, and Flutter patterns for thumbnail hero opens, image fades, blur-up, video controls, waveforms, microphone pulse, Rive, and Lottie.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Image open from thumbnail** | `Hero` + `flightShuttleBuilder`, or `PageRouteBuilder` from thumbnail rect; drag down 30% height or velocity 700 | 315 ms `easeOutCubic`, reduced: 100 ms fade | 750 ms `easeOutCubic`, reduced: 100 ms fade | 1190 ms `easeOutQuint`, reduced: 100 ms fade |
| **Image fade in** | `FadeInImage` or `Image(frameBuilder:)`; `precacheImage` before route; skip fade if cached | 250 ms `easeOutCubic`, reduced: instant | 600 ms `easeOutCubic`, reduced: instant | 950 ms `easeOutQuint`, reduced: instant |
| **Blur up** | `ImageFiltered(imageFilter: ImageFilter.blur(sigmaX: 24, sigmaY: 24))` to sigma 0 over `Enter`; 32 px placeholder | 250 ms `easeOutCubic`, reduced: instant swap | 600 ms `easeOutCubic`, reduced: instant swap | 950 ms `easeOutQuint`, reduced: instant swap |
| **Video controls show and hide** | `AnimatedOpacity` + `IgnorePointer`; hide after 3000 ms idle; reappear on tap or pointer move | 250 ms in, 200 ms out, reduced: instant toggle | 600 ms in, 400 ms out, reduced: instant toggle | 950 ms in, 500 ms out, reduced: instant toggle |
| **Audio waveform** | `CustomPainter` over amplitude list inside `RepaintBoundary`; repaint at most every 16 ms | 16 ms frame cap, static on pause, reduced: static bars | 16 ms frame cap, live bars, reduced: static bars | 16 ms frame cap, live bars, reduced: static bars |
| **Microphone level pulse** | `Transform.scale` 1.0 to 1.08 driven by input level; `HapticFeedback.selectionClick` on threshold cross | Scale 1.0 to 1.03, reduced: static ring | Scale 1.0 to 1.06, reduced: static ring | Scale 1.0 to 1.08, reduced: static ring |
| **Rive state machine** | `RiveAnimation.asset` + `StateMachineController`; drive inputs from Cubit state | Instant state snap, reduced: final frame | Mode-matched state inputs, reduced: final frame | Full state machine, reduced: final frame |
| **Lottie one-shot** | `Lottie.asset(controller:)` + `LottieDelegates` for token colours; scale length to `Enter` | 250 ms scaled or static icon, reduced: final frame | 600 ms scaled, reduced: final frame | 950 ms scaled, reduced: final frame |
| **Lottie loop** | `Lottie.asset(controller:)` repeating at `MotionSpec.loopPeriod` (1400 ms); stop on route change | Static frame, reduced: static frame | 1400 ms loop, reduced: static frame | 1400 ms loop, reduced: static frame |

## 2. Rules

1. **Stable Hero tag.** Derive the `Hero` tag from the item's stable ID, never its list index.
2. **Cached images.** In `Image(frameBuilder:)`, return `child` directly when `wasSynchronouslyLoaded` is true so cached images never flash.
3. **Blur-up raster cost.** Wrap `ImageFiltered` in a `RepaintBoundary` and remove the filter widget from the tree once sigma reaches 0.
4. **Video controls guard.** Never hide video controls while playback is paused or while the user is scrubbing the timeline.
5. **Waveform rendering.** Draw all bars in one `CustomPainter` and stop painting when the route is hidden via `TickerMode.of(context)`.
6. **Microphone lifecycle.** Stop the level subscription and reset scale to 1.0 when recording stops or the route leaves view.
7. **Rive package.** `rive`: runs interactive Rive state machines, which the SDK lacks.
8. **Lottie package.** `lottie`: plays Lottie JSON vector animations with `LottieDelegates` token mapping, which the SDK lacks.
9. **Export workflow.** See `references/method.md` §1 for `After Effects export`.
10. **Reduced motion.** Under `disableAnimations`, show the final frame of Rive and Lottie assets, freeze waveforms to static bars, and skip blur-up.

## 3. Code

### Image fade in

```dart
// Image.frameBuilder - Image fade in
class CachedFadeImage extends StatelessWidget {
  const CachedFadeImage({super.key, required this.image, this.fit = BoxFit.cover});
  final ImageProvider image;
  final BoxFit fit;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    return Image(
      image: image,
      fit: fit,
      frameBuilder: (context, child, frame, wasSynchronouslyLoaded) {
        if (wasSynchronouslyLoaded || reduced) return child;
        return AnimatedOpacity(
          opacity: frame == null ? 0 : 1,
          duration: spec.enter,
          curve: spec.curveIn,
          child: child,
        );
      },
    );
  }
}
```

### Audio waveform

```dart
// CustomPainter - Audio waveform
class WaveformPainter extends CustomPainter {
  WaveformPainter({
    required this.amplitudes,
    required this.color,
    this.barWidth = 3,
    this.gap = 2,
  });
  final List<double> amplitudes;
  final Color color;
  final double barWidth;
  final double gap;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..strokeWidth = barWidth
      ..strokeCap = StrokeCap.round;
    final midY = size.height / 2;
    for (var i = 0; i < amplitudes.length; i++) {
      final x = i * (barWidth + gap) + barWidth / 2;
      if (x > size.width) break;
      final half = (amplitudes[i].clamp(0.05, 1.0) * size.height) / 2;
      canvas.drawLine(Offset(x, midY - half), Offset(x, midY + half), paint);
    }
  }

  @override
  bool shouldRepaint(WaveformPainter old) => old.amplitudes != amplitudes;
}
```

### Video controls show and hide

```dart
// AnimatedOpacity + IgnorePointer - Video controls show and hide
class VideoControlsOverlay extends StatelessWidget {
  const VideoControlsOverlay({
    super.key,
    required this.visible,
    required this.isPaused,
    required this.isScrubbing,
    required this.child,
  });
  final bool visible;
  final bool isPaused;
  final bool isScrubbing;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final show = visible || isPaused || isScrubbing;
    return IgnorePointer(
      ignoring: !show,
      child: AnimatedOpacity(
        opacity: show ? 1 : 0,
        duration: reduced ? Duration.zero : (show ? spec.enter : spec.exit),
        curve: show ? spec.curveIn : spec.curveOut,
        child: child,
      ),
    );
  }
}
```

## 4. Never

- Never build one widget per bar for an audio waveform.
- Never fade in an image that was already loaded synchronously from the cache.
- Never use a list index as a `Hero` tag for thumbnail-to-detail transitions.
- Never keep a `Lottie` loop or waveform painter ticking when the route is offscreen.
- Never hide video controls while the video is paused or scrubbed.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Chart animations belong in `references/data-display.md`.
