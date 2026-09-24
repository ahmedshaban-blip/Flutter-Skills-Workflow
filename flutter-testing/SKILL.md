---
name: flutter-testing
description: Test Flutter changes with deterministic risk-based coverage.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, dart, testing, tdd, widgets]
---

# Flutter Testing

Build confidence with test-driven logic changes and risk-based UI coverage. Reuse the project's test architecture and dependencies; do not redesign the test stack or change package versions unless the user explicitly requests it.

## When to Use

- Adding or changing Flutter application behavior.
- Fixing a defect that needs a regression test.
- Adding Cubits, use cases, repositories, widgets, navigation, or platform behavior.
- Deciding whether a change needs unit, widget, golden, or integration coverage.
- Reviewing whether Flutter tests are deterministic and meaningful.

Do not use this skill as a substitute for running the project's quality gates. Testing proves behavior; formatting, analysis, generation checks, and builds are separate gates.

## Non-Negotiable Policy

- Use test-driven development for logic and bug fixes: RED, GREEN, REFACTOR.
- For UI work, choose widget, golden, and integration tests by risk rather than testing every visual detail at every level.
- Prefer many fast unit and widget tests, plus enough integration tests to protect critical user flows.
- Inspect and reuse existing test libraries, mocks, fixtures, fakes, pumps, finders, golden harnesses, and naming conventions.
- Never call a real network service from an automated test.
- Control time, randomness, locale, platform behavior, storage, and other nondeterministic inputs.
- Run every test added or changed. A test that was only written is not verified.
- Keep all changes local. Do not publish packages, deploy builds, update remote goldens, or trigger remote workflows.
- Keep dependency and package versions unchanged unless the user asks for an upgrade.

## Coverage Model

Choose the lowest test level that proves the behavior reliably.

| Risk or behavior | Primary test | Add another level when |
| --- | --- | --- |
| Pure domain logic, validation, transformation | Unit | A public UI flow depends on a wiring boundary |
| Cubit state transitions | Unit or `bloc_test` already used by the project | A widget must react to those states |
| Use case and repository mapping | Unit with fakes or mocks | Serialization or local persistence crosses a real boundary |
| Widget rendering and interaction | Widget | Pixel fidelity is contractually important |
| Stable visual component or screen | Golden | Rendering regressions are costly and the harness is stable |
| Navigation, authentication, checkout, onboarding, or other critical flow | Integration | Never duplicate all lower-level edge cases here |

Do not chase a coverage percentage without a risk argument. Cover successful behavior, important boundaries, failure behavior, and regressions in touched code.

## Procedure

### 1. Discover the Existing Test Stack

Inspect `pubspec.yaml`, repository scripts, test configuration, `test/`, and `integration_test/` before writing a test. Search for the touched type and nearby tests, then identify:

- The canonical Flutter command wrapper, such as plain Flutter, FVM, Melos, or a project script.
- Existing packages such as `flutter_test`, `test`, `bloc_test`, `mocktail`, `mockito`, or a golden toolkit.
- Shared mocks, generated mocks, fixtures, object mothers, fake repositories, dependency overrides, pump helpers, and custom finders.
- Existing conventions for file placement, `group` names, test names, tags, devices, fonts, themes, and golden files.
- Whether code generation is required for mocks and how the project runs it.

**Completion criterion:** the planned test uses the project's existing command, libraries, and helpers; any proposed new dependency is explicitly approved.

### 2. Make a Risk-Based Test Plan

List the changed behaviors and assign each to the lowest sufficient test level. Mark critical flows, failure paths, visual contracts, accessibility-sensitive UI, and platform-specific behavior.

For each planned test, state:

1. The observable behavior it proves.
2. The level at which it will be tested.
3. The controlled dependencies it requires.
4. The failure that would make the test valuable.

**Completion criterion:** every changed behavior has coverage or a written, risk-based reason why automated coverage is not useful.

### 3. Use RED-GREEN-REFACTOR for Logic and Bugs

