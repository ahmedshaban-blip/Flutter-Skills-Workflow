# Motion

Motion has three jobs: show where something came from, show what changed, and show that the app heard you. Anything else is decoration, and decoration on a screen you use all day is noise.

Durations below are for the **mode** the screen was designed in. Take them from `MotionSpec` if the app has it (see §6); otherwise hardcode once in a local constants file, never scattered through widgets.

- **Calm**: subtle and short. Motion is felt, not watched.
- **Medium**: the default product feel. Confident, quick, no showboating.
- **Bold**: expressive, with overshoot and stagger, still purposeful and still cheap.

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Screen push / pop** | `PageRouteBuilder` + `FadeTransition` + `SlideTransition`; or `pageTransitionsTheme` | 250 ms, fade + 8 px rise, easeOutCubic; pop 200 ms easeInCubic | 600 ms, fade + 16 px rise, easeOutCubic; pop 400 ms easeInCubic | 950 ms, fade + 26 px + scale 0.85→1, easeOutQuint; pop 500 ms; previous page parallax 0.25 |
| **List item enter** | `FadeTransition` + `SlideTransition` on `Interval` of one controller | 220 ms, fade + 8 px rise, no stagger | 450 ms, fade + 16 px rise, 35 ms stagger, max 5 | 700 ms, fade + 26 px rise + scale 0.92, 55 ms stagger, max 6 |
| **List item remove** | `AnimatedList` / `SliverAnimatedList` `removeItem` | 200 ms fade | 350 ms fade + 12 px slide + size collapse | 480 ms fade + 24 px slide + size collapse |
| **Dialog** | `showGeneralDialog` / `RawDialogRoute` + `FadeTransition` + `ScaleTransition` | 250 ms enter / 200 ms exit, fade + scale 0.96 + 8 px rise, easeOutCubic | 600 ms enter / 400 ms exit, fade + scale 0.92 + 16 px rise, easeOutCubic; barrier 320 ms | 950 ms enter / 500 ms exit, fade + scale 0.85 + 26 px rise, `Curves.easeOutBack`; content stagger 55 ms |
| **Bottom sheet** | `showModalBottomSheet(transitionAnimationController:)` or `DraggableScrollableSheet` | 260 ms enter / 200 ms exit, fade + 8 px slide | 600 ms enter / 400 ms exit, slide from 24 px below, easeOutCubic; barrier fade 320 ms | 950 ms spring (stiffness 240, damping 26) or easeOutQuint; exit 500 ms; barrier 400 ms |
| **Expand / collapse** | `AnimatedSize` or `SizeTransition` + fade for content | 140 ms, easeInOutCubic, content fades in last 40% | 200 ms, easeInOutCubic, content fade 80 ms after start | 260 ms, easeOutQuint, content fade + 4 px rise after 60 ms |
| **Loading (indeterminate)** | `CircularProgressIndicator` / skeleton with `AnimationController.repeat()` | Static progress bar, or a 1200 ms pulse between two neutral tints | 1400 ms shimmer sweep, or spinner at default speed | 1100 ms shimmer + staggered skeleton rows (40 ms) |
| **Success** | `AnimatedSwitcher` to a check + `HapticFeedback.lightImpact()` | Colour change + 150 ms check fade | 220 ms check scale 0.9→1 with slight overshoot 1.05, hold 2 s | 320 ms pop 1.0→1.08→1.0, haptic, one-shot confetti ≤ 800 ms |
| **Error** | `AnimatedSwitcher` + shake `Transform.translate` | 150 ms colour flash only | 180 ms, 3 × 4 px shake, easeInOutCubic | 260 ms, 3 × 8 px shake, banner slides 12 px |
| **State change (toggle, chip, tab, selected row)** | `AnimatedContainer`, `AnimatedAlign`, `AnimatedScale` | 120 ms, colour only | 180 ms, colour + thumb slide, easeOutCubic | 240 ms, thumb slide with 1.03 overshoot on the thumb only |
| **Drag and snap (sheet, dismissible)** | `DraggableScrollableSheet`, `Dismissible`, `AnimationController.animateTo` | Snap 180 ms easeOutCubic; dismiss threshold 0.35 | Snap 220 ms easeOutCubic; threshold 0.35 or velocity 700 | Snap 300 ms spring; threshold 0.30 or velocity 700 |
| **Press / hover (desktop)** | `AnimatedScale` on `Material` states, `MouseRegion` | 80 ms, tint only | 120 ms, scale 0.99 + tint | 160 ms, scale 0.98 + tint |
| **Number or value change** | `AnimatedSwitcher` with keyed text | 120 ms cross-fade | 180 ms fade + 12 px slide | 240 ms fade + 12 px slide, direction follows the sign of the change |
| **Skeleton → content** | `AnimatedSwitcher` | 150 ms fade | 220 ms cross-fade | 300 ms fade + 8 px rise, stagger 40 ms |
| **Shared element** | `Hero` (+ `flightShuttleBuilder` if shapes differ) | Do not use | 240 ms, fade through | 340 ms, with parallax inside the flight |
| **Scroll-linked (collapsing header)** | `SliverAppBar`, `NotificationListener<ScrollNotification>` | No parallax; header just sticks | 200 ms lag, title fades out over 60 px of scroll | Parallax factor 0.3, title fades + 4 px rise |

