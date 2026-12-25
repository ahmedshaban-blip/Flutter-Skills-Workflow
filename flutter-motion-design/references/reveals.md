# Reveals

Timing, clippers, and Flutter patterns for circular reveals, clip-path wipes, 3D flips, `AnimatedIcon`, and SVG path drawing.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Circular reveal** | `ClipPath` + `CustomClipper<Path>`; radius runs from pointer tap origin to farthest corner | 375 ms `easeOutCubic`, reduced: 100 ms fade | 900 ms `easeOutCubic`, reduced: 100 ms fade | 1400 ms `easeOutQuint`, reduced: 100 ms fade |
| **Clip-path wipe** | `ClipPath` with animated `Rect` or `Path`; direction follows reading direction | 375 ms `easeOutCubic`, reduced: 100 ms fade | 900 ms `easeOutCubic`, reduced: 100 ms fade | 1400 ms `easeOutQuint`, reduced: 100 ms fade |
| **3D flip** | `Transform` + `Matrix4.rotationY` with `setEntry(3, 2, 0.001)`; swap face at 90 degrees | 375 ms `easeInOutCubic`, reduced: 100 ms fade | 600 ms `easeInOutCubic`, reduced: 100 ms fade | 950 ms `easeInOutCubic`, reduced: 100 ms fade |
| **AnimatedIcon** | `AnimatedIcon(icon: AnimatedIcons.menu_close, progress:)` driven over `Move` | 220 ms `easeInOutCubic`, reduced: instant swap | 320 ms `easeInOutCubic`, reduced: instant swap | 450 ms `easeInOutCubic`, reduced: instant swap |
| **SVG path drawing** | `CustomPainter` + `Path.computeMetrics` + `PathMetric.extractPath`; stroke in `Curves.linear`, then fill fade in `Enter` | 600 ms stroke + 250 ms fill, reduced: 100 ms fade | 800 ms stroke + 600 ms fill, reduced: 100 ms fade | 1000 ms stroke + 950 ms fill, reduced: 100 ms fade |

## 2. Rules

1. **Tap-origin radius.** Compute the circular reveal origin from the pointer tap position, never the widget centre, and extend to the farthest corner.
2. **Wipe scope.** Mirror `Clip-path wipe` direction in RTL; use `Shared axis X` instead of a wipe for full-screen routes.
3. **Flip midpoint.** Swap the front and back children at `math.pi / 2` (90 degrees) and counter-rotate the back face by `math.pi` so text is not mirrored.
4. **Fixed `AnimatedIcons` set.** Useful SDK pairs are `menu_close`, `play_pause`, `add_event`, `arrow_menu`, and `search_ellipsis`. Never promise a custom icon morph from `AnimatedIcon`.
5. **Path data source.** Font glyphs do not expose `Path` geometry; parse an SVG path via `path_drawing` or build a `Path` in code.
6. **Path drawing package.** `path_drawing`: parses SVG path data strings into Flutter `Path` objects, which the SDK lacks.
7. **Token durations.** Read `MotionSpec.reveal` (375 / 900 / 1400 ms) for reveals and `MotionSpec.flip` (375 / 600 / 950 ms) for 3D flips.
8. **Reduced motion.** Under `disableAnimations`, replace circular reveal, wipe, 3D flip, and path draw with a 100 ms fade, and switch `AnimatedIcon` instantaneously.

## 3. Code

### Circular reveal

```dart
// ClipPath + CustomClipper - Circular reveal
class CircularRevealClipper extends CustomClipper<Path> {
  CircularRevealClipper({required this.fraction, required this.center});
  final double fraction;
  final Offset center;

  @override
  Path getClip(Size size) {
    final dx = math.max(center.dx, size.width - center.dx);
    final dy = math.max(center.dy, size.height - center.dy);
    final maxRadius = math.sqrt(dx * dx + dy * dy);
    return Path()
      ..addOval(Rect.fromCircle(center: center, radius: maxRadius * fraction));
  }

  @override
  bool shouldReclip(CircularRevealClipper old) =>
      old.fraction != fraction || old.center != center;
}
```

### 3D flip

```dart
// Matrix4.rotationY - 3D flip
class FlipCard extends StatelessWidget {
  const FlipCard({
    super.key,
    required this.progress,
    required this.front,
    required this.back,
  });
  final Animation<double> progress;
  final Widget front;
  final Widget back;

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: progress,
      builder: (context, _) {
        final angle = progress.value * math.pi;
        final isBack = angle > math.pi / 2;
        final matrix = Matrix4.identity()
          ..setEntry(3, 2, 0.001)
          ..rotateY(angle);
        return Transform(
          alignment: Alignment.center,
          transform: matrix,
          child: isBack
              ? Transform(
                  alignment: Alignment.center,
                  transform: Matrix4.rotationY(math.pi),
                  child: back,
                )
              : front,
        );
      },
    );
  }
}
```

### SVG path drawing

```dart
// PathMetric.extractPath - SVG path drawing
class PathDrawPainter extends CustomPainter {
  PathDrawPainter({
    required this.path,
    required this.progress,
    required this.color,
    this.strokeWidth = 2,
  });
  final Path path;
  final double progress;
  final Color color;
  final double strokeWidth;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round;
    for (final metric in path.computeMetrics()) {
      final sub = metric.extractPath(0, metric.length * progress.clamp(0, 1));
      canvas.drawPath(sub, paint);
    }
  }

  @override
  bool shouldRepaint(PathDrawPainter old) =>
      old.progress != progress || old.color != color;
}
```

## 4. Never

- Never place a `3D flip` on a button or control the user must hit quickly.
- Never use `Clip-path wipe` as a full-screen route transition; use `Shared axis X`.
- Never centre a circular reveal on the widget when a pointer tap triggered it.
- Never attempt to extract vector paths from a font glyph at runtime.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Image loading transitions belong in `references/media.md`.