For each vertical behavior slice:

1. **RED:** write one focused test before production code.
2. Run that test and confirm it fails for the expected missing behavior or reproduced defect, not because of a setup or syntax error.
3. **GREEN:** make the smallest production change that passes the test.
4. Run the focused test again and confirm it passes.
5. **REFACTOR:** improve names or structure without adding behavior, rerunning the relevant tests after each meaningful change.

For a bug fix, the RED failure must reproduce the reported bug. If a new test passes before the fix, strengthen or relocate it until it proves the regression.

**Completion criterion:** recorded command output shows the expected RED failure and subsequent GREEN pass for each logic change or bug fix.

### 4. Test Cubits by Observable State

Use the project's existing `bloc_test` pattern when present; otherwise test the Cubit directly with the existing test package. Cover as applicable:

- Initial state.
- Ordered emitted states for each public action.
- Success, empty, and failure results from dependencies.
- Repeated, concurrent, debounced, or ignored actions when behavior specifies them.
- Equality-sensitive state fields.
- Dependency calls and arguments only when the interaction is part of the contract.

Inject dependencies. Do not wait on real timers or inspect private fields. Close directly created Cubits when the chosen helper does not own their lifecycle.

**Completion criterion:** state expectations are ordered and complete, async work is awaited, and no Cubit, stream, or timer leaks beyond the test.

### 5. Test Use Cases and Repository Mapping

Use cases should prove domain behavior and collaborator contracts. Repository tests should prove boundary translation, including as applicable:

- Request or parameter mapping into the data source.
- DTO, model, and entity mapping in both directions.
- Null, empty, optional, default, and malformed values.
- Data-source exceptions or result types mapped into domain failures.
- Cache, local/remote precedence, pagination, or retry policy when owned by the repository.

Reuse existing mocks, fakes, fixtures, and sample builders. Prefer small in-memory fakes when interaction verification is unnecessary. Do not mock the object under test.

**Completion criterion:** success and material failure mappings are asserted at the public boundary without network, filesystem, or clock nondeterminism.

### 6. Test Widget States and Interactions

Pump the smallest realistic widget tree that preserves required theme, localization, routing, media query, inherited dependencies, and state providers. Cover affected states and actions, including as applicable:

- Loading, content, empty, and error states.
- Tap, drag, scroll, text entry, focus, submit, retry, dismiss, and back behavior.
- Enabled, disabled, selected, validation, and progress behavior.
- Navigation intent and user-visible feedback.
- Semantics or labels for accessibility-sensitive controls.

Drive the widget through public inputs and user actions. Use `pumpAndSettle` only when the animation graph is known to settle; otherwise use bounded, explicit pumps. Avoid assertions on fragile widget-tree structure when text, semantics, keys, state, or callbacks express the contract.

**Completion criterion:** each relevant visible state and interaction is asserted after all scheduled work is deterministically advanced.

### 7. Add Goldens Only for Stable Visual Contracts

Use the project's existing golden harness, fonts, themes, surface sizes, and comparison settings. For high-risk visual changes, cover the meaningful matrix rather than every permutation:

- At least the project-standard compact phone size and one larger relevant size.
- Left-to-right and right-to-left layout when the UI can be localized.
- A larger text scale for layouts sensitive to wrapping or clipping.
- Light and dark themes when both are supported and affected.
- Important states such as populated, empty, error, selected, or disabled.

Freeze animations, time, images, fonts, and asynchronous loading. Review the rendered diff before accepting a new baseline. Never update goldens blindly to make a failure disappear.

**Completion criterion:** each changed baseline was visually inspected, its scenario name identifies size/direction/text scale or state, and the golden test passes with the project command.

### 8. Protect Critical Flows with Integration Tests

Add or update integration coverage only for flows whose cross-layer wiring creates material risk, such as sign-in, onboarding, purchase, primary creation/editing, deep links, or data recovery. Keep the flow narrow:

