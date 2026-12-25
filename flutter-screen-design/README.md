# flutter-screen-design

An agent skill for designing Flutter screens that look designed by a person and move with intent. Works with any coding agent that reads `SKILL.md`, in any Flutter project.

What it makes an agent do:

1. Read the project first and find the real colour, type, spacing, radius and elevation tokens.
2. Ask at most five questions, once, when a token is missing, instead of inventing one.
3. Choose motion that fits the page, in one of three modes: **calm**, **medium**, **bold**.
4. Build with real Flutter animation APIs and keep 60fps, with no jank and no leaked controllers.
5. Check everything against a pre-delivery checklist that includes the project's code rules, with sensible defaults when it has none.

## What's inside

```
flutter-screen-design/
├── SKILL.md                     # the entry point: when to use, workflow, hard rules, the three modes
├── README.md                    # this file
└── references/
    ├── design-system.md         # token discovery, the five questions (Arabic + English), design quality rules, RTL
    ├── motion.md                # interaction → motion decision table, per-mode numbers, curves, springs, tokens
    ├── performance.md           # 60fps rules, leak rules, what to inspect before saying done
    └── checklist.md             # pre-delivery checklist across design, motion, performance, code rules
    ├── coverage.md              # inventory map from every interaction to its owning reference and row
    ├── gestures.md              # pinch and zoom, drag reorder, sliders, knobs, drag-to-confirm
    ├── navigation.md            # Material Motion, predictive back, iOS swipe-back, tabs, steppers, carousels
    ├── reveals.md               # circular reveal, clip-path wipe, 3D flip, AnimatedIcon, SVG paths
    ├── media.md                 # image open, fades, blur-up, video controls, waveforms, Rive and Lottie
    ├── data-display.md          # number odometer, charts, countdown, live ticker, sync and offline indicators
    ├── overlays.md              # snackbar, toast, tooltip, popover, menu, FAB morph, coach marks
    ├── scroll.md                # scroll physics, scroll reveals, parallax, pull-to-refresh, FLIP reflow
    ├── brand-reveal.md          # splash choreography, logo reveals, wordmarks, Windows first frame
    ├── desktop.md               # hover, keyboard focus, window resize, tray, shell transitions, file drop
    ├── haptics-and-sound.md     # haptic taxonomy, sound events, platform guards
    ├── principles.md            # nine animation principles with Flutter expressions and failure modes
    ├── technique.md             # technique catalogue: physics, curves, clips, transforms, shaders, particles
    ├── accessibility.md         # screen readers, switch access, D-pad, vestibular safety, flashing, contrast
    ├── systems.md               # motion tokens, choreography tables, platform conventions, pump and golden tests
    └── method.md                # Figma Smart Animate to code, motion spec, audit, After Effects export
```

## Install

### OpenCode

Global (all projects):

```bash
mkdir -p ~/.config/opencode/skills
cp -r flutter-screen-design ~/.config/opencode/skills/
```

Per project (if your OpenCode build reads project-scoped skills):

```bash
mkdir -p .opencode/skills
cp -r flutter-screen-design .opencode/skills/
```

Check it is picked up by asking OpenCode to list its skills, or by starting a request with `use flutter-screen-design`.

### Codex

Codex has no fixed skills directory, so the reliable route is a pointer in its instructions file:

```bash
mkdir -p ~/.codex/skills
cp -r flutter-screen-design ~/.codex/skills/
```

Then add this to `~/.codex/AGENTS.md` (or the project's `AGENTS.md`):

```markdown
## Skills
- `~/.codex/skills/flutter-screen-design/SKILL.md`, designing Flutter screens with motion.
  Read it before designing or restyling any Flutter screen, and follow its references.
```

Optional: a slash command. Save this as `~/.codex/prompts/screen-design.md`:

```markdown
Read ~/.codex/skills/flutter-screen-design/SKILL.md and its references, then apply it to: $ARGUMENTS
```

### Antigravity

Antigravity reads workspace rules from `.agent/rules/`. Put the skill in the repo and add a rule that points at it:

```bash
mkdir -p .agent/rules
cp -r flutter-screen-design .agent/
```

`.agent/rules/flutter-screen-design.md`:

```markdown
# Flutter screen design
Before designing, restyling, or animating any Flutter screen, read
`.agent/flutter-screen-design/SKILL.md` and the reference files it points to, and follow them.
```

If your Antigravity build reads rules from a different path, put the same pointer where your rules live. The skill itself does not care where it sits.

### Any other agent

Drop the folder anywhere in the project and reference `SKILL.md` from `AGENTS.md`, `CLAUDE.md`, or the agent's instruction file. Everything the skill needs is inside the folder; there is no build step and no dependency.

## Example invocations

**Calm: a settings screen**

> Use `flutter-screen-design` in calm mode. Design the app's Settings screen: grouped rows, hairlines instead of cards, one accent on the selected value. Read the theme first and ask me before inventing any colour or size.

What the agent does: reads the theme, asks at most five questions if tokens are missing, uses 140 ms fades and no entrance choreography, gates everything on reduced motion, profiles the result.

**Medium: a task list with real motion**

> Use `flutter-screen-design`, medium mode. Build the tasks list: staggered item entrance for the first screenful, a smooth insert and remove with `AnimatedList`, a 220 ms completion check, and a bottom sheet for editing. No jank on a 200-item list.

What the agent does: one controller for the stagger capped at five items, `AnimatedList` for insert/remove, a sheet with its own transition controller, no animation on off-screen items, leak pass on every controller.

**Bold: onboarding**

> Use `flutter-screen-design` in bold mode for onboarding: three steps, one shared-element hero from the mic button, expressive but 60fps, Arabic and English with real RTL.

What the agent does: one hero moment, 320 ms `easeOutQuint` transitions with 55 ms stagger, parallax 0.25, celebrations capped at 800 ms, RTL checked in both languages, profile run reported.

**Arabic prompt**

> استخدم skill `flutter-screen-design` على شاشة الإعدادات، ووضع الحركة كالم. اقرأ الثيم الأول واسألني قبل ما تخترع أي لون أو مقاس.

**Splash reveal (bold)**

> Use `flutter-motion-design` in bold mode for the splash screen: logo path draw, wordmark baseline clip, hero exit into the home header, under 1900 ms total, tap after 400 ms to skip.

**Reorderable list with spring (medium)**

> Use `flutter-motion-design` in medium mode for the queue screen: `ReorderableListView.builder`, lift scale 1.04, spring settle (240 / 26) using release velocity, reduced motion instant swap.

## Changing the default mode

The mode is a theme extension (`MotionSpec` in `references/motion.md`). Register the one you want:

```dart
MaterialApp(
  theme: ThemeData(
    // …existing theme
    extensions: const [MotionSpec.medium],
  ),
)
```

To let the user switch modes in-app, keep a settings value and rebuild the theme with `MotionSpec.calm`, `MotionSpec.medium`, or `MotionSpec.bold`.

## Notes

- The skill is written for Flutter. The design and motion reasoning carries to other stacks, but the API names in `motion.md` and `performance.md` are Flutter's.
- Every animation technique in the references is a real, current Flutter API. Nothing requires a package beyond `flutter_bloc`, which many Flutter projects already use.
- If an agent ignores the skill, it is almost always a path problem: confirm the instruction file points at the actual `SKILL.md` path.
