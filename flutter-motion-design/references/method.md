# Method

Procedures for converting Figma Smart Animate, writing motion specs, auditing existing apps, judging motion value, and exporting from After Effects.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Figma Smart Animate to code** | Map each Smart Animate pair to one owning reference row; take durations from `MotionSpec`, never from Figma | `MotionSpec.calm` tokens | `MotionSpec.medium` tokens | `MotionSpec.bold` tokens |
| **Motion spec document** | One table: interaction, trigger, mode, duration, curve, travel, reduced motion, owner file; plus `Never` list and token citation | Cites `MotionSpec.calm` | Cites `MotionSpec.medium` | Cites `MotionSpec.bold` |
| **Motion audit** | Grep `lib` for controllers, `Animated*`, `Tween`, `Duration(`; classify `keep` / `quiet` / `remove` with reason | Quiet or remove noise | Keep purposeful moves | Keep one hero per flow |
| **Did the motion help** | Run the 4-question utility test, measure profile frame time before and after, ask user one question | Remove if 4 tests fail | Keep if origin or state reads | Keep if hero justifies cost |
| **After Effects export** | 60 fps, real pixel size, no baked blur or shake, named state artboards, token palette; export Lottie or Rive | Static or Lottie one-shot | Lottie vector / Rive stateful | Lottie vector / Rive stateful |

## 2. Rules

1. **Figma easing map.** Map Figma `Ease Out` to `spec.curveIn`, `Ease In` to `spec.curveOut`, `Ease In And Out` to `Curves.easeInOutCubic`, `Linear` to `Curves.linear` (progress only), and `Gentle`/`Quick`/`Bouncy` springs to `180/30`, `240/26`, `300/20`.
2. **Reject Figma 300 ms.** Figma's 300 ms Smart Animate default is a prototype placeholder, never a production duration to copy.
3. **Motion spec citations.** A motion spec document cites `MotionSpec` field names (such as `spec.enter`, `spec.move`) and never restates raw millisecond tables.
4. **Audit grep command.** Run `rg -n -e AnimationController -e Animated -e Tween -e "Duration\(" lib`, then tabulate file, line, animation, trigger, verdict (`keep`, `quiet`, `remove`), and reason.
5. **Four utility tests.** Ask: does it explain origin, does it explain the change, does it confirm input, and would the screen read identically without it.
6. **Measure and ask once.** Record UI and raster frame time in `flutter run --profile` before and after the change, then ask the user one direct question, not a survey.
7. **After Effects pre-export.** Set 60 fps, real pixel dimensions, zero baked motion blur, zero baked camera shake, named artboards per state, and token-mapped colours.
8. **Export format choice.** Export Lottie JSON for vector UI motion, Rive for interactive state machines, and sprite sheet or video only when neither vector format can express it.
9. **Reduced motion.** Every motion spec document and Figma handoff must record the reduced-motion behaviour for each row before engineering begins.

## 3. Code

### Motion audit

```dart
// Audit classification helper - Motion audit
enum AuditVerdict { keep, quiet, remove }

class MotionAuditEntry {
  const MotionAuditEntry({
    required this.file,
    required this.line,
    required this.animation,
    required this.trigger,
    required this.verdict,
    required this.reason,
  });
  final String file;
  final int line;
  final String animation;
  final String trigger;
  final AuditVerdict verdict;
  final String reason;
}
```

### Figma Smart Animate to code

```dart
// Curve mapping - Figma Smart Animate to code
Curve curveFromFigmaEasing(String figmaEasing, MotionSpec spec) {
  switch (figmaEasing.toLowerCase()) {
    case 'ease out':
      return spec.curveIn;
    case 'ease in':
      return spec.curveOut;
    case 'ease in and out':
      return Curves.easeInOutCubic;
    case 'linear':
      return Curves.linear;
    default:
      return spec.curveIn;
  }
}
```

### Did the motion help

```dart
// Utility check - Did the motion help
bool shouldKeepMotion({
  required bool explainsOrigin,
  required bool explainsChange,
  required bool confirmsInput,
  required bool frameBudgetUnder8ms,
}) {
  final hasJob = explainsOrigin || explainsChange || confirmsInput;
  return hasJob && frameBudgetUnder8ms;
}
```

## 4. Never

- Never copy Figma's default 300 ms duration into a Flutter widget.
- Never bake raster shadows, motion blur, or camera shake into an After Effects export.
- Never export a live text layer with a missing font or a loop longer than 1400 ms from After Effects.
- Never restate `MotionSpec` millisecond numbers inside a feature's motion spec document.
- Never keep a motion that fails all four utility tests or breaks the 8 ms profile frame budget.

## 5. Scope

Everything here applies to a Flutter app on iOS, Android, web and desktop. Audit table schemas and testing helpers live in `references/systems.md`.
