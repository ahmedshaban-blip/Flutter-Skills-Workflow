# Overlays

Timing, anchors, and Flutter patterns for snackbars, toasts, tooltips, popovers, menus, FAB morphs, attention nudges, and coach marks.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Snackbar** | `ScaffoldMessenger.showSnackBar` with `SnackBarBehavior.floating`; replace active bar rather than queue | 250 ms in, 4000 ms hold, 200 ms out, reduced: 100 ms fade | 600 ms in, 4000 ms hold, 400 ms out, reduced: 100 ms fade | 950 ms in, 4000 ms hold, 500 ms out, reduced: 100 ms fade |
| **Toast** | `OverlayPortal` + `AnimatedSlide` + `AnimatedOpacity`; Flutter has no built-in toast; no package | 250 ms in, 2000 ms hold, 200 ms out, reduced: 100 ms fade | 600 ms in, 3000 ms hold, 400 ms out, reduced: 100 ms fade | 950 ms in, 4000 ms hold, 500 ms out, reduced: 100 ms fade |
| **Tooltip** | `Tooltip(waitDuration: Duration(milliseconds: 500), showDuration: Duration(milliseconds: 1500))`; hover desktop, long press touch | 250 ms fade, reduced: instant show | 600 ms fade, reduced: instant show | 950 ms fade, reduced: instant show |
| **Popover** | `MenuAnchor` or `OverlayPortal` + `CompositedTransformTarget` and `CompositedTransformFollower`; scale 0.96 to 1 from anchor | 250 ms in, 200 ms out, reduced: 100 ms fade | 600 ms in, 400 ms out, reduced: 100 ms fade | 950 ms in, 500 ms out, reduced: 100 ms fade |
| **Menu** | `MenuAnchor` + `MenuItemButton`, or `PopupMenuButton`; per-item stagger only in bold, max 5 items | 250 ms `easeOutCubic`, reduced: 100 ms fade | 600 ms `easeOutCubic`, reduced: 100 ms fade | 950 ms `easeOutQuint` + 55 ms stagger max 5, reduced: 100 ms fade |
| **FAB morph** | FAB to extended FAB uses `AnimatedSize` + `AnimatedSwitcher` in `Move`; FAB to page uses `Container transform` | 220 ms `easeInOutCubic`, reduced: instant swap | 320 ms `easeInOutCubic`, reduced: instant swap | 450 ms `easeInOutCubic`, reduced: instant swap |
| **Extended FAB** | Label fades while surface grows via `AnimatedSize` in `Move`; icon stays fixed | 220 ms `easeInOutCubic`, reduced: instant swap | 320 ms `easeInOutCubic`, reduced: instant swap | 450 ms `easeInOutCubic`, reduced: instant swap |
| **FAB with snackbar** | `Scaffold` lifts FAB automatically; hand-animate lift by `Travel` in `Move` only outside `Scaffold` | 220 ms, 8 px lift, reduced: instant lift | 320 ms, 16 px lift, reduced: instant lift | 450 ms, 26 px lift, reduced: instant lift |
| **Attention nudge** | One shot, 2 cycles, 4 px translate or 1.02 scale, once per session; stops on first touch | 600 ms once, reduced: Do not use | 700 ms once, reduced: Do not use | 800 ms once, reduced: Do not use |
| **Coach marks and spotlight** | `OverlayPortal` + `CustomPainter` scrim via `Path.combine(PathOperation.difference, screen, hole)`; target tracked by `GlobalKey` | 375 ms reveal, reduced: 100 ms fade | 900 ms reveal, reduced: 100 ms fade | 1400 ms reveal, reduced: 100 ms fade |

## 2. Rules

