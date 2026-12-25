# Technique catalogue

Mechanism selection, physics units, raster costs, and Flutter APIs for every core animation technique.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Implicit animation** | `AnimatedOpacity`, `AnimatedScale`, `AnimatedSlide`, `AnimatedSwitcher`; single property from state | 250 ms `easeOutCubic`, reduced: 0 ms | 600 ms `easeOutCubic`, reduced: 0 ms | 950 ms `easeOutQuint`, reduced: 0 ms |
| **Explicit animation** | `AnimationController` + `CurvedAnimation` + `AnimatedBuilder`; orchestration, gestures, springs | Mode duration, reduced: 0 ms | Mode duration, reduced: 0 ms | Mode duration, reduced: 0 ms |
| **Spring** | `SpringSimulation(SpringDescription(mass:, stiffness:, damping:), x, end, v)` | 180 / 30, reduced: instant | 240 / 26, reduced: instant | 300 / 20, reduced: instant |
| **Friction** | `FrictionSimulation(drag, position, velocity)`; drag is dimensionless decay factor | Platform drag, reduced: instant | Platform drag, reduced: instant | Platform drag, reduced: instant |
| **Gravity** | `GravitySimulation(acceleration, distance, endDistance, velocity)`; acceleration in px/s² | Do not use | 980 px/s² drop, reduced: instant | 1200 px/s² drop, reduced: instant |
| **Momentum and fling** | `ClampingScrollSimulation` / `BouncingScrollSimulation`; momentum beats a curve after drag release | Platform default, reduced: instant | Platform default, reduced: instant | Platform default, reduced: instant |
| **Curve selection** | Arriving `curveIn`, leaving `curveOut`, in place `easeInOutCubic`, small element `easeOutBack`, progress `linear` | `easeOutCubic` / `easeInCubic`, reduced: linear 0 ms | `easeOutCubic` / `easeInCubic`, reduced: linear 0 ms | `easeOutQuint` / `easeInCubic`, reduced: linear 0 ms |
| **Stagger and choreography** | One `AnimationController` + `Interval` per item; first screenful only | None, max 1, reduced: 0 ms | 35 ms, max 5, reduced: 0 ms | 55 ms, max 6, reduced: 0 ms |
| **Layout animation (FLIP)** | `AnimatedSize`, `AnimatedPositioned`, `AnimatedAlign` for one child; FLIP measurement + `Transform.translate` reset for sets | 220 ms, reduced: instant | 320 ms, reduced: instant | 450 ms, reduced: instant |
| **Clip mask wipe** | `ClipRect`, `ClipRRect`, `ClipPath`, `ShaderMask` (`BlendMode.srcIn`); mask beats clip for soft alpha edges | 375 ms, reduced: 100 ms fade | 900 ms, reduced: 100 ms fade | 1400 ms, reduced: 100 ms fade |
| **2D and 3D transforms** | `Transform.scale`, `rotate`, `translate`, `flip`, `Matrix4` with `setEntry(3, 2, 0.001)` and explicit `alignment` | Mode duration, reduced: 0 ms | Mode duration, reduced: 0 ms | Mode duration, reduced: 0 ms |
| **Path draw and shape morph** | `PathMetric.extractPath` for drawing; `ShapeBorderTween` or matching-command `Path` lerp for morphing | 600 ms draw / 220 ms morph, reduced: fade | 800 ms draw / 320 ms morph, reduced: fade | 1000 ms draw / 450 ms morph, reduced: fade |
| **Shaders and fragment effects** | `FragmentProgram` (`.frag` under `shaders/`), `FragmentShader`, `ShaderMask`; keep off moving content | Static or Do not use | Bounded static surface, reduced: static | Bounded static surface, reduced: static |
| **Particles** | One `CustomPainter` + particle list + one `AnimationController`; cap at 60 particles; never one widget per particle | Do not use | Max 40 particles, ≤ 800 ms, reduced: none | Max 60 particles, ≤ 800 ms, reduced: none |
| **Animation assets** | `lottie` vector one-shots, `rive` interactive state machines, `flutter_svg` static vectors; never replace a two-property move | Static icon or SVG | Mode-matched asset, reduced: final frame | Mode-matched asset, reduced: final frame |
| **Text motion** | `Text.rich` + `WidgetSpan`, `TextPainter`, `FontFeature.tabularFigures()`, `fontVariations`; whole words in Arabic | Fade only, reduced: instant | 20 ms glyph stagger max 8, reduced: instant | 20 ms glyph stagger max 8, reduced: instant |
| **Image motion** | `ImageFiltered`, `FadeInImage`, `AnimatedSwitcher`, `Transform.scale` (Ken Burns max 1.05) | 250 ms fade, no Ken Burns, reduced: instant | 600 ms fade, reduced: instant | 950 ms fade, Ken Burns 1.05, reduced: instant |
| **Procedural background** | `CustomPainter` with layered `Gradient.radial` or `FragmentShader`; static by default; max one animated per screen | Static, reduced: static | Static or 1400 ms period, reduced: static | 1400 ms period, max 1, reduced: static |

