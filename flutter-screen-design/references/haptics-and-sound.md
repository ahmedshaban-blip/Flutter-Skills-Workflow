# Haptics and sound

Event taxonomy, mode gates, and platform guards for tactile and audio feedback in Flutter apps.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Flutter pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Haptic: selection** | `HapticFeedback.selectionClick()`; picker ticks, segment switches, threshold crossings | Allowed on iOS and Android, reduced: keep | Allowed on iOS and Android, reduced: keep | Allowed on iOS and Android, reduced: keep |
| **Haptic: light** | `HapticFeedback.lightImpact()`; toggles, subtle confirmations, splash settle | Do not use | Allowed on iOS and Android, reduced: keep | Allowed on iOS and Android, reduced: keep |
| **Haptic: medium** | `HapticFeedback.mediumImpact()`; drag-to-confirm threshold, destructive sheet open | Do not use | Allowed on iOS and Android, reduced: keep | Allowed on iOS and Android, reduced: keep |
| **Haptic: heavy** | `HapticFeedback.heavyImpact()`; hard snap, critical confirmation only | Do not use | Do not use | Allowed on iOS and Android, reduced: keep |
| **Haptic: success** | `HapticFeedback.lightImpact()` + optional `SystemSound.play(SystemSoundType.alert)` | `lightImpact` only, reduced: keep | `lightImpact` + visual check, reduced: keep | `lightImpact` + alert if sound on, reduced: keep |
| **Haptic: error** | `HapticFeedback.heavyImpact()` or `vibrate()` + `SystemSound.play(SystemSoundType.alert)` | `lightImpact` only, reduced: keep | `mediumImpact` + alert if sound on, reduced: keep | `heavyImpact` + alert if sound on, reduced: keep |
| **Sound: tap** | `SystemSound.play(SystemSoundType.click)`; off by default | Do not use | Off by default, user opt-in | Off by default, user opt-in |
| **Sound: success** | `SystemSound.play(SystemSoundType.alert)` or asset via `audioplayers`; off by default | Do not use | Off by default, user opt-in | Off by default, user opt-in |
| **Sound: error** | `SystemSound.play(SystemSoundType.alert)` or asset via `audioplayers`; off by default | Do not use | Off by default, user opt-in | Off by default, user opt-in |

## 2. Rules

1. **Events, not durations.** Haptics and sounds carry no duration; fire them at the exact state-change or threshold frame.
2. **Mobile-only haptics.** Guard `HapticFeedback` calls to `TargetPlatform.iOS` and `TargetPlatform.android`; desktop has no haptics and web is a no-op.
3. **Sound off by default.** Ship UI sounds disabled by default and expose an explicit user setting to enable them.
4. **Web gesture gate.** Never play audio on web before a direct user pointer or keyboard gesture.
5. **iOS silent switch.** Always respect the iOS hardware silent switch; never override the audio session category for UI clicks.
6. **Audio package.** `audioplayers`: plays short bundled UI sound assets, which `SystemSound` cannot replace. Add only if the project already ships audio.
7. **Reduced motion.** Keep subtle haptics (`selectionClick`, `lightImpact`) active under `disableAnimations` because tactile confirmation replaces visual bounce.

## 3. Code

### Haptic: selection

```dart
// HapticFeedback - Haptic: selection
void fireSelectionHaptic(TargetPlatform platform) {
  if (platform == TargetPlatform.iOS || platform == TargetPlatform.android) {
    HapticFeedback.selectionClick();
  }
}
```

### Haptic: success

```dart
// HapticFeedback + SystemSound - Haptic: success
void fireSuccessFeedback({
  required TargetPlatform platform,
  required bool soundEnabled,
}) {
  if (platform == TargetPlatform.iOS || platform == TargetPlatform.android) {
    HapticFeedback.lightImpact();
  }
  if (soundEnabled) {
    SystemSound.play(SystemSoundType.alert);
  }
}
```

### Sound: tap

```dart
// SystemSound - Sound: tap
void fireTapSound({required bool soundEnabled, required bool hasUserGesture}) {
  if (!soundEnabled || !hasUserGesture) return;
  SystemSound.play(SystemSoundType.click);
}
```

## 4. Never

- Never fire `HapticFeedback.heavyImpact()` in calm or medium mode for routine taps.
- Never enable UI sounds by default or override the iOS hardware silent switch.
- Never autoplay a sound on web before the user interacts with the page.
- Never fire a haptic on every frame of a drag; fire once at detent or threshold crossings.

## 5. Scope

Haptics apply to iOS and Android only. Desktop has no haptics. On web, `HapticFeedback` is a no-op and audio requires a user gesture first.