1. **Single snackbar.** Call `ScaffoldMessenger.of(context).hideCurrentSnackBar()` before showing the next so snackbars replace instead of stacking.
2. **Zero-package toast.** Build toasts from `OverlayPortal`, `AnimatedSlide`, and `AnimatedOpacity`; do not add a third-party toast package.
3. **Anchor origin.** Set `Transform.scale(alignment:)` on a popover to match the anchor edge so it grows out of the trigger.
4. **Menu stagger cap.** Stagger menu items in bold mode only, capped at 5 items; calm and medium open the whole menu together.
5. **Stable FAB Hero tag.** Keep the FAB `Hero` tag constant across routes when morphing to a page; see `references/navigation.md` §1 for `Container transform`.
6. **Fixed extended-FAB icon.** Keep the leading icon anchored while `AnimatedSize` expands the label so the icon never slides sideways.
7. **Coach-mark focus.** Highlight one target at a time, measure its rect via `GlobalKey` and `RenderBox.localToGlobal`, and dismiss on outside tap.
8. **Microphone coach mark.** When a coach mark points at a recording button, see `references/media.md` §1 for `Microphone level pulse`.
9. **Reduced motion.** Under `disableAnimations`, drop `Attention nudge` completely, replace slides and spotlight reveals with a 100 ms fade, and switch FAB labels instantaneously.
10. **Existing dialogs and sheets.** See `references/motion.md` §1 for `Dialog` and `Bottom sheet`.

## 3. Code

### Toast

```dart
// OverlayPortal - Toast
class ToastOverlay extends StatelessWidget {
  const ToastOverlay({
    super.key,
    required this.controller,
    required this.visible,
    required this.message,
    required this.child,
  });
  final OverlayPortalController controller;
  final bool visible;
  final String message;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    return OverlayPortal(
      controller: controller,
      overlayChildBuilder: (_) => Align(
        alignment: Alignment.bottomCenter,
        child: AnimatedSlide(
          offset: (visible || reduced) ? Offset.zero : const Offset(0, 0.2),
          duration: reduced ? Duration.zero : (visible ? spec.enter : spec.exit),
          child: AnimatedOpacity(
            opacity: visible ? 1 : 0,
            duration: reduced ? const Duration(milliseconds: 100) : spec.enter,
            onEnd: () { if (!visible) controller.hide(); },
            child: Material(borderRadius: BorderRadius.circular(8), child: Padding(padding: const EdgeInsets.all(12), child: Text(message))),
          ),
        ),
      ),
      child: child,
    );
  }
}
```

### Extended FAB

```dart
// AnimatedSize + AnimatedSwitcher - Extended FAB
class MorphingFab extends StatelessWidget {
  const MorphingFab({
    super.key,
    required this.extended,
    required this.icon,
    required this.label,
    required this.onPressed,
  });
  final bool extended;
  final Widget icon;
  final Widget label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final spec = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final duration = reduced ? Duration.zero : spec.move;
    return FloatingActionButton.extended(
      onPressed: onPressed,
      icon: icon,
      label: AnimatedSize(
        duration: duration,
        curve: Curves.easeInOutCubic,
        alignment: AlignmentDirectional.centerStart,
        child: AnimatedSwitcher(
          duration: duration,
          child: extended ? label : const SizedBox.shrink(),
        ),
      ),
    );
  }
}
```

### Coach marks and spotlight

```dart
// CustomPainter + Path.combine - Coach marks and spotlight
class SpotlightPainter extends CustomPainter {
  SpotlightPainter({required this.hole, required this.scrimColor, this.radius = 12});
  final Rect hole;
  final Color scrimColor;
  final double radius;

  @override
  void paint(Canvas canvas, Size size) {
    final screen = Path()..addRect(Offset.zero & size);
    final cutout = Path()
      ..addRRect(RRect.fromRectAndRadius(hole, Radius.circular(radius)));
    final combined = Path.combine(PathOperation.difference, screen, cutout);
    canvas.drawPath(combined, Paint()..color = scrimColor);
  }

  @override
  bool shouldRepaint(SpotlightPainter old) =>
      old.hole != hole || old.scrimColor != scrimColor;
}
```

## 4. Never

- Never queue multiple snackbars behind one another; replace the active snackbar.
- Never add a third-party package solely to render a toast.
- Never animate `AnimatedContainer(width:)` to grow an extended FAB; use `AnimatedSize`.
- Never loop an `Attention nudge` or keep it running after the user touches the target.
- Never spotlight two targets simultaneously inside one coach-mark scrim.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Dialogs and bottom sheets belong in `references/motion.md` §1.