## 2. Rules

1. **Implicit vs explicit cost.** Choosing an explicit controller for a single opacity toggle adds lifecycle boilerplate and leak risk; choosing implicit for a gesture loses velocity continuity.
2. **Physics units.** `SpringDescription` uses dimensionless mass, stiffness, and damping; `FrictionSimulation` uses dimensionless drag and px/s velocity; `GravitySimulation` uses px/s².
3. **Momentum over curves.** Always switch to `SpringSimulation` or scroll simulation after a pointer release so velocity transfers without a visible speed snap.
4. **Transform alignment.** Always pass `alignment: Alignment.center` (or anchor alignment) on `Transform.scale` and `Transform.rotate` so the element does not jump around the top-left origin.
5. **Path morph constraint.** Lerping two `Path` objects requires identical verb and control-point counts; otherwise use `ShapeBorderTween` or cross-fade.
6. **Clip vs mask cost.** `ClipPath` triggers anti-aliased stencil clipping every frame; prefer `ClipRect` for straight wipes and `ShaderMask` for soft alpha edges.
7. **SVG package.** `flutter_svg`: parses and renders static SVG assets, which the SDK lacks.
8. **Text relayout warning.** Animating `letterSpacing` or `fontSize` re-lays out and re-shapes glyphs every frame; never run it on multi-line paragraphs.
9. **Image pixel cost.** `ImageFiltered` blurs every pixel in its bounding box each frame; `FadeInImage` and `Transform.scale` stay cheap on the GPU.
10. **Reduced motion.** Under `disableAnimations`, drop particles, Ken Burns, procedural loops, and springs; show final asset frames and instant state changes.

## 3. Code

### Particles

```dart
// CustomPainter + AnimationController - Particles
class BurstParticle {
  BurstParticle(this.origin, this.velocity, this.color);
  final Offset origin;
  final Offset velocity;
  final Color color;
}

class ParticleBurstPainter extends CustomPainter {
  ParticleBurstPainter({required this.particles, required this.progress});
  final List<BurstParticle> particles;
  final double progress;

  @override
  void paint(Canvas canvas, Size size) {
    final t = progress.clamp(0.0, 1.0);
    final alpha = (1.0 - t).clamp(0.0, 1.0);
    for (final p in particles) {
      final pos = p.origin + p.velocity * t + Offset(0, 180 * t * t);
      canvas.drawCircle(
        pos,
        3 * (1 - t * 0.5),
        Paint()..color = p.color.withValues(alpha: alpha),
      );
    }
  }

  @override
  bool shouldRepaint(ParticleBurstPainter old) => old.progress != progress;
}
```

### Procedural background

```dart
// CustomPainter + Gradient.radial - Procedural background
class AmbientBackdropPainter extends CustomPainter {
  AmbientBackdropPainter({
    required this.phase,
    required this.primary,
    required this.surface,
  });
  final double phase;
  final Color primary;
  final Color surface;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(Offset.zero & size, Paint()..color = surface);
    final dx = math.sin(phase * 2 * math.pi) * 24;
    final center = Offset(size.width * 0.5 + dx, size.height * 0.3);
    final paint = Paint()
      ..shader = ui.Gradient.radial(
        center,
        size.shortestSide * 0.7,
        [primary.withValues(alpha: 0.14), surface.withValues(alpha: 0.0)],
      );
    canvas.drawRect(Offset.zero & size, paint);
  }

  @override
  bool shouldRepaint(AmbientBackdropPainter old) => old.phase != phase;
}
```

### Path draw and shape morph

```dart
// ShapeBorderTween - Path draw and shape morph
class MorphingSurface extends StatelessWidget {
  const MorphingSurface({
    super.key,
    required this.isPill,
    required this.color,
    required this.child,
  });
  final bool isPill;
  final Color color;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    return AnimatedContainer(
      duration: reduced ? Duration.zero : spec.move,
      curve: Curves.easeInOutCubic,
      decoration: ShapeDecoration(
        color: color,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(isPill ? 999 : 12),
        ),
      ),
      child: child,
    );
  }
}
```

## 4. Never

- Never build one widget per particle; render all particles inside one `CustomPainter`.
- Never load a `lottie` or `rive` asset to replace a two-property implicit animation.
- Never run a `FragmentShader` behind continuously scrolling or moving widgets.
- Never omit `alignment` on `Transform.scale` or `Transform.rotate`.
- Never run more than one animated procedural background on a screen.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Per-interaction timing rows live in their owning area reference files.
