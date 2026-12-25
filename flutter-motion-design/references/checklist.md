# Pre-delivery checklist

Run every group. Anything unchecked is either fixed or reported as a known gap, never silently skipped.

## A. Tokens and design source

- [ ] The project's theme, tokens, fonts and shared components were read before designing.
- [ ] Every colour in the new screen traces to `ColorScheme`, a token file, or a `ThemeExtension`.
- [ ] Every size and inset traces to the project's spacing scale.
- [ ] Every text style traces to `textTheme` or the shared text-style file.
- [ ] Radii and elevation match the project's language (hairline vs shadow), consistently.
- [ ] Missing tokens were asked for, once, at most five questions, with a best guess attached.
- [ ] Nothing was invented. If a value came from a fallback the user did not confirm, it is named in the report.

## B. Design quality (anti-slop)

- [ ] One accent colour, and it appears only on active / current / mine states.
- [ ] Text and icons are inset from card and container edges.
- [ ] Cards read as surfaces, not as shadowed boxes floating on a gradient.
- [ ] The screen has a clear hierarchy: one primary action, secondary actions quiet.
- [ ] Fields and summary values are labelled; nothing has to be guessed.
- [ ] Empty, loading, error and success states all exist and are designed.
- [ ] Icons are one family and one optical weight.
- [ ] No decorative element that carries no information.
- [ ] Type scale respected: no ad-hoc `fontSize`, no more than three weights on a screen.
- [ ] Contrast: body text ≥ 4.5:1, large text ≥ 3:1, against the real surface colour.

## C. Bilingual and RTL

- [ ] All user-visible strings come from localisation (ARB), not literals.
- [ ] `EdgeInsetsDirectional` / `AlignmentDirectional` / `BorderRadiusDirectional` used for directional spacing.
- [ ] Directional icons mirror; logos, media and clocks do not.
- [ ] Numbers, code, paths and phone numbers stay LTR inside RTL text.
- [ ] The screen was looked at in Arabic RTL, not only English LTR.
- [ ] Arabic line height is comfortable; nothing clips at `TextScaler.linear(1.3)` in either direction.

## D. Motion

- [ ] One mode chosen (calm / medium / bold) and stated, with a one-line reason.
- [ ] Before implementing or editing a screen, the user was offered Fast / Medium / Slow animation pace with a clear explanation of each choice's effect on durations and motion visibility.
- [ ] Launch/first-frame animations start inside `WidgetsBinding.instance.addPostFrameCallback` so initial rendering never swallows the opening frames.
- [ ] Durations, curves and distances come from the mode column in `motion.md`, or from `MotionSpec`.
- [ ] One hero moment at most, and only if the page's job justifies it.
- [ ] Direction matches meaning: forward goes forward, back goes back, mirrored in RTL.
- [ ] Stagger only on the first screenful, within the mode's cap.
- [ ] Every animation is gated on `MediaQuery.maybeOf(context)?.disableAnimations`.
- [ ] With reduced motion on, every state change still lands, only travel and stagger are dropped.
- [ ] No looping animation except an indeterminate loader, and it stops when content arrives.
- [ ] Custom route transitions return the child unchanged under reduced motion.
- [ ] Reduced motion behaviour is stated per interaction in its owning reference.
- [ ] Splash total timeline respects the mode cap (900 / 1400 / 1900 ms).
- [ ] No looping animation runs outside an indeterminate loader or an explicitly named ambient effect.

## E. Performance

- [ ] No animated layout properties (`width`, `height`, `padding`, `fontSize`, `constraints`) on large subtrees.
- [ ] No animated `BoxShadow`, `elevation`, `BackdropFilter` or `ShaderMask` on moving content.
- [ ] `RepaintBoundary` around the continuously animating subtree only.
- [ ] `AnimatedBuilder` / `ListenableBuilder` used with `child:` where the child is static.
- [ ] No `setState` per frame; no state rebuild wider than the widget that changed.
- [ ] No `AnimationController` inside `build` and none inside `itemBuilder`.
- [ ] Long lists have no per-item entrance animation.
- [ ] Profiled on a real device (`flutter run --profile`): UI and raster frames under 8 ms, no frame over 16 ms during the enter sequence.
- [ ] Repaint pass checked: the animated subtree repaints, the rest does not.