Caps that hold in every mode: one enter sequence finishes within 450 ms (calm/fast) / 950 ms (medium) / 1400 ms (bold/slow). Nothing loops forever except an indeterminate loader, and it stops the moment content arrives.

## 1.1 Where each interaction lives

| Area | File | Interactions |
|---|---|---|
| Gestures | `references/gestures.md` | Pinch and zoom, Drag to reorder list, Drag to reorder grid, Reorder placeholder and spring settle, Drag affordance wiggle, Slider drag, Knob and dial, Drag to confirm |
| Navigation | `references/navigation.md` | Container transform, Shared axis X, Shared axis Y, Shared axis Z, Fade through, Tab content transition, Bottom nav content transition, Page indicator, Carousel, Theme transition, Predictive back, iOS swipe back, Stepper and wizard |
| Reveals | `references/reveals.md` | Circular reveal, Clip-path wipe, 3D flip, AnimatedIcon, SVG path drawing |
| Media | `references/media.md` | Image open from thumbnail, Audio waveform, Microphone level pulse, Image fade in, Blur up, Rive state machine, Lottie one-shot, Lottie loop, Video controls show and hide |
| Data display | `references/data-display.md` | Number odometer, Chart draw in, Chart morph on data change, Countdown, Live data ticker, Sync indicator, Offline indicator |
| Overlays | `references/overlays.md` | Snackbar, Toast, Tooltip, Popover, Menu, FAB morph, Extended FAB, Attention nudge, Coach marks and spotlight, FAB with snackbar |
| Scroll | `references/scroll.md` | Pull to refresh, Scroll physics, Scroll reveal, Parallax, FLIP and reflow |
| Brand reveal | `references/brand-reveal.md` | Logo path draw, Logo assemble from parts, Logo mask reveal, Logo wipe reveal, Logo shine sweep, Logo scale-in and settle, Logo blur to sharp, Logo rotation, Logo Y-axis flip, Logo glow pulse, Logo layered parallax, Logo as loading indicator, Wordmark per-glyph stagger, Wordmark baseline clip, Wordmark tracking-in, Wordmark typewriter, Wordmark fade rise tilt, Wordmark underline draw, Splash staged timeline, Splash exit to header, Logo as Hero, Splash minimum display and early cancel, Logo throb, Splash reduced motion, Splash on Windows desktop, Splash sound and haptic |
| Desktop | `references/desktop.md` | Window resize, Keyboard focus ring, Hover and cursor, Share sheet and cross-app drop, Tray and floating widget, Shell window and tab transition, File drop onto window |
| Haptics and sound | `references/haptics-and-sound.md` | Haptic: selection, Haptic: light, Haptic: medium, Haptic: heavy, Haptic: success, Haptic: error, Sound: tap, Sound: success, Sound: error |
| Principles | `references/principles.md` | Anticipation, Squash and stretch, Follow-through, Arcs, Slow in and slow out, Timing and spacing, Exaggeration, Secondary action, Staging |
| Technique | `references/technique.md` | Implicit animation, Explicit animation, Spring, Friction, Gravity, Momentum and fling, Curve selection, Stagger and choreography, Layout animation (FLIP), Clip mask wipe, 2D and 3D transforms, Path draw and shape morph, Shaders and fragment effects, Particles, Animation assets, Text motion, Image motion, Procedural background |
| Accessibility | `references/accessibility.md` | Screen reader focus, Switch access focus, D-pad focus, Vestibular safety, Photosensitive flashing, Reduced transparency, High contrast |
| Systems | `references/systems.md` | Motion tokens, Choreography table, Platform conventions, Motion audit table, Motion test with pump, Golden test for motion, Figma to code handoff |
| Method | `references/method.md` | Figma Smart Animate to code, Motion spec document, Motion audit, Did the motion help, After Effects export |

