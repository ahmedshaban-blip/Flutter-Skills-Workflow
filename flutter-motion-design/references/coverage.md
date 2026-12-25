# Coverage

Complete inventory map from every motion interaction ID (A1 to I6) to its owning reference file and decision-table row name.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **A1 Pinch and zoom** | `references/gestures.md` | `Pinch and zoom` | `Pinch and zoom` | `Pinch and zoom` |
| **A2 Image open from thumbnail** | `references/media.md` | `Image open from thumbnail` | `Image open from thumbnail` | `Image open from thumbnail` |
| **A3 Drag-to-reorder list** | `references/gestures.md` | `Drag to reorder list` | `Drag to reorder list` | `Drag to reorder list` |
| **A4 Drag-to-reorder grid** | `references/gestures.md` | `Drag to reorder grid` | `Drag to reorder grid` | `Drag to reorder grid` |
| **A5 Reorder placeholder and spring** | `references/gestures.md` | `Reorder placeholder and spring settle` | `Reorder placeholder and spring settle` | `Reorder placeholder and spring settle` |
| **A6 Material container transform** | `references/navigation.md` | `Container transform` | `Container transform` | `Container transform` |
| **A7 Shared axis X** | `references/navigation.md` | `Shared axis X` | `Shared axis X` | `Shared axis X` |
| **A8 Shared axis Y** | `references/navigation.md` | `Shared axis Y` | `Shared axis Y` | `Shared axis Y` |
| **A9 Shared axis Z** | `references/navigation.md` | `Shared axis Z` | `Shared axis Z` | `Shared axis Z` |
| **A10 Fade through** | `references/navigation.md` | `Fade through` | `Fade through` | `Fade through` |
| **A11 Circular reveal** | `references/reveals.md` | `Circular reveal` | `Circular reveal` | `Circular reveal` |
| **A12 Clip-path transition** | `references/reveals.md` | `Clip-path wipe` | `Clip-path wipe` | `Clip-path wipe` |
| **A13 3D flip** | `references/reveals.md` | `3D flip` | `3D flip` | `3D flip` |
| **A14 AnimatedIcon** | `references/reveals.md` | `AnimatedIcon` | `AnimatedIcon` | `AnimatedIcon` |
| **A15 SVG path drawing** | `references/reveals.md` | `SVG path drawing` | `SVG path drawing` | `SVG path drawing` |
| **A16 Number odometer** | `references/data-display.md` | `Number odometer` | `Number odometer` | `Number odometer` |
| **A17 Audio waveform** | `references/media.md` | `Audio waveform` | `Audio waveform` | `Audio waveform` |
| **A18 Voice-level motion** | `references/media.md` | `Microphone level pulse` | `Microphone level pulse` | `Microphone level pulse` |
| **A19 Pull-to-refresh** | `references/scroll.md` | `Pull to refresh` | `Pull to refresh` | `Pull to refresh` |
| **A20 Image fade-in** | `references/media.md` | `Image fade in` | `Image fade in` | `Image fade in` |
| **A21 Blur-up** | `references/media.md` | `Blur up` | `Blur up` | `Blur up` |
| **A22 Snackbar** | `references/overlays.md` | `Snackbar` | `Snackbar` | `Snackbar` |
| **A23 Toast** | `references/overlays.md` | `Toast` | `Toast` | `Toast` |
| **A24 Tooltip** | `references/overlays.md` | `Tooltip` | `Tooltip` | `Tooltip` |
| **A25 Popover** | `references/overlays.md` | `Popover` | `Popover` | `Popover` |
| **A26 Menu** | `references/overlays.md` | `Menu` | `Menu` | `Menu` |
| **A27 Tab content transition** | `references/navigation.md` | `Tab content transition` | `Tab content transition` | `Tab content transition` |
| **A28 Bottom-nav content transition** | `references/navigation.md` | `Bottom nav content transition` | `Bottom nav content transition` | `Bottom nav content transition` |
| **A29 FAB morph** | `references/overlays.md` | `FAB morph` | `FAB morph` | `FAB morph` |
| **A30 Extended FAB** | `references/overlays.md` | `Extended FAB` | `Extended FAB` | `Extended FAB` |
| **A31 Page indicators** | `references/navigation.md` | `Page indicator` | `Page indicator` | `Page indicator` |
| **A32 Carousels** | `references/navigation.md` | `Carousel` | `Carousel` | `Carousel` |
| **A33 Chart and data-viz animation** | `references/data-display.md` | `Chart draw in`, `Chart morph on data change` | `Chart draw in`, `Chart morph on data change` | `Chart draw in`, `Chart morph on data change` |
| **A34 Theme transition light/dark** | `references/navigation.md` | `Theme transition` | `Theme transition` | `Theme transition` |
| **A35 Desktop window resize** | `references/desktop.md` | `Window resize` | `Window resize` | `Window resize` |
| **A36 Keyboard focus** | `references/desktop.md` | `Keyboard focus ring` | `Keyboard focus ring` | `Keyboard focus ring` |
| **A37 Hover cursors** | `references/desktop.md` | `Hover and cursor` | `Hover and cursor` | `Hover and cursor` |
| **A38 Predictive back** | `references/navigation.md` | `Predictive back` | `Predictive back` | `Predictive back` |
| **A39 iOS swipe-back** | `references/navigation.md` | `iOS swipe back` | `iOS swipe back` | `iOS swipe back` |
| **A40 Scroll physics** | `references/scroll.md` | `Scroll physics` | `Scroll physics` | `Scroll physics` |
| **A41 Scroll reveals** | `references/scroll.md` | `Scroll reveal` | `Scroll reveal` | `Scroll reveal` |
| **A42 Deeper parallax** | `references/scroll.md` | `Parallax` | `Parallax` | `Parallax` |
| **A43 Haptics as a taxonomy** | `references/haptics-and-sound.md` | `Haptic: selection`..`Haptic: error` (6 rows) | `Haptic: selection`..`Haptic: error` (6 rows) | `Haptic: selection`..`Haptic: error` (6 rows) |
| **A44 Sound** | `references/haptics-and-sound.md` | `Sound: tap`, `Sound: success`, `Sound: error` | `Sound: tap`, `Sound: success`, `Sound: error` | `Sound: tap`, `Sound: success`, `Sound: error` |
| **A45 Rive and Lottie** | `references/media.md` | `Rive state machine`, `Lottie one-shot`, `Lottie loop` | `Rive state machine`, `Lottie one-shot`, `Lottie loop` | `Rive state machine`, `Lottie one-shot`, `Lottie loop` |
| **B1 Logo path draw** | `references/brand-reveal.md` | `Logo path draw` | `Logo path draw` | `Logo path draw` |
| **B2 Assemble from parts** | `references/brand-reveal.md` | `Logo assemble from parts` | `Logo assemble from parts` | `Logo assemble from parts` |
| **B3 Mask reveal** | `references/brand-reveal.md` | `Logo mask reveal` | `Logo mask reveal` | `Logo mask reveal` |
| **B4 Wipe reveal** | `references/brand-reveal.md` | `Logo wipe reveal` | `Logo wipe reveal` | `Logo wipe reveal` |
| **B5 Shine sweep** | `references/brand-reveal.md` | `Logo shine sweep` | `Logo shine sweep` | `Logo shine sweep` |
| **B6 Scale-in with overshoot and settle** | `references/brand-reveal.md` | `Logo scale-in and settle` | `Logo scale-in and settle` | `Logo scale-in and settle` |
| **B7 Blur to sharp** | `references/brand-reveal.md` | `Logo blur to sharp` | `Logo blur to sharp` | `Logo blur to sharp` |
| **B8 Rotation** | `references/brand-reveal.md` | `Logo rotation` | `Logo rotation` | `Logo rotation` |
| **B9 Y-axis flip** | `references/brand-reveal.md` | `Logo Y-axis flip` | `Logo Y-axis flip` | `Logo Y-axis flip` |
| **B10 Glow or pulse** | `references/brand-reveal.md` | `Logo glow pulse` | `Logo glow pulse` | `Logo glow pulse` |
| **B11 Layered parallax** | `references/brand-reveal.md` | `Logo layered parallax` | `Logo layered parallax` | `Logo layered parallax` |
| **B12 Logo as its own loading indicator** | `references/brand-reveal.md` | `Logo as loading indicator` | `Logo as loading indicator` | `Logo as loading indicator` |
| **B13 Per-glyph or per-word stagger** | `references/brand-reveal.md` | `Wordmark per-glyph stagger` | `Wordmark per-glyph stagger` | `Wordmark per-glyph stagger` |
| **B14 Baseline clip reveal** | `references/brand-reveal.md` | `Wordmark baseline clip` | `Wordmark baseline clip` | `Wordmark baseline clip` |
| **B15 Tracking-in** | `references/brand-reveal.md` | `Wordmark tracking-in` | `Wordmark tracking-in` | `Wordmark tracking-in` |
| **B16 Typewriter** | `references/brand-reveal.md` | `Wordmark typewriter` | `Wordmark typewriter` | `Wordmark typewriter` |
| **B17 Fade with rise and slight tilt** | `references/brand-reveal.md` | `Wordmark fade rise tilt` | `Wordmark fade rise tilt` | `Wordmark fade rise tilt` |
| **B18 Underline draw** | `references/brand-reveal.md` | `Wordmark underline draw` | `Wordmark underline draw` | `Wordmark underline draw` |
| **B19 Staged timeline** | `references/brand-reveal.md` | `Splash staged timeline` | `Splash staged timeline` | `Splash staged timeline` |
| **B20 Splash exit into the header** | `references/brand-reveal.md` | `Splash exit to header` | `Splash exit to header` | `Splash exit to header` |
| **B21 Logo as the Hero** | `references/brand-reveal.md` | `Logo as Hero` | `Logo as Hero` | `Logo as Hero` |
| **B22 Minimum display time and early cancel** | `references/brand-reveal.md` | `Splash minimum display and early cancel` | `Splash minimum display and early cancel` | `Splash minimum display and early cancel` |
| **B23 Logo throb** | `references/brand-reveal.md` | `Logo throb` | `Logo throb` | `Logo throb` |
| **B24 Reduced motion for splash** | `references/brand-reveal.md` | `Splash reduced motion` | `Splash reduced motion` | `Splash reduced motion` |
| **B25 Windows desktop splash** | `references/brand-reveal.md` | `Splash on Windows desktop` | `Splash on Windows desktop` | `Splash on Windows desktop` |
| **B26 Sound or haptic on the logo landing** | `references/brand-reveal.md` | `Splash sound and haptic` | `Splash sound and haptic` | `Splash sound and haptic` |
| **C1 Attention nudge** | `references/overlays.md` | `Attention nudge` | `Attention nudge` | `Attention nudge` |
| **C2 Coach marks and spotlight** | `references/overlays.md` | `Coach marks and spotlight` | `Coach marks and spotlight` | `Coach marks and spotlight` |
| **C3 Drag affordance wiggle** | `references/gestures.md` | `Drag affordance wiggle` | `Drag affordance wiggle` | `Drag affordance wiggle` |
| **C4 FLIP and reflow on filter or reorder** | `references/scroll.md` | `FLIP and reflow` | `FLIP and reflow` | `FLIP and reflow` |
| **C5 Stepper and wizard transitions** | `references/navigation.md` | `Stepper and wizard` | `Stepper and wizard` | `Stepper and wizard` |
| **C6 Slider, knob and drag-to-confirm** | `references/gestures.md` | `Slider drag`, `Knob and dial`, `Drag to confirm` | `Slider drag`, `Knob and dial`, `Drag to confirm` | `Slider drag`, `Knob and dial`, `Drag to confirm` |
| **C7 FAB coordinating with snackbar** | `references/overlays.md` | `FAB with snackbar` | `FAB with snackbar` | `FAB with snackbar` |
| **C8 Video controls show and hide** | `references/media.md` | `Video controls show and hide` | `Video controls show and hide` | `Video controls show and hide` |
| **C9 Countdown and live data ticker** | `references/data-display.md` | `Countdown`, `Live data ticker` | `Countdown`, `Live data ticker` | `Countdown`, `Live data ticker` |
| **C10 Sync and offline indicators** | `references/data-display.md` | `Sync indicator`, `Offline indicator` | `Sync indicator`, `Offline indicator` | `Sync indicator`, `Offline indicator` |
| **C11 Microphone pulse and recording level** | `references/media.md` | `Microphone level pulse` (same row as A18) | `Microphone level pulse` (same row as A18) | `Microphone level pulse` (same row as A18) |
| **C12 Drag-drop between apps and share sheet** | `references/desktop.md` | `Share sheet and cross-app drop` | `Share sheet and cross-app drop` | `Share sheet and cross-app drop` |
| **D1 Tray and floating widget motion** | `references/desktop.md` | `Tray and floating widget` | `Tray and floating widget` | `Tray and floating widget` |
| **D2 Transitions between windows or tabs** | `references/desktop.md` | `Shell window and tab transition` | `Shell window and tab transition` | `Shell window and tab transition` |
| **D3 Dropping a file onto a window** | `references/desktop.md` | `File drop onto window` | `File drop onto window` | `File drop onto window` |
| **E1 Figma Smart Animate to code** | `references/method.md` | `Figma Smart Animate to code` | `Figma Smart Animate to code` | `Figma Smart Animate to code` |
| **E2 Motion spec document** | `references/method.md` | `Motion spec document` | `Motion spec document` | `Motion spec document` |
| **E3 Motion audit of an existing app** | `references/method.md` | `Motion audit` | `Motion audit` | `Motion audit` |
| **E4 Judging whether a motion helped** | `references/method.md` | `Did the motion help` | `Did the motion help` | `Did the motion help` |
| **E5 After Effects export workflow** | `references/method.md` | `After Effects export` | `After Effects export` | `After Effects export` |
| **F1 Focus motion for screen readers** | `references/accessibility.md` | `Screen reader focus` | `Screen reader focus` | `Screen reader focus` |
| **F2 Switch access** | `references/accessibility.md` | `Switch access focus` | `Switch access focus` | `Switch access focus` |
| **F3 D-pad focus on TV** | `references/accessibility.md` | `D-pad focus` | `D-pad focus` | `D-pad focus` |
| **F4 Vestibular safety for parallax and zoom** | `references/accessibility.md` | `Vestibular safety` | `Vestibular safety` | `Vestibular safety` |
| **F5 Photosensitive flashing** | `references/accessibility.md` | `Photosensitive flashing` | `Photosensitive flashing` | `Photosensitive flashing` |
| **F6 Reduced transparency** | `references/accessibility.md` | `Reduced transparency` | `Reduced transparency` | `Reduced transparency` |
| **F7 High contrast** | `references/accessibility.md` | `High contrast` | `High contrast` | `High contrast` |
| **G1 Implicit versus explicit** | `references/technique.md` | `Implicit animation`, `Explicit animation` | `Implicit animation`, `Explicit animation` | `Implicit animation`, `Explicit animation` |
| **G2 Physics** | `references/technique.md` | `Spring`, `Friction`, `Gravity`, `Momentum and fling` | `Spring`, `Friction`, `Gravity`, `Momentum and fling` | `Spring`, `Friction`, `Gravity`, `Momentum and fling` |
| **G3 Curves** | `references/technique.md` | `Curve selection` | `Curve selection` | `Curve selection` |
| **G4 Stagger and choreography** | `references/technique.md` | `Stagger and choreography` | `Stagger and choreography` | `Stagger and choreography` |
| **G5 Layout animation and FLIP** | `references/technique.md` | `Layout animation (FLIP)` | `Layout animation (FLIP)` | `Layout animation (FLIP)` |
| **G6 Clip, mask and wipe** | `references/technique.md` | `Clip mask wipe` | `Clip mask wipe` | `Clip mask wipe` |
| **G7 2D and 3D transforms** | `references/technique.md` | `2D and 3D transforms` | `2D and 3D transforms` | `2D and 3D transforms` |
| **G8 Path drawing and shape morphing** | `references/technique.md` | `Path draw and shape morph` | `Path draw and shape morph` | `Path draw and shape morph` |
| **G9 Shaders and fragment effects** | `references/technique.md` | `Shaders and fragment effects` | `Shaders and fragment effects` | `Shaders and fragment effects` |
| **G10 Particles** | `references/technique.md` | `Particles` | `Particles` | `Particles` |
| **G11 Lottie, Rive, SVG and video** | `references/technique.md` | `Animation assets` | `Animation assets` | `Animation assets` |
| **G12 Text per-glyph, tracking, variable font** | `references/technique.md` | `Text motion` | `Text motion` | `Text motion` |
| **G13 Image blur-up, cross-fade and Ken Burns** | `references/technique.md` | `Image motion` | `Image motion` | `Image motion` |
| **G14 Procedural backgrounds** | `references/technique.md` | `Procedural background` | `Procedural background` | `Procedural background` |
| **H1 Anticipation** | `references/principles.md` | `Anticipation` | `Anticipation` | `Anticipation` |
| **H2 Squash and stretch** | `references/principles.md` | `Squash and stretch` | `Squash and stretch` | `Squash and stretch` |
| **H3 Follow-through and overlapping action** | `references/principles.md` | `Follow-through` | `Follow-through` | `Follow-through` |
| **H4 Arcs** | `references/principles.md` | `Arcs` | `Arcs` | `Arcs` |
| **H5 Slow in and slow out** | `references/principles.md` | `Slow in and slow out` | `Slow in and slow out` | `Slow in and slow out` |
| **H6 Timing and spacing** | `references/principles.md` | `Timing and spacing` | `Timing and spacing` | `Timing and spacing` |
| **H7 Exaggeration** | `references/principles.md` | `Exaggeration` | `Exaggeration` | `Exaggeration` |
| **H8 Secondary action** | `references/principles.md` | `Secondary action` | `Secondary action` | `Secondary action` |
| **H9 Staging** | `references/principles.md` | `Staging` | `Staging` | `Staging` |
| **I1 Motion tokens** | `references/systems.md` | `Motion tokens` | `Motion tokens` | `Motion tokens` |
| **I2 Choreography tables** | `references/systems.md` | `Choreography table` | `Choreography table` | `Choreography table` |
| **I3 Platform conventions** | `references/systems.md` | `Platform conventions` | `Platform conventions` | `Platform conventions` |
| **I4 Motion audits** | `references/systems.md` | `Motion audit table` | `Motion audit table` | `Motion audit table` |
| **I5 Testing motion with goldens and pump** | `references/systems.md` | `Motion test with pump`, `Golden test for motion` | `Motion test with pump`, `Golden test for motion` | `Motion test with pump`, `Golden test for motion` |
| **I6 Figma to code handoff** | `references/systems.md` | `Figma to code handoff` | `Figma to code handoff` | `Figma to code handoff` |

