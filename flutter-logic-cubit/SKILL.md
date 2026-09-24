---
name: flutter-logic-cubit
description: Build and change Flutter Cubit logic safely.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, dart, cubit, bloc, tdd]
    related_skills: []
---

# Flutter Logic and Cubit Skill

Change Flutter business logic across domain, data, and presentation layers without breaking established architecture or public contracts. Adapt every change to the repository's current Cubit conventions, packages, and versions; do not impose a preferred architecture or upgrade dependencies as part of the task.

## When to Use

Use this skill for:

- Adding or changing domain rules, use cases, repositories, data sources, mappers, or models.
- Adding or changing Cubit state transitions, commands, derived state, or one-shot effects.
- Connecting API or cache results through repository and use-case boundaries to a Cubit.
- Correcting loading, success, empty, and error behavior where the required behavior is already understood.
- Logic refactors that must preserve observable behavior.

Do not use this skill as a substitute for root-cause debugging when the defect is not yet understood. Use `flutter-debugging` first for uncertain failures, crashes, regressions, races, or environment-specific behavior.

## Non-Negotiable Constraints

- Inspect the affected call and data flow before editing.
- Follow the codebase's current architecture, naming, state shape, dependency injection, error model, and Cubit testing style.
- Keep existing packages and versions unless the user explicitly approves a dependency change.
- Preserve public contracts unless the user explicitly approves a breaking change.
- Make local, task-scoped changes only; do not clean up unrelated code.
- Implement one observable behavior at a time through RED-GREEN-REFACTOR.
- Unit tests must not access the network. Replace API, database, clock, and platform boundaries with the project's existing fakes, mocks, or stubs.
- Keep code, identifiers, comments, tests, and documentation in English.
- Explain user-facing outcomes in Arabic; keep commands, paths, symbols, and error text exact.

## Prerequisites

Before editing, identify:

- The repository instructions and Flutter/Dart toolchain constraints.
- The package versions already pinned in `pubspec.yaml` and lockfiles.
- The affected entry point: widget action, Cubit method, use case, repository, data source, cache, or API client.
- Existing nearby tests and the narrowest command that runs them.
- Current state equality, dependency injection, result/error, cancellation, and side-effect conventions.

Completion criterion: the intended behavior and every affected boundary can be named from caller to terminal data source and back to rendered state or effect.

## Procedure

### 1. Map the Existing Vertical Slice

Read the smallest complete path that owns the behavior:

1. User or lifecycle trigger.
2. Widget listener/builder and Cubit method.
3. Cubit state and equality semantics.
4. Use case or domain service.
5. Repository contract and implementation.
6. Remote/local data source, mapper, cache, and API model as applicable.
7. Existing tests for each touched boundary.

Record concrete symbols rather than architectural guesses. Search for sibling features that solve the same kind of problem and prefer their pattern.

Completion criterion: no planned edit depends on an unread interface, caller, implementation, or state consumer.

### 2. Define One Observable Behavior

State the next change as a single input-to-output example, including:

- Preconditions and input.
- Collaborator result or failure.
- Expected calls and arguments.
- Ordered state transitions.
- Expected one-shot effect, if any.
- Explicit non-events, such as no duplicate request or no repeated navigation.

Separate large work into independently testable vertical slices. Do not combine a new feature, architecture migration, dependency upgrade, and unrelated cleanup.

Completion criterion: the example is precise enough to become one failing test.

### 3. RED — Add the Narrowest Failing Test

Write a test through the layer whose public behavior changes:

- Domain rule: test the entity, value object, or use case directly.
- Repository mapping or policy: test the repository with fake/stub data sources.
- Cubit behavior: test emitted states, collaborator calls, and effects through the Cubit's public method.
- End-to-end presentation behavior: add a widget test only when rendering, listeners, or user interaction is the contract.

Test behavior, not private implementation. Use deterministic inputs. Assert ordered emissions where order matters. Confirm the test fails for the intended missing behavior, not because of setup, fixtures, or an unrelated exception.

Completion criterion: the focused test fails with an assertion that directly describes the required behavior.

### 4. GREEN — Implement the Smallest Vertical Change

Implement only enough production code to pass the failing test. Reuse current abstractions and error mappings. Do not add a package, base class, result type, service locator, stream wrapper, or generalized helper unless the codebase already uses it and the behavior requires it.

Keep contracts stable:

- Do not rename or remove public methods, state fields, constructors, or repository members without approval.
- Do not silently change nullability, default values, error categories, serialization, ordering, pagination, or cache policy.
- If a contract must change, stop and obtain approval before modifying callers.

Completion criterion: the new focused test passes and no unrelated file is changed.