## 2. Picking motion for the page

Match motion to what the screen is for, then apply the mode.

| Page job | Default mode | Allowed moments |
|---|---|---|
| Settings, forms, dense lists, data tables | Calm | Field focus tint, save confirmation, error flash. No entrance choreography. |
| Reading / notes / detail view | Calm | Route transition, expanding rows, selection. |
| Primary task screen (create, edit, send) | Medium | Staggered entrance (max 5), success feedback, list insert/remove. |
| Dashboard / overview | Medium | Value change, card entrance stagger once, skeleton → content. |
| Onboarding, empty state, first run | Bold | One hero moment: shared element, staged entrance, completion celebration. |
| Completion, achievement, publish | Bold | Celebration allowed, once, ≤ 800 ms, skippable by tapping. |

Rules:

- **One hero per screen.** If two things compete for attention, neither reads.
- **Direction carries meaning.** Push goes forward (right→left in LTR, mirrored in RTL). Pop goes back. Do not animate a forward action with a backward direction.
- **Distance follows hierarchy.** A dialog (near) moves less than a page (far).
- **Never animate a change the user did not cause** without a reason (arrival of data, a background sync), and then use the quietest option in the mode.

## 3. Curve vocabulary

| Curve | Use for |
|---|---|
| `Curves.easeOutCubic` | Entrances, anything arriving on screen (fast start, soft landing) |
| `Curves.easeInCubic` | Exits, anything leaving |
| `Curves.easeInOutCubic` | Moves, size changes, reordering |
| `Curves.easeOutQuint` | Bold entrances; long travel |
| `Curves.easeOutBack` | Small elements only: badges, checks, chips. Overshoot grows with travel, never on full-screen content |
| `Curves.elasticOut`, `Curves.bounceOut` | Almost never. A playful single element at most, and never on a control the user must hit |
| `Curves.linear` | Progress bars and spinners only |
| `Curves.fastOutSlowIn` | Material-standard moves when the project already uses Material defaults |
| `Interval(begin, end, curve:)` | Stagger and sequenced phases on one controller |

## 4. Springs

Use a spring when the motion must react to a gesture (drag release, sheet snap, interruptible expand). `Curves.easeOutBack` is a cheap approximation for non-gesture cases; do not mix the two in one sequence.

```dart
controller.animateWith(
  SpringSimulation(
    const SpringDescription(mass: 1, stiffness: 240, damping: 26),
    0,   // start
    1,   // end
    0,   // initial velocity
  ),
);
```

Stiffness/damping by mode: calm 180 / 30 (soft, no overshoot), medium 240 / 26 (tiny overshoot), bold 300 / 20 (visible overshoot). Pass the release velocity from a drag into `animateWith` so the snap continues the gesture instead of restarting it.

