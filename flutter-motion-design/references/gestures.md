# Gestures

Timing, physics, and Flutter patterns for direct-manipulation gestures: pinch, drag reorder, sliders, knobs, and drag-to-confirm.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Pinch and zoom** | `InteractiveViewer` + `TransformationController`; pan is 1:1 with no duration; double tap zooms to 2.5x | 220 ms double tap, scale 1 to 2.5, max 2.5, reduced: instant jump | 320 ms double tap, scale 1 to 2.5, max 3, reduced: instant jump | 450 ms double tap, scale 1 to 2.5, max 4, reduced: instant jump |
| **Drag to reorder list** | `ReorderableListView.builder` + `ReorderableDragStartListener` + `proxyDecorator`; gap equals row height | Lift scale 1.02 + surface tint, reduced: tint only | Lift scale 1.04 + surface tint, reduced: tint only | Lift scale 1.06 + surface tint, reduced: tint only |
| **Drag to reorder grid** | `LongPressDraggable` + `DragTarget` + `AnimatedPositioned`; SDK has no reorderable grid | 220 ms `easeInOutCubic` reflow, lift 1.02, reduced: instant swap | 320 ms `easeInOutCubic` reflow, lift 1.04, reduced: instant swap | 450 ms `easeInOutCubic` reflow, lift 1.06, reduced: instant swap |
| **Reorder placeholder and spring settle** | Placeholder holds slot; dragged copy floats at scale 1.02; release drives `SpringSimulation` with release velocity | Spring 180 / 30, reduced: instant settle | Spring 240 / 26, reduced: instant settle | Spring 300 / 20, reduced: instant settle |
| **Slider drag** | `Slider` tracking pointer 1:1; thumb scales while held; value label fades | Thumb scale 1.0, label fade 220 ms, reduced: instant label | Thumb scale 1.05, label fade 320 ms, reduced: instant label | Thumb scale 1.1, label fade 450 ms, reduced: instant label |
| **Knob and dial** | `GestureDetector` rotation tracking pointer 1:1; snaps to detents at half a step via `SpringSimulation` | Spring 180 / 30, reduced: instant snap | Spring 240 / 26, reduced: instant snap | Spring 300 / 20, reduced: instant snap |
| **Drag to confirm** | Horizontal `GestureDetector` + `AnimatedPositioned`; `HapticFeedback.mediumImpact` at threshold | 250 ms complete, 200 ms return, reduced: instant state | 600 ms complete, 400 ms return, reduced: instant state | 950 ms complete, 500 ms return, reduced: instant state |
| **Drag affordance wiggle** | `Transform.rotate` 3 cycles of plus or minus 1.5 degrees, once, stops on first touch | 600 ms once, reduced: static drag handle | 700 ms once, reduced: static drag handle | 800 ms once, reduced: static drag handle |

## 2. Rules

1. **Direct tracking.** Pan, drag, slider, and dial gestures track the pointer 1:1 with zero duration.
2. **Zoom bounds.** Cap `InteractiveViewer.maxScale` at `MotionSpec.zoomMax` (2.5 / 3 / 4) and dispose `TransformationController`.
3. **List index clamp.** In `ReorderableListView.onReorder`, decrement `newIndex` by 1 when `newIndex > oldIndex` before clamping.
4. **Grid frame budget.** A 5 by 4 grid with `AnimatedPositioned` triggers 20 child layouts per swap; keep tiles lightweight and avoid shadows.
5. **No extra grid package.** Use a reorderable grid package only if the project already depends on one.
6. **Spring on release.** Drive release settle with `SpringSimulation` using release velocity; never call `animateTo` on release.
7. **Slider and knob feedback.** Scale the slider thumb only while held; snap knobs to the nearest detent past 0.5 step.
8. **Drag-to-confirm threshold.** Fire `HapticFeedback.mediumImpact()` once when crossing the threshold, then complete in `Enter` or return in `Exit`.
9. **Wiggle limit.** Run drag affordance wiggle once per session on a draggable control only, and cancel immediately on first pointer down.
10. **Reduced motion.** Under `disableAnimations`, drop lift scale, spring overshoot, and wiggle; keep surface tint and instant state changes.
11. **Existing sheet drag.** See `references/motion.md` §1 for `Drag and snap (sheet, dismissible)`.

## 3. Code