### 5. Model State Transitions Completely

Match the project's established state model while covering all relevant outcomes:

- **Loading:** emit only when the operation actually begins; preserve or clear prior data according to existing feature behavior.
- **Success:** expose the validated domain result and reset stale errors or transient flags as the current model requires.
- **Empty:** represent a valid zero-result outcome distinctly when the UI treats it differently from success or error.
- **Error:** map failures at the owning boundary; retain exact typed failures when the project uses them and avoid leaking transport exceptions into presentation.

Guard against duplicate emissions:

- Do not emit the same state merely to trigger navigation, snackbars, analytics, or dialogs.
- Check state equality and `copyWith` semantics before relying on a transition.
- Keep durable render state separate from one-shot effects when the project already has an effect mechanism.
- When no effect mechanism exists, use the smallest convention-compatible solution; do not introduce application-wide infrastructure for one feature.
- Ensure a listener cannot repeat an effect after rebuild, route restoration, or another unrelated state change.

Completion criterion: tests cover every relevant loading/success/empty/error transition and prove each one-shot effect occurs exactly once.

### 6. Preserve Concurrency Semantics

First determine what the project already does for rapid repeated calls, refreshes, searches, and pagination.

- Use droppable behavior only for operations where additional calls while active must be ignored, and only through an abstraction already used by the project.
- Use restartable behavior only where the newest request supersedes the previous result, and only when the project already supports cancellation or stale-result suppression.
- Do not add Bloc event transformers to a Cubit or introduce a concurrency package solely for this change.
- If the project uses plain Cubit methods, follow its existing in-flight flag, request token, cancellation, or serialization pattern.
- Prevent stale completions from overwriting newer state.

Completion criterion: focused tests cover the relevant overlapping-call case, or the final report states why concurrency is not applicable.

### 7. REFACTOR Under Green Tests

After the behavior passes:

- Remove duplication introduced by the change.
- Improve names and boundaries only within the touched slice.
- Keep public behavior and test outcomes unchanged.
- Avoid speculative generalization and unrelated formatting churn.

Run the focused test after each meaningful refactor.

Completion criterion: focused tests remain green and the diff contains only behavior, tests, and minimal supporting refactor for the requested slice.

### 8. Verify from Narrow to Broad

Run, in order:

1. The single new or changed test.
2. The affected test file or feature test directory.
3. The project's broader Flutter/Dart test command when feasible.
4. The repository's configured static analysis command, normally `flutter analyze` unless project instructions specify another command.
5. Formatting or generated-code checks required by the repository.

Do not change generated files manually. Use the project's existing generator and pinned versions when generation is required.

Completion criterion: all applicable commands pass, or each pre-existing/unrelated failure is reported with the exact command and error.

## Completion Criteria

- [ ] The affected call/data flow was inspected end to end before editing.
- [ ] Existing architecture, Cubit conventions, packages, and versions were preserved.
- [ ] Each logic behavior was developed with a demonstrated RED, then GREEN, then REFACTOR cycle.
- [ ] Tests use no real network, database, clock, or platform dependency.
- [ ] Loading, success, empty, and error paths are correct for the feature.
- [ ] One-shot effects cannot be emitted or handled more than once.
- [ ] Overlapping calls follow existing concurrency conventions and cannot publish stale results.
- [ ] Public contracts remain compatible unless an approved change is documented.
- [ ] The diff is local and contains no unrelated cleanup.
- [ ] Focused tests, broader applicable tests, and static analysis were run.
- [ ] The user-facing report is in Arabic and identifies verified behavior, commands run, and any remaining issue.

## Pitfalls

- Starting from a preferred architecture instead of the repository's actual conventions.
- Testing only the happy path while leaving empty, error, or stale-result behavior implicit.
- Mocking the Cubit itself instead of testing its public method and emitted states.
- Making a state field transient and expecting equality to retrigger an identical effect.
- Using state emissions as an event bus, causing duplicate dialogs, snackbars, navigation, or analytics.
- Adding droppable or restartable behavior without existing project support or a tested semantic need.
- Allowing an older async request to overwrite a newer result.
- Hitting real HTTP services in unit tests.
- Broadening a logic task into package upgrades, generated-code churn, or repository-wide refactoring.
- Claiming success after only the focused test while skipping affected tests and analysis.

## Verification Report

Report to the user in Arabic, concisely:

- The user-visible behavior that changed.
- The root symbols and layers changed.
- The RED test and why it initially failed.
- The exact verification commands and their results.
- Any preserved limitation, approved contract change, or unresolved failure.

Keep code snippets, identifiers, commands, paths, and test names in English exactly as written.