1. Start from a documented, deterministic state.
2. Replace network and third-party services with the project's approved fake, stub server, emulator, or local test double.
3. Perform actions as a user would.
4. Assert key checkpoints and the final outcome.
5. Clean up state so the test can run independently and repeatedly.

Do not move all edge cases into integration tests. Prove edge cases at unit or widget level and retain integration tests for wiring and critical journeys.

**Completion criterion:** the critical flow passes independently without contacting production or relying on execution order.

### 9. Eliminate Nondeterminism

Control every varying input that can affect results:

- Inject or fake clocks; use fixed dates and explicit time zones.
- Seed or inject random and identifier generation.
- Stub platform channels through supported test bindings and restore handlers during teardown.
- Set locale, text direction, surface size, pixel ratio, theme, and text scale explicitly where relevant.
- Use in-memory storage or isolated temporary state.
- Resolve animations with bounded pumps.
- Stub HTTP at the client or repository boundary and fail the test on unexpected requests.
- Avoid assertions dependent on host order, local files, machine fonts, or wall-clock delays.

**Completion criterion:** repeated local runs produce the same result and tests do not depend on the host machine, test order, or external services.

### 10. Run Every Test and the Relevant Suites

Use the repository's canonical wrapper. Equivalent plain Flutter examples are:

```text
terminal(command="flutter test test/path/to/changed_test.dart")
terminal(command="flutter test test/path/to/changed_test.dart --plain-name 'specific behavior'")
terminal(command="flutter test")
terminal(command="flutter test integration_test/critical_flow_test.dart -d <device>")
```

Run each added or changed test file explicitly, then the containing package or relevant suite. Run the full `flutter test` suite before completion. Run integration tests when they were changed or the affected behavior is a critical flow and a suitable device or target is available. If a required runner is unavailable, report the exact unrun test and blocker; do not claim it passed.

**Completion criterion:** every added or changed test has a recorded passing execution, the full Flutter test suite has run, and any relevant integration test result or blocker is explicit.

## Pitfalls

- **Inventing a parallel test stack:** reuse the project packages and helpers instead of adding a preferred mocking or golden library.
- **Changing package versions incidentally:** do not upgrade dependencies, regenerate lockfiles unnecessarily, or use testing as a reason for unrelated migration.
- **Mocking everything:** excessive interaction assertions couple tests to implementation; use real value objects and focused fakes.
- **Testing only emitted Cubit states:** assert important dependency arguments and failure translation when those are public contracts.
- **Using real network or production services:** speed, data safety, and determinism all fail.
- **Unbounded settling:** repeating animations can make `pumpAndSettle` time out or hide timing assumptions.
- **Blind golden updates:** a passing new baseline can preserve a visual regression.
- **Oversized integration suites:** slow end-to-end coverage should not duplicate unit and widget edge cases.
- **Host-dependent platform tests:** set platform behavior explicitly and restore global overrides in teardown.
- **Claiming unrun tests:** written, compiled, or discovered is not the same as executed and passed.

## Verification

Before reporting completion, verify:

- [ ] Existing test packages, helpers, mocks, fixtures, and commands were inspected and reused.
- [ ] Logic and bug fixes followed RED-GREEN-REFACTOR with the expected failure observed.
- [ ] Cubit tests cover initial and ordered state behavior where Cubits changed.
- [ ] Use case and repository tests cover material success and failure mappings where those boundaries changed.
- [ ] Widget tests cover affected states and user interactions.
- [ ] Goldens, when justified, cover relevant sizes plus RTL and larger text scale where those risks apply.
- [ ] Integration coverage protects each affected critical flow without duplicating lower-level edge cases.
- [ ] Network, time, randomness, locale, platform, storage, and animation behavior are deterministic.
- [ ] Every added or changed test was run and passed.
- [ ] The full `flutter test` suite was run and passed, or exact pre-existing failures and blockers were reported.
- [ ] No dependency versions changed without explicit approval.
- [ ] No remote state was modified.
