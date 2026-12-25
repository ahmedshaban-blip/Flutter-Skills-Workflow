# Accessibility

Focus motion, screen readers, switch access, D-pad navigation, vestibular safety, photosensitive limits, reduced transparency, and high contrast.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Screen reader focus** | `Semantics` + `SemanticsService.announce`; `ExcludeSemantics` on decorative motion; no travel | 100 ms fade max, 0 px travel | 100 ms fade max, 0 px travel | 100 ms fade max, 0 px travel |
| **Switch access focus** | No auto-advancing motion while scanning; static targets; highlight appears within `Exit` | 200 ms max highlight, reduced: instant | 400 ms max highlight, reduced: instant | 500 ms max highlight, reduced: instant |
| **D-pad focus** | `FocusTraversalGroup` + `Shortcuts` + `Actions`; `NavigationMode.directional`; 2 px focus ring | 100 ms, scale 1.0 + 2 px ring, reduced: ring only | 120 ms, scale 1.05 + 2 px ring, reduced: ring only | 140 ms, scale 1.08 + 2 px ring, reduced: ring only |
| **Vestibular safety** | Cap parallax at 48 px and zoom at 4x; never combine both in one sequence; no full-viewport motion | Parallax 0, zoom ≤ 2.5x, reduced: none | Parallax ≤ 48 px, zoom ≤ 3x, reduced: none | Parallax ≤ 48 px, zoom ≤ 4x, reduced: none |
| **Photosensitive flashing** | WCAG 2.3.1: max 3 flashes per second, small area only, relative luminance delta < 0.1 | Max 3 Hz, no full-screen flash | Max 3 Hz, no full-screen flash | Max 3 Hz, no full-screen flash |
| **Reduced transparency** | Replace `BackdropFilter` with solid tint at equal contrast; read platform setting plus in-app switch | Solid tint, instant swap | Solid tint, instant swap | Solid tint, instant swap |
| **High contrast** | `MediaQuery.highContrastOf(context)`; thicken hairlines to 1.5 px; replace subtle fades with shape or position cues | 1.5 px hairlines, clear state shapes | 1.5 px hairlines, clear state shapes | 1.5 px hairlines, clear state shapes |

## 2. Rules

1. **Reading order parity.** Keep `Semantics` traversal order aligned with visual order after any animated reorder or reveal.
2. **Hide decorative motion.** Wrap purely decorative spinners, ambient backdrops, and particles in `ExcludeSemantics`.
3. **Switch-access stability.** Pause carousels, tickers, and nudges when `MediaQuery.accessibleNavigationOf(context)` is true so targets never move under the scan cursor.
4. **Directional D-pad guard.** Activate D-pad scale and focus traversal when `MediaQuery.navigationModeOf(context) == NavigationMode.directional` on Android TV.
5. **Vestibular separation.** Never run parallax and zoom in the same transition, and remove both when `disableAnimations` is true.
6. **WCAG 2.3.1 check.** Verify any pulsing or flashing cue stays at or below 3 flashes per second and below a 10% relative luminance jump over a small area.
7. **Transparency fallback.** Flutter exposes no cross-platform `reduceTransparency` flag; bridge the OS flag or provide an in-app switch that swaps `BackdropFilter` for an opaque tint.
8. **High-contrast state cues.** Under `MediaQuery.highContrastOf(context)`, thicken borders to 1.5 px and pair every motion cue with a persistent static state change.
9. **Reduced-motion gate.** See `references/motion.md` §7 for the `disableAnimations` gate.

## 3. Code

### D-pad focus

```dart
// FocusTraversalGroup + Focus - D-pad focus
class TvFocusCard extends StatefulWidget {
  const TvFocusCard({super.key, required this.onSelect, required this.child});
  final VoidCallback onSelect;
  final Widget child;
  @override
  State<TvFocusCard> createState() => _TvFocusCardState();
}

class _TvFocusCardState extends State<TvFocusCard> {
  bool _focused = false;

  @override
  Widget build(BuildContext context) {
    final directional =
        MediaQuery.navigationModeOf(context) == NavigationMode.directional;
    final reduced = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final accent = Theme.of(context).colorScheme.primary;
    return Focus(
      onFocusChange: (f) => setState(() => _focused = f),
      child: AnimatedScale(
        scale: (_focused && directional && !reduced) ? 1.05 : 1.0,
        duration: reduced ? Duration.zero : const Duration(milliseconds: 120),
        child: DecoratedBox(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: _focused ? accent : Colors.transparent,
              width: 2,
            ),
          ),
          child: InkWell(onTap: widget.onSelect, child: widget.child),
        ),
      ),
    );
  }
}
```

### Reduced transparency

```dart
// BackdropFilter fallback - Reduced transparency
class AdaptiveGlassSurface extends StatelessWidget {
  const AdaptiveGlassSurface({
    super.key,
    required this.reduceTransparency,
    required this.child,
  });
  final bool reduceTransparency;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final surface = Theme.of(context).colorScheme.surfaceContainerHigh;
    if (reduceTransparency) {
      return DecoratedBox(decoration: BoxDecoration(color: surface), child: child);
    }
    return ClipRect(
      child: BackdropFilter(
        filter: ui.ImageFilter.blur(sigmaX: 12, sigmaY: 12),
        child: DecoratedBox(
          decoration: BoxDecoration(color: surface.withValues(alpha: 0.72)),
          child: child,
        ),
      ),
    );
  }
}
```

### High contrast

```dart
// MediaQuery.highContrastOf - High contrast
class HighContrastCard extends StatelessWidget {
  const HighContrastCard({super.key, required this.selected, required this.child});
  final bool selected;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final highContrast = MediaQuery.highContrastOf(context);
    final scheme = Theme.of(context).colorScheme;
    final width = highContrast ? 1.5 : 1.0;
    return DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: selected ? scheme.primary : scheme.outlineVariant,
          width: selected ? math.max(width, 2.0) : width,
        ),
      ),
      child: child,
    );
  }
}
```

## 4. Never

- Never ship a full-screen white flash or any pulse above 3 flashes per second.
- Never slide D-pad focus rings across the screen between distant targets.
- Never auto-advance a carousel or nudge a button while switch access is scanning.
- Never leave decorative particle or shimmer layers exposed to screen readers.
- Never combine parallax and zoom in the same transition.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web, desktop, and Android TV. `D-pad focus` targets Android TV only, not Apple TV (tvOS has no Flutter runtime). On web, `disableAnimations` maps reliably to `prefers-reduced-motion`, while `accessibleNavigation` is unreliable.