### Pinch and zoom

```dart
// InteractiveViewer - Pinch and zoom
class ZoomableCanvas extends StatefulWidget {
  const ZoomableCanvas({super.key, required this.child});
  final Widget child;
  @override
  State<ZoomableCanvas> createState() => _ZoomableCanvasState();
}

class _ZoomableCanvasState extends State<ZoomableCanvas> with SingleTickerProviderStateMixin {
  final _transform = TransformationController();
  late final AnimationController _controller = AnimationController(vsync: this);
  Animation<Matrix4>? _zoomAnim;

  void _toggleZoom(Offset focal) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final zoomed = _transform.value.getMaxScaleOnAxis() > 1.1;
    final target = zoomed ? Matrix4.identity() : (Matrix4.identity()..translate(-focal.dx * 1.5, -focal.dy * 1.5)..scale(2.5));
    if (reduced) { _transform.value = target; return; }
    _zoomAnim = Matrix4Tween(begin: _transform.value, end: target)
        .animate(CurvedAnimation(parent: _controller, curve: Curves.easeInOutCubic))
      ..addListener(() => _transform.value = _zoomAnim!.value);
    _controller..duration = spec.move..forward(from: 0);
  }

  @override
  void dispose() { _controller.dispose(); _transform.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    return GestureDetector(
      onDoubleTapDown: (d) => _toggleZoom(d.localPosition),
      child: InteractiveViewer(transformationController: _transform, minScale: 1, maxScale: spec.zoomMax, child: widget.child),
    );
  }
}
```

### Drag to reorder list

```dart
// ReorderableListView - Drag to reorder list
class ReorderableTaskList extends StatelessWidget {
  const ReorderableTaskList({
    super.key,
    required this.items,
    required this.onReorder,
  });
  final List<String> items;
  final void Function(int oldIndex, int newIndex) onReorder;

  @override
  Widget build(BuildContext context) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final tint = Theme.of(context).colorScheme.surfaceContainerHighest;
    return ReorderableListView.builder(
      itemCount: items.length,
      onReorder: (oldIndex, newIndex) {
        final target = newIndex > oldIndex ? newIndex - 1 : newIndex;
        onReorder(oldIndex, target.clamp(0, items.length - 1));
      },
      proxyDecorator: (child, index, animation) {
        final scale = reduced ? 1.0 : 1.0 + (0.04 * animation.value);
        return Transform.scale(
          scale: scale,
          child: Material(color: tint, child: child),
        );
      },
      itemBuilder: (context, index) => ReorderableDragStartListener(
        key: ValueKey(items[index]),
        index: index,
        child: ListTile(title: Text(items[index])),
      ),
    );
  }
}
```

### Reorder placeholder and spring settle

```dart
// SpringSimulation - Reorder placeholder and spring settle
class SpringSettleBox extends StatefulWidget {
  const SpringSettleBox({super.key, required this.child});
  final Widget child;
  @override
  State<SpringSettleBox> createState() => _SpringSettleBoxState();
}

class _SpringSettleBoxState extends State<SpringSettleBox> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController.unbounded(vsync: this);

  void _onDragEnd(DragEndDetails details) {
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    if (reduced) { _controller.value = 0; return; }
    const spring = SpringDescription(mass: 1, stiffness: 240, damping: 26);
    final velocity = details.velocity.pixelsPerSecond.dy;
    _controller.animateWith(SpringSimulation(spring, _controller.value, 0, velocity));
  }

  @override
  void dispose() { _controller.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onVerticalDragUpdate: (d) => _controller.value += d.delta.dy,
      onVerticalDragEnd: _onDragEnd,
      child: AnimatedBuilder(
        animation: _controller,
        child: widget.child,
        builder: (context, child) => Transform.translate(offset: Offset(0, _controller.value), child: child),
      ),
    );
  }
}
```

## 4. Never

- Never use `animateTo` on drag release when a `SpringSimulation` can carry the release velocity.
- Never run a drag affordance wiggle on a list row the user is reading.
- Never omit `TransformationController.dispose()` on an `InteractiveViewer`.
- Never animate a 5 by 4 reorderable grid with per-tile `BoxShadow` elevation changes.
- Never lag a slider thumb or knob behind the user's pointer with an implicit duration.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. On web and desktop, `HapticFeedback.mediumImpact()` is a no-op.