## F. Leaks

- [ ] Every `AnimationController` is created in `initState` / `create:` and disposed.
- [ ] `ScrollController`, `PageController`, `TabController`, `TextEditingController`, `FocusNode` disposed.
- [ ] `StreamSubscription`, `Timer`, `WidgetsBindingObserver`, added listeners removed or cancelled.
- [ ] `BlocProvider(create:)` closes its cubit; any locally created `ChangeNotifier` is disposed.
- [ ] No `BuildContext` used across an `await` without a `mounted` guard.
- [ ] Screen opened and closed ten times: memory back to baseline, no ticker running while idle.

## G. Code rules (the project's own rules win; these are the defaults)

- [ ] Clean Architecture: `domain` / `data` / `presentation`; contracts (abstract classes) live in `domain`, implementations in `data`.
- [ ] Feature-based folders (`lib/features/<feature>/…`), not layer-based (`lib/models`, `lib/screens`, `lib/widgets` at the root).
- [ ] One widget per file. A file named after the widget it holds.
- [ ] No file over 150 lines of code.
- [ ] State management is Cubit only (`flutter_bloc`, sealed state classes). No `Provider`, Riverpod, `ChangeNotifier` or `setState` for app state, `setState` only for purely local, ephemeral widget state.
- [ ] New design constants went into the theme or a feature-level constants file, not inline.
- [ ] Tests: existing tests still pass; new widget tests cover the new screen's states.
- [ ] Geometry assertions in widget test (0-token): centered/full-width screens verify `tester.getCenter(target).dx` matches screen center (`closeTo(..., 1.0)`) and the root `Column` spans the viewport width, in `RTL` with `TextScaler.linear(1.3)` and no overflow.
- [ ] Before any restructuring of existing code, tests that lock in current behaviour were written first.
- [ ] `flutter analyze` clean; `dart format` applied.

## H. Delivery

- [ ] Screenshots of the finished screen in English and Arabic, light and dark if the app has both.
- [ ] A short screen recording or GIF of the motion, if motion was part of the request.
- [ ] The report names: screen, mode, tokens used, tokens asked for, motion per interaction, what was verified, what was not.
- [ ] Known gaps stated plainly, without softening.

## I. Gestures and drag

- [ ] Dragging tracks the pointer 1:1 with zero duration; release uses the mode spring with release velocity.
- [ ] `TransformationController` is disposed and max zoom stays within `MotionSpec.zoomMax` (2.5 / 3 / 4).
- [ ] `ReorderableListView` clamps target index in `onReorder` and keeps drag affordance wiggle to one shot.

## J. Splash and brand reveal

- [ ] Total splash stays within 900 / 1400 / 1900 ms and honours minimum display time (600 / 800 / 1000 ms).
- [ ] Tap after 400 ms skips to the end; ready-timeout at 2000 ms switches to the app's own loading state.
- [ ] Splash reduced motion is a single 100 ms fade of the final composition, under 200 ms total.
- [ ] Windows desktop sets the native window background colour to match the splash background.

## K. Desktop

- [ ] Window resize reflows instantaneously during drag and settles once in `Move` after drag ends.
- [ ] Keyboard focus ring appears within `Exit` duration at 2 px width and 2 px offset, never travelling.
- [ ] OS-drawn surfaces (tray menu, share sheet, separate OS windows) are not faked with Flutter transitions.

## L. Accessibility and safety

- [ ] Screen reader focus uses no travel and `ExcludeSemantics` wraps decorative motion.
- [ ] Switch access and D-pad targets never move under focus or auto-advance while scanning.
- [ ] Parallax (max 48 px) and zoom (max 4x) never run together; no flashing exceeds 3 flashes per second.
- [ ] Reduced transparency swaps `BackdropFilter` for a solid tint; high contrast thickens hairlines to 1.5 px.

## M. Systems and documentation

- [ ] New tokens live in `MotionSpec` with calm, medium and bold consts, `copyWith`, and `lerp`.
- [ ] Widget tests assert a mid-animation frame with `pump(Duration)`, not only `pumpAndSettle`.
- [ ] Any added package is in the approved dependency list with its one-line justification.