## 2. Rules

1. **Zero timing numbers.** This file maps inventory IDs to files and row names only; timing lives exclusively in the owning reference file.
2. **Exact row parity.** Every row name in column 3 matches a bold row in column 1 of its owning file's `## 1. Decision table`.
3. **Shared rows.** Item C11 shares `Microphone level pulse` with A18 in `references/media.md` and is cross-referenced from `references/overlays.md` §2.
4. **Total count.** All 127 inventory items (A1 to I6) map to 15 owning reference files without omissions.
5. **Single owner.** Each interaction row appears in exactly one decision table across the entire skill.
6. **Reduced motion.** Reduced-motion rules live inside each owning reference file and follow the gate in `references/motion.md` §7.

## 3. Code

### Inventory lookup

```dart
// Map<String, String> - Inventory lookup
const inventoryOwners = <String, String>{
  'A1': 'references/gestures.md',
  'A19': 'references/scroll.md',
  'B19': 'references/brand-reveal.md',
  'F5': 'references/accessibility.md',
};
```

## 4. Never

- Never duplicate timing numbers, curves, or travel distances inside `coverage.md`.
- Never add an interaction row to a reference file without adding its inventory mapping here.
- Never split one inventory ID across two owning files without noting the shared cross-reference.

## 5. Scope

Covers all 127 inventory items across the 15 new area references of this skill.
