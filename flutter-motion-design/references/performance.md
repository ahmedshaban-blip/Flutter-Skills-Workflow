# Performance and leaks

Motion is only finished when it holds the frame budget. Target: build + raster under 8 ms so 60 Hz has headroom and 120 Hz screens still feel right. Measure in **profile** mode, never debug.

## 1. Frame-budget rules

| Rule | Why | Check |
|---|---|---|
| Animate paint-only properties: `Transform` (translate / scale / rotate), `Opacity` / `FadeTransition`, `ClipRect` | These skip layout and rebuild | Look for `width`, `height`, `padding`, `fontSize`, `constraints` inside an `Animated*` widget |
| Never animate layout across a big subtree | Layout runs every frame and can cascade to siblings | `AnimatedContainer` with size changes on a card containing a list = flag |
| Prefer `AnimatedSize` over animating a height constraint | It clips and lays out only its own child | Any `AnimatedContainer(height:)` used as an expander |
| Do not animate `BoxShadow`, `elevation`, `BackdropFilter`, or `ShaderMask` on moving content | Each frame re-rasterises a shadow or a blur | `AnimatedContainer(boxShadow:)`, animated `Material(elevation:)`, blurred `Hero` |
| Keep `Opacity` between 0 and 1 scoped to a small subtree | Opacity forces a `saveLayer` (offscreen buffer) | `Opacity` wrapping a whole screen, or a scrolling list |
| `RepaintBoundary` around the one subtree that animates continuously | Stops repaints from spreading | One per shimmer / spinner / independently moving card, not per list item |
| Never `setState` per frame | Rebuilds the subtree every tick | `setState` inside a ticker, a scroll listener, or an animation callback |
| Drive frames with `AnimatedBuilder` / `ListenableBuilder`, and pass `child:` | The builder re-runs, the child does not rebuild | `AnimatedBuilder` without `child` wrapping static subtrees |
| Scope state rebuilds | `BlocBuilder(buildWhen:)`, `BlocSelector`, `ValueListenableBuilder` | A whole screen rebuilding for one counter |
| `const` widgets and stable keys | Skips rebuilds entirely | Missing `const` in hot lists |
| Long lists: no per-item entrance animation, no controllers per item | 200 controllers = 200 tickers | `AnimationController` inside `itemBuilder` |
| Use `AnimatedList` / `SliverAnimatedList` for insert and remove | Animates only the affected item | Rebuilding the list to fake an insert |
| `TickerMode` for hidden routes and `Offstage`/`IndexedStack` tabs | Offscreen animations should not tick | A looping animation in a non-visible tab |
| Do not build an `AnimationController` in `build` | Recreated on every rebuild; old one leaks | `AnimationController(vsync: this)` outside `initState` |
| Prefer `Transform.scale` over `SizedBox` growth for visual pops | Paint-only | Scale with `alignment` set so the anchor does not jump |
| Text: don't animate `TextStyle` on long text | Relayout + re-shape every frame | `AnimatedDefaultTextStyle` on a paragraph, use fade instead |
| Keep `ImageFiltered` and `BackdropFilter` off moving content | Re-blurs the backing layer every frame | `ImageFiltered` or `BackdropFilter` inside a scrolling list or `Hero` |
| Budget `FragmentShader` to one static or bounded surface | Shader uniforms run on the raster thread per pixel | Full-screen `FragmentShader` animating behind interactive widgets |
| Isolate video textures with `RepaintBoundary` | Video frames decode on an external texture each vsync | Controls rebuilding the `VideoPlayer` widget on every opacity tick |
| Draw particles or waveforms in one `CustomPainter` | One paint pass beats dozens of widget layers | One `AnimatedContainer` per bar or particle |
| Limit per-glyph text animation to 8 glyphs maximum | Each glyph adds a span or `TextPainter` layout | Splitting a sentence or Arabic word into per-glyph widgets |

Implicit vs explicit:

- **Implicit** (`AnimatedContainer`, `AnimatedOpacity`, `AnimatedScale`, `AnimatedSlide`, `AnimatedSwitcher`, `AnimatedSize`, `TweenAnimationBuilder`) for one property changing as the result of state. No controller to own, nothing to leak.
- **Explicit** (`AnimationController` + `CurvedAnimation` + `Interval`) when you need orchestration (stagger, sequence), gesture-driven values, interruption, or `animateWith` springs.
- Do not use `flutter_animate` or `lottie` to replace a two-line implicit animation. Extra dependencies need a reason; say what it is if you add one.

## 2. Leak rules

Every one of these must be disposed or cancelled:

- `AnimationController` (and any `Ticker` you created yourself)
- `ScrollController`, `PageController`, `TabController`, `TextEditingController`, `FocusNode`
- `StreamSubscription`, `Timer`, `AnimationStatusListener` you added, `WidgetsBindingObserver`
- `ChangeNotifier` / `ValueNotifier` you created
- `Bloc` / `Cubit` provided locally (`BlocProvider(create:)` closes it; `BlocProvider.value` does not, close the owner)
- `Ticker` created for a particle or waveform loop
- `StreamSubscription` from an audio or level source
- `TransformationController`

Plus:

- Create controllers in `initState`, dispose in `dispose`, and never keep a `BuildContext` across an `await`: check `if (!mounted) return;` (or `context.mounted`) before using it.
- One `SingleTickerProviderStateMixin` per controller; use `TickerProviderStateMixin` only when a state owns several. A `Single`-mixin state that creates two controllers throws.
- Do not hold a widget or a controller in a static/global or a long-lived singleton "for later".
- Callbacks that capture `State` from a disposed widget are the usual leak: guard with `mounted` and remove listeners you added (`controller.removeListener(fn)`).
- `AnimationController` created with `vsync: this` respects `TickerMode`, so a hidden route stops ticking. A raw `Ticker` you create does not, gate it yourself.
- If the Flutter version in the project exposes leak tracking (`LeakTesting` via `flutter_test` / `package:leak_tracker_flutter_testing`), turn it on for the new widget tests.

## 3. What to inspect before saying it is done

Run these, in this order, and report the result:

1. `flutter analyze`: clean, no new warnings.
2. `flutter test`: the project's tests still pass; new widget tests for the new screen.
3. `flutter run --profile` on a real device or an emulator that is not debug, then DevTools → Performance:
   - record while entering the screen, scrolling the list, opening the sheet/dialog, and completing the action;
   - UI thread frames under 8 ms, raster thread frames under 8 ms;
   - no frame over 16 ms during the enter sequence; no "skipped frames" bursts while scrolling.
4. `PerformanceOverlay` or `debugRepaintRainbowEnabled = true` for one pass: the animated subtree repaints, the rest does not. A rainbow screen means a `RepaintBoundary` is missing.
5. Search for the leak list above: `rg -n "AnimationController|ScrollController|PageController|TextEditingController|FocusNode|StreamSubscription|Timer\(" lib` and confirm each has a matching `dispose`/`cancel`.
6. Confirm every `AnimationController` is inside `initState` or a `create:` callback, and every animation is gated on `MediaQuery.maybeOf(context)?.disableAnimations`.
7. Turn on the device's "remove animations" / reduced-motion setting and walk the screen once: nothing should jump, disappear, or fail to complete.
8. Kill and reopen the screen ten times: memory returns to baseline in DevTools → Memory, and no ticker keeps running (check DevTools → Performance "frames" while idle: it should be quiet).
