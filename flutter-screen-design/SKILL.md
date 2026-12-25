---
name: flutter-motion-design
description: Design and build distinctive, professional Flutter screens with deliberate motion, in three intensity modes (calm, medium, bold). Use when asked to design, restyle, or animate a Flutter screen, dialog, sheet, list, gesture, navigation transition, reveal, media, data display, overlay, scroll, splash, desktop interaction, or accessibility flow; when the UI looks generic or "AI generated"; or when a screen needs transitions, micro-interactions, or a motion audit. Reads existing tokens first, asks at most five questions when missing, and keeps motion at 60fps and leak-free.
---

# Flutter Screen Design

A working method for building Flutter UI that looks designed by a person, not generated, and moves with intent.

## When to use this

- Designing a new screen, sheet, dialog, list, onboarding, empty state or splash.
- Restyling or "polishing" an existing screen, or fixing UI that looks generic.
- Adding animations, transitions, micro-interactions, or a loading/success/error feel.
- Reviewing a screen before delivery for design, motion and performance problems.

Do not use it for pure logic, data, or infrastructure work.

This skill is for Flutter apps on iOS, Android, web, macOS, Windows and Linux. It does not cover visionOS or spatial computing, watchOS, Android home-screen widgets, Live Activities or Apple TV, because Flutter has no runtime on those surfaces. Where a technique needs an OS-drawn surface, the reference says so.

## Non-negotiables

1. **Read the project before you design.** Find the existing tokens first. Full method: `references/design-system.md`.
2. **Never invent a token.** If a colour, type size, spacing step, radius or font is missing from the project, ask. Five questions maximum, asked once, in one message, phrased so they can be asked in Arabic.
3. **One accent colour.** It means "active / now / mine". It is not decoration.
4. **Show before you build a redesign.** For an existing screen or a restyle, show a preview (mockup image, or a single screen built in a scratch route) before rewriting the real screen.
5. **One hero moment per screen.** Motion communicates hierarchy and state change. It never exists to look busy.
6. **Reduced motion always.** Every animation is gated on `MediaQuery.maybeOf(context)?.disableAnimations`.
7. **No jank, no leaks.** Dispose every controller and ticker. Never animate layout. Profile before you claim done.
8. **Arabic and English are both first class.** Real RTL through directional APIs, not mirrored padding hacks.

## Workflow

**0. Scope the screen.** Name the screen, its single job, and where the user arrives from and leaves to. If the request does not make the job obvious, state your reading in one line and continue.

**1. Read the project.** Locate the theme, tokens, fonts and existing components. Build a token sheet (colours, type scale, spacing, radii, elevation, existing motion). Method and grep commands: `references/design-system.md`.

**2. Ask once, only if needed.** Collect every missing token into one message of at most five questions, with your best guess attached to each so a one-word answer is enough. Arabic wording is in `references/design-system.md`. If the answer is "whatever the project does", fall back to the project, not to your taste.

**3. Choose the mode & ask animation pace before building.** Pick `calm`, `medium` or `bold` from the page's job (see the table below), and say which you chose and why in one line. **Before writing or modifying UI code**, explicitly offer the user three animation pace options — **سريع (Fast)**, **متوسط (Medium)**, **بطئ (Slow)** — with what each option changes on the screen's animations and motions:

| الاختيار | الإحساس العام | مدة الدخول / الخروج | وضوح الحركة (Scale / Slide) | متى تختاره؟ |
|---|---|---|---|---|
| **سريع (Fast)** | خفيف وملحوظ — سريع بدون أن يختفي عن العين | ~220–280 ms / 200 ms | حركة خفيفة وواضحة (8 px، scale 0.96) | شاشات استخدام يومي متكرر (إعدادات، قوائم، فورمز) |
| **متوسط (Medium)** | متوازن وواضح — افتراضي احترافي تُشاهَد فيه الحركة بوضوح | ~550–700 ms / 400 ms | حركة واضحة ومتزنة (16 px، scale 0.92) | معظم شاشات التطبيق (الرئيسية، التفاصيل، الـ Dialogs، التنقل) |
| **بطئ (Slow)** | درامي وواضح جدًا للعين — كل مرحلة تتشاف بوضوح | ~850–1100 ms / 500 ms | حركة أوضح (26 px، scale 0.85) + `addPostFrameCallback` عند التشغيل | شاشة البداية (Splash)، Onboarding، لحظات الترحيب أو الإنجاز |