## 5. Stagger

One controller drives the whole sequence. Do not create a controller per item.

```dart
// 30 ms apart in medium, 55 ms in bold, none in calm.
final start = math.min(index * 0.08, 0.5);
final anim = CurvedAnimation(
  parent: controller,
  curve: Interval(start, 1, curve: Curves.easeOutCubic),
);

return FadeTransition(
  opacity: anim,
  child: SlideTransition(
    position: Tween(begin: const Offset(0, 0.04), end: Offset.zero).animate(anim),
    child: child,
  ),
);
```

Stagger only the first screenful. Items below the fold appear without animation, and long lists never animate at all (§ `performance.md`).

## 6. Motion tokens

Put the mode in the theme so one switch changes the whole app, and so a screen never hardcodes a duration.

```dart
@immutable
class MotionSpec extends ThemeExtension<MotionSpec> {
  const MotionSpec({
    required this.enter,
    required this.exit,
    required this.move,
    required this.curveIn,
    required this.curveOut,
    required this.distance,
    required this.scaleFrom,
    required this.stagger,
    required this.maxStaggered,
    required this.zoomMax,
    required this.reveal,
    required this.flip,
    required this.splashTotal,
    required this.splashMinDisplay,
    required this.loopPeriod,
    required this.glyphStagger,
    required this.parallaxFactor,
  });

  final Duration enter;
  final Duration exit;
  final Duration move;
  final Curve curveIn;
  final Curve curveOut;
  final double distance;
  final double scaleFrom;
  final Duration stagger;
  final int maxStaggered;
  final double zoomMax;
  final Duration reveal;
  final Duration flip;
  final Duration splashTotal;
  final Duration splashMinDisplay;
  final Duration loopPeriod;
  final Duration glyphStagger;
  final double parallaxFactor;

  static const calm = MotionSpec(
    enter: Duration(milliseconds: 250),
    exit: Duration(milliseconds: 200),
    move: Duration(milliseconds: 220),
    curveIn: Curves.easeOutCubic,
    curveOut: Curves.easeInCubic,
    distance: 8,
    scaleFrom: 0.96,
    stagger: Duration.zero,
    maxStaggered: 1,
    zoomMax: 2.5,
    reveal: Duration(milliseconds: 375),
    flip: Duration(milliseconds: 375),
    splashTotal: Duration(milliseconds: 900),
    splashMinDisplay: Duration(milliseconds: 600),
    loopPeriod: Duration(milliseconds: 1400),
    glyphStagger: Duration(milliseconds: 20),
    parallaxFactor: 0,
  );

  static const medium = MotionSpec(
    enter: Duration(milliseconds: 600),
    exit: Duration(milliseconds: 400),
    move: Duration(milliseconds: 320),
    curveIn: Curves.easeOutCubic,
    curveOut: Curves.easeInCubic,
    distance: 16,
    scaleFrom: 0.92,
    stagger: Duration(milliseconds: 35),
    maxStaggered: 5,
    zoomMax: 3,
    reveal: Duration(milliseconds: 900),
    flip: Duration(milliseconds: 600),
    splashTotal: Duration(milliseconds: 1400),
    splashMinDisplay: Duration(milliseconds: 800),
    loopPeriod: Duration(milliseconds: 1400),
    glyphStagger: Duration(milliseconds: 20),
    parallaxFactor: 0.15,
  );

  static const bold = MotionSpec(
    enter: Duration(milliseconds: 950),
    exit: Duration(milliseconds: 500),
    move: Duration(milliseconds: 450),
    curveIn: Curves.easeOutQuint,
    curveOut: Curves.easeInCubic,
    distance: 26,
    scaleFrom: 0.85,
    stagger: Duration(milliseconds: 55),
    maxStaggered: 6,
    zoomMax: 4,
    reveal: Duration(milliseconds: 1400),
    flip: Duration(milliseconds: 950),
    splashTotal: Duration(milliseconds: 1900),
    splashMinDisplay: Duration(milliseconds: 1000),
    loopPeriod: Duration(milliseconds: 1400),
    glyphStagger: Duration(milliseconds: 20),
    parallaxFactor: 0.3,
  );

  @override
  MotionSpec copyWith({
    Duration? enter,
    Duration? exit,
    Duration? move,
    Curve? curveIn,
    Curve? curveOut,
    double? distance,
    double? scaleFrom,
    Duration? stagger,
    int? maxStaggered,
    double? zoomMax,
    Duration? reveal,
    Duration? flip,
    Duration? splashTotal,
    Duration? splashMinDisplay,
    Duration? loopPeriod,
    Duration? glyphStagger,
    double? parallaxFactor,
  }) {
    return MotionSpec(
      enter: enter ?? this.enter,
      exit: exit ?? this.exit,
      move: move ?? this.move,
      curveIn: curveIn ?? this.curveIn,
      curveOut: curveOut ?? this.curveOut,
      distance: distance ?? this.distance,
      scaleFrom: scaleFrom ?? this.scaleFrom,
      stagger: stagger ?? this.stagger,
      maxStaggered: maxStaggered ?? this.maxStaggered,
      zoomMax: zoomMax ?? this.zoomMax,
      reveal: reveal ?? this.reveal,
      flip: flip ?? this.flip,
      splashTotal: splashTotal ?? this.splashTotal,
      splashMinDisplay: splashMinDisplay ?? this.splashMinDisplay,
      loopPeriod: loopPeriod ?? this.loopPeriod,
      glyphStagger: glyphStagger ?? this.glyphStagger,
      parallaxFactor: parallaxFactor ?? this.parallaxFactor,
    );
  }

  @override
  MotionSpec lerp(ThemeExtension<MotionSpec>? other, double t) {
    if (other is! MotionSpec) return this;
    return t < 0.5 ? this : other;
  }
}

// Register once:
// ThemeData(extensions: const [MotionSpec.medium])

// Read anywhere:
final motion = Theme.of(context).extension<MotionSpec>() ?? MotionSpec.medium;
```

