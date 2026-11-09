# Flutter Review Guide

Apply these checks only when supported by the changed behavior and repository evidence. Preserve the project's architecture and package versions.

## Correctness and Lifecycle

- Verify null safety, exhaustive states, and error propagation.
- Check `BuildContext` use after async gaps and `mounted` handling.
- Check cancellation, disposal, subscriptions, controllers, focus nodes, animations, and streams.
- Verify Cubit/BLoC events and states cannot race, duplicate, or emit after close.
- Check navigation, restoration, deep links, back behavior, and route arguments.
- Confirm loading, empty, success, partial, retry, and failure states remain reachable and coherent.

## Architecture and Data

- Keep UI, state-management, domain, and data responsibilities within the project's established boundaries.
- Trace model/entity/DTO changes through serialization, adapters, repositories, caches, APIs, tests, and generated code.
- Check persistence migrations, cache invalidation, backward compatibility, idempotency, retries, and offline behavior.
- Flag unexplained dependency or lockfile changes; never upgrade packages during review.

## UI, Accessibility, and Performance

- Check constraints, overflow, text scaling, localization, RTL, safe areas, keyboard insets, and platform differences.
- Verify semantics, labels, focus order, tap targets, contrast assumptions, and disabled/loading behavior.
- Look for excessive rebuilds, unbounded lists, synchronous work on the UI isolate, image/memory pressure, and missing keys where identity matters.
- Do not claim performance defects from preference alone; identify a concrete hot path or lifecycle impact.

## Tests

- Map changed behavior to unit, widget, golden, or integration coverage already used by the repository.
- Missing tests are findings only when a concrete regression path remains unprotected.
- Distinguish pre-existing failures from introduced failures only with evidence.
- Never run remote/shared integration tests without explicit approval for their side effects.

## Deterministic Gates

The engine may run:

```text
dart format --output=none --set-exit-if-changed <changed-dart-files>
flutter analyze --no-pub
flutter test --no-pub
```

For Dart-only packages it may use `dart analyze` and `dart test`. Missing SDKs or packages make the review incomplete; do not install, upgrade, or run `pub get` automatically.
