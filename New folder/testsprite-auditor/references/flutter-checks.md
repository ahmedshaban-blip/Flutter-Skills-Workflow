# Flutter Audit Reference Checklist

Use this checklist during Step 3 of the `testsprite-auditor` skill when inspecting Flutter codebases.

---

## 1. Context & Async Safety
- [ ] **Async Context Leak**: Verify that `BuildContext` is not used after `await` calls without checking `if (!context.mounted) return;` or checking `mounted` on `StatefulWidget` states.
- [ ] **Unhandled Futures**: Ensure unawaited `Future` calls handle errors or use `.catchError()` / `unawaited()` to prevent unhandled background exceptions.

---

## 2. Resource Management & Memory Leaks
- [ ] **Controller Disposal**: Check that every instantiated controller (`TextEditingController`, `AnimationController`, `ScrollController`, `PageController`, `TabController`) is properly disposed in `dispose()`.
- [ ] **Stream & Listener Subscriptions**: Verify `StreamSubscription` objects and `ChangeNotifier` listeners are cancelled/removed in `dispose()`.
- [ ] **Timer Cleanups**: Ensure active `Timer` instances are cancelled when widgets unmount.

---

## 3. UI, Layout & Responsiveness
- [ ] **Bottom Overflow**: Identify form screens or scrollable layouts lacking `SingleChildScrollView` or `ListView`, which cause `RenderFlex overflowed` yellow-stripes on smaller screens or when the soft keyboard appears.
- [ ] **RTL / Localization Bidi**: Ensure directional spacing uses `EdgeInsetsDirectional` instead of `EdgeInsets.only(left/right)` and `AlignmentDirectional` instead of `Alignment.centerLeft/centerRight` when app supports RTL (Arabic, Hebrew, etc.).
- [ ] **Text Clipping**: Check for `Text` widgets without proper `maxLines` and `overflow: TextOverflow.ellipsis` inside constrained flex layouts.
- [ ] **Hardcoded Screen Dimensions**: Detect static pixel widths/heights that fail on tablet or small mobile viewports (prefer `MediaQuery`, `LayoutBuilder`, or flexible widgets).

---

## 4. Per-Page & Component Performance (Render & Memory)
- [ ] **State Scope & Rebuild Hotspots**: Ensure state management (`Provider`, `Riverpod`, `BlocBuilder`, `GetBuilder`) is scoped to the smallest possible sub-widget rather than rebuilding full screen routes or parent scaffold containers.
- [ ] **Missing `const` Constructors**: Identify static widget subtrees missing `const` modifiers, forcing Flutter framework re-instantiation during ancestor rebuilds.
- [ ] **Heavy Computations in `build()`**: Ensure no data processing, regex matching, date formatting, or sync storage/file operations execute directly inside any `build()` function.
- [ ] **Scroll Jank & List Virtualization**: Ensure lists use `ListView.builder` or `CustomScrollView` with `SliverList` / `SliverGrid` instead of instantiating `ListView(children: [...])` or `Column` inside a scroll view for large datasets.
- [ ] **Offscreen Rasterization & Clipping**: Detect performance-expensive widgets like `Opacity` (prefer `AnimatedOpacity` or `Color.withOpacity`), `BackdropFilter`, `ClipRRect` inside tight scroll lists, or unnecessary `SaveLayer` calls.
- [ ] **Repaint Boundaries**: Ensure complex or frequently animating sub-trees (like custom painter canvases or loaders) are wrapped in `RepaintBoundary` to isolate raster repaint regions.
- [ ] **Image Cache & Memory Pressure**: Verify `Image.network` or `CachedNetworkImage` specify `cacheWidth` and `cacheHeight` constraints to prevent decoded high-resolution images from blowing up RAM on mobile devices.
- [ ] **Isolate Offloading for Heavy Tasks**: Ensure heavy JSON parsing or computational tasks are offloaded to background threads using `compute()` or worker isolates.

---

## 5. Network, Storage & Error Boundaries
- [ ] **API & Repository Exception Handling**: Ensure network repositories wrap API calls (Dio, http) in `try-catch` blocks and expose explicit error states (e.g. `Failure` or `NetworkException`).
- [ ] **Image Fallbacks**: Verify `Image.network` or cached network images provide `errorBuilder` / `placeholder` widgets for gracefully handling broken URLs or offline mode.
- [ ] **Global Error Zone**: Check if `FlutterError.onError` and `PlatformDispatcher.instance.onError` are configured to capture uncaught crashes.

---

## 6. Automated Verification Commands
Run in terminal when auditing Flutter projects:
```bash
# Static analysis
flutter analyze

# Unit & Widget tests
flutter test

# Format check
dart format --output=none --set-exit-if-changed .
```