If the project has no theme extension yet, adding `MotionSpec` is the smallest change that keeps motion consistent; mention it in the report.

## 7. Reduced motion

Every animation is gated. This is not optional and not a nice-to-have.

```dart
Duration motionDuration(BuildContext context, Duration d) {
  final reduce = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
  return reduce ? Duration.zero : d;
}
```

- When reduced: keep the state change, drop the travel, the scale, the stagger and the loop. Fade or instant switch instead.
- `PageRouteBuilder` and custom route transitions do **not** honour the flag automatically, check it inside `transitionsBuilder` and return the child unchanged.
- Also respect `MediaQuery.of(context).accessibleNavigation` for auto-playing carousels and long decorative loops.
- Indeterminate loaders may keep a static indicator instead of a spinner when reduced motion is on.
- Every new reference file states its own reduced-motion behaviour in its Rules section, and the gate stays this one.

## 8. Never

- Animate `width`, `height`, `padding`, `fontSize`, `constraints`, or a `BoxShadow`/`elevation` across a large subtree. Layout or a shadow re-raster every frame.
- Use `setState` to drive a per-frame value.
- Create an `AnimationController` in `build`, or one per list item.
- Animate more than one hero moment, or animate a screen the user opens fifty times a day.
- Stagger a list longer than a screenful, or animate items while scrolling.
- Use `Curves.elasticOut` on a button, a checkbox, or anything the user must hit precisely.
- Loop a decorative animation behind content, especially with a `BackdropFilter`.
- Leave an animation running when the route is not visible (Flutter's `TickerMode` handles controller tickers, but hand-built `Ticker`s and `Timer`s do not).
- Mix a `SpringSimulation` and `Curves.easeOutBack` inside one animation sequence.
- Ship a flashing animation above 3 flashes per second or a full-screen white flash.
- Hardcode a duration literal in a widget when `MotionSpec` already defines the token.