Wait for the user's pick (or use their default if they already specified one) before implementing motion. On launch/first-frame screens (like Splash), always start the `AnimationController` inside `WidgetsBinding.instance.addPostFrameCallback` so native splash / image decoding never swallows the opening frames.

**4. Decide motion per interaction.** Use the decision table in `references/motion.md`: screen transition, list enter, dialog, sheet, expand/collapse, loading, success, error, state change, drag and snap. Take durations, curves, distances and stagger from the mode column, and from motion tokens if the app already has them. Pick the row from the owning reference file in the reference table below.

**5. Build.** Compose from the project's own components where they exist. Implicit animation for one property changing; explicit controller for orchestration, stagger, or interruptible gestures. Rules: `references/performance.md`.

**6. Verify.** Run the performance checks, 0-token widget-test geometry assertions (`getCenter` / `getSize` in RTL and `TextScaler.linear(1.3)` to catch off-center or shrunk `Column` layouts without relying only on `find.text`), then the full checklist in `references/checklist.md`. Profile mode, not debug. Report what you checked.

**7. Report.** Screen, mode, tokens used or asked for, motion applied per interaction, what you verified, and anything you could not verify.

## The three modes

| | Calm (Fast) | Medium (default) | Bold (Slow) |
|---|---|---|---|
| Feel | Reserved & crisp, still visible | Product default. Confident & clearly seen | Expressive, deliberate flourish |
| Enter / exit | 250 / 200 ms | 600 / 400 ms | 950 / 500 ms |
| Curves | easeOutCubic / easeInCubic | easeOutCubic / easeInCubic / easeInOutCubic | easeOutQuint, spring, easeOutBack |
| Travel | 8 px, scale 0.96 | 16 px, scale 0.92 | 26 px, scale 0.85 |
| Stagger | none | 35 ms, max 5 items | 55 ms, max 6 items |
| Overshoot | never | 1.01 on small controls only | 1.05, small elements only |
| Hero / shared element | no | yes, 380 ms | yes, 520 ms, with parallax |
| Total enter sequence | ≤ 450 ms | ≤ 950 ms | ≤ 1400 ms |

Default to **medium** when unsure. Calm suits dense, reading- and data-heavy screens, settings, and anything a professional uses all day. Bold suits onboarding, empty states, completion and celebration, at most once per flow.

Full numbers per interaction: `references/motion.md`.

## References

| File | Read it for |
|---|---|
| `references/design-system.md` | Token discovery, the five questions in Arabic, the design quality rules, anti-slop rules, RTL |
| `references/motion.md` | Interaction → motion decision table, per-mode numbers, curves, springs, stagger, reduced motion, motion tokens |
| `references/performance.md` | 60fps rules, leak rules, what to inspect before saying done |
| `references/checklist.md` | Pre-delivery checklist: architecture, design, motion, performance, a11y, delivery |
| `references/coverage.md` | Inventory map from interaction to owning file |
| `references/gestures.md` | Pinch, drag reorder, sliders, knobs, drag confirm |
| `references/navigation.md` | Material Motion, predictive back, tabs, steppers, carousels |
| `references/reveals.md` | Circular reveal, wipes, 3D flip, paths, shaders |
| `references/media.md` | Thumbnails, image fades, video controls, waveforms, Lottie |
| `references/data-display.md` | Odometer, charts, countdowns, live tickers, sync states |
| `references/overlays.md` | Snackbars, toasts, tooltips, popovers, menus, coach marks |
| `references/scroll.md` | Scroll physics, reveals, parallax, pull-to-refresh, FLIP |
| `references/brand-reveal.md` | Splash choreography, logo reveals, wordmarks, Windows startup |
| `references/desktop.md` | Hover, focus rings, window resize, tray, drops |
| `references/haptics-and-sound.md` | Haptic taxonomy, system sounds, platform guards |
| `references/principles.md` | Nine animation principles with Flutter expressions |
| `references/technique.md` | Technique catalogue from physics to procedural backgrounds |
| `references/accessibility.md` | Screen readers, switch access, D-pad, vestibular safety |
| `references/systems.md` | Motion tokens, choreography tables, platform norms, tests |
| `references/method.md` | Figma conversion, motion specs, audits, AE export |

## Quick anti-slop rules

- Cards with no inner padding, drop shadows everywhere, and a five-colour gradient is the generic look. Prefer space, hairlines and one accent.
- Use the type scale that exists. Never hand-pick `fontSize: 17`.
- Insets come from the spacing scale, not magic numbers.
- One accent, and it is only ever on the active state.
- Text contrast and tap targets (48 dp minimum) are not optional.
- If a decorative element does not carry information, remove it before animating it.
