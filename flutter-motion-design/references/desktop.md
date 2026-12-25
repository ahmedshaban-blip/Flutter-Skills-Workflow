# Desktop

Timing, focus rings, and Flutter patterns for hover cursors, keyboard focus, window resize, shell tabs, file drops, tray menus, and share sheets.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Hover and cursor** | `MouseRegion(cursor: SystemMouseCursors.click)`; tint in `Move`; scale on pointer hover | 220 ms tint only, reduced: instant tint | 320 ms tint + scale 0.99, reduced: instant tint | 450 ms tint + scale 0.98, reduced: instant tint |
| **Keyboard focus ring** | `FocusableActionDetector` or `Focus`; 2 px ring at 2 px offset; appears in place, never travels | 200 ms fade, reduced: instant ring | 400 ms fade, reduced: instant ring | 500 ms fade, reduced: instant ring |
| **Window resize** | `LayoutBuilder` + `MediaQuery.sizeOf`; instant reflow during drag, single settle in `Move` after drag | 220 ms post-drag settle, reduced: instant | 320 ms post-drag settle, reduced: instant | 450 ms post-drag settle, reduced: instant |
| **Shell window and tab transition** | In-app tabs use fade through; separate OS windows fade inner content only | 250 ms content fade, reduced: instant | 600 ms content fade, reduced: instant | 950 ms content fade, reduced: instant |
| **File drop onto window** | In-app `DragTarget`; OS file drop via `desktop_drop`; drag-over 1.02 scale + 8% accent scrim in `Move`; drop settles in spring | 220 ms highlight, spring 180/30, reduced: tint only | 320 ms highlight, spring 240/26, reduced: tint only | 450 ms highlight, spring 300/20, reduced: tint only |
| **Tray and floating widget** | Tray menu is OS-drawn with no Flutter motion; floating window enters by `Travel` and fades on hide | 250 ms, 8 px, reduced: 100 ms fade | 600 ms, 16 px, reduced: 100 ms fade | 950 ms, 26 px, reduced: 100 ms fade |
| **Share sheet and cross-app drop** | OS share sheet via a share package has no Flutter motion; in-app `Draggable` + `DragTarget`; cross-app animates lift and return highlight only | 250 ms lift/highlight, reduced: tint only | 600 ms lift/highlight, reduced: tint only | 950 ms lift/highlight, reduced: tint only |

## 2. Rules

1. **Resize breakpoints.** Reflow layout at standard desktop breakpoints: compact < 600 dp, medium 600 to 840 dp, expanded > 840 dp, using `MediaQuery.sizeOf(context)`.
2. **Debounce resize settle.** Keep layout instant while the user drags the window edge; run a single `Move` settle only after resize stops.
3. **Focus ring geometry.** Draw keyboard focus rings at 2 px stroke width with a 2 px outer offset; appear in place within `Exit` duration without gliding between controls.
4. **Press reference.** See `references/motion.md` §1 for `Press / hover (desktop)` press timing.
5. **Desktop drop package.** `desktop_drop`: receives OS-level file drops onto a desktop window, which the SDK lacks.
6. **Desktop window packages.** `window_manager`, `tray_manager`: manage desktop floating windows and OS tray menus, which the SDK lacks; use only when already in `pubspec.yaml`.
7. **Share sheet boundary.** A share package opens the OS-drawn share sheet; Flutter cannot animate its presentation.
8. **OS window boundary.** Flutter cannot animate separate OS window frames or tray menus; animate only the Flutter content inside the window.
9. **Reduced motion.** Under `disableAnimations`, drop hover scale, drop-zone spring, and floating-window travel; keep instant focus rings and tint highlights.

## 3. Code

### Keyboard focus ring

```dart
// FocusableActionDetector - Keyboard focus ring
class FocusRingButton extends StatefulWidget {
  const FocusRingButton({super.key, required this.onPressed, required this.child});
  final VoidCallback onPressed;
  final Widget child;
  @override
  State<FocusRingButton> createState() => _FocusRingButtonState();
}

class _FocusRingButtonState extends State<FocusRingButton> {
  bool _focused = false;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final accent = Theme.of(context).colorScheme.primary;
    return FocusableActionDetector(
      onShowFocusHighlight: (value) => setState(() => _focused = value),
      child: AnimatedContainer(
        duration: reduced ? Duration.zero : spec.exit,
        padding: const EdgeInsets.all(2),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: _focused ? accent : Colors.transparent, width: 2),
        ),
        child: InkWell(onTap: widget.onPressed, child: widget.child),
      ),
    );
  }
}
```

### Hover and cursor

```dart
// MouseRegion - Hover and cursor
class DesktopHoverTile extends StatefulWidget {
  const DesktopHoverTile({super.key, required this.child, required this.onTap});
  final Widget child;
  final VoidCallback onTap;
  @override
  State<DesktopHoverTile> createState() => _DesktopHoverTileState();
}

class _DesktopHoverTileState extends State<DesktopHoverTile> {
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final duration = reduced ? Duration.zero : spec.move;
    return MouseRegion(
      cursor: SystemMouseCursors.click,
      onEnter: (_) => setState(() => _hovered = true),
      onExit: (_) => setState(() => _hovered = false),
      child: GestureDetector(
        onTap: widget.onTap,
        child: AnimatedScale(
          scale: (_hovered && !reduced) ? 0.99 : 1.0,
          duration: duration,
          curve: Curves.easeInOutCubic,
          child: widget.child,
        ),
      ),
    );
  }
}
```

### File drop onto window

```dart
// DragTarget - File drop onto window
class DropZoneSurface extends StatefulWidget {
  const DropZoneSurface({super.key, required this.onAccept, required this.child});
  final ValueChanged<String> onAccept;
  final Widget child;
  @override
  State<DropZoneSurface> createState() => _DropZoneSurfaceState();
}

class _DropZoneSurfaceState extends State<DropZoneSurface> {
  bool _over = false;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final accent = Theme.of(context).colorScheme.primary;
    return DragTarget<String>(
      onWillAcceptWithDetails: (_) { setState(() => _over = true); return true; },
      onLeave: (_) => setState(() => _over = false),
      onAcceptWithDetails: (d) { setState(() => _over = false); widget.onAccept(d.data); },
      builder: (context, _, __) => AnimatedScale(
        scale: (_over && !reduced) ? 1.02 : 1.0,
        duration: reduced ? Duration.zero : spec.move,
        child: DecoratedBox(
          decoration: BoxDecoration(color: _over ? accent.withValues(alpha: 0.08) : Colors.transparent),
          child: widget.child,
        ),
      ),
    );
  }
}
```

## 4. Never

- Never animate layout on every frame while the user drags a desktop window edge.
- Never animate a keyboard focus ring gliding across the screen between controls.
- Never promise Flutter animations on OS-drawn tray menus, share sheets, or separate OS windows.
- Never loop an animation inside a desktop floating utility widget.

## 5. Scope

Applies to Flutter desktop (macOS, Windows, Linux) and pointer-driven web. Desktop has no haptics, tray menus are OS-drawn, and separate OS windows cannot be animated from Flutter.
