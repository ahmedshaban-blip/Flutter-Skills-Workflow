---
name: flutter-debugging
description: Debug Flutter defects with reproducible root-cause fixes.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, dart, debugging, cubit, testing]
    related_skills: []
---

# Flutter Debugging Skill

Debug Flutter defects by reproducing the exact failure, tracing it across architectural boundaries, proving the root cause, and locking the fix with a regression test. Adapt to the repository's current architecture, Cubit conventions, packages, versions, and test tooling; do not turn a bug fix into a migration or cleanup project.

## When to Use

Use this skill for:

- Crashes, exceptions, assertion failures, hangs, and incorrect UI behavior.
- Cubit state-ordering, duplicate-effect, stale-result, and concurrency defects.
- API, cache, repository, use-case, mapping, serialization, and widget integration failures.
- Test regressions, analyzer failures, and bugs introduced by recent changes.
- Intermittent or environment-specific Flutter defects that need a controlled repro.

For a behavior change whose cause and desired design are already understood, use `flutter-logic-cubit` after confirming the existing call/data flow.

## Non-Negotiable Constraints

- Obtain an exact reproduction and the full error before proposing a fix.
- Inspect the affected flow and recent diff before editing.
- Form falsifiable hypotheses and test them one at a time.
- Fix the root cause at the boundary that owns it; do not suppress symptoms.
- Add a failing regression test before production changes whenever the defect is testable.
- Make one behavioral change at a time through RED-GREEN-REFACTOR.
- Preserve public contracts unless the user explicitly approves a breaking change.
- Keep current packages and versions unless a dependency change is explicitly approved.
- Unit tests must not use the network or other uncontrolled external services.
- Keep changes local to the defect; do not perform unrelated cleanup.
- Keep code, identifiers, comments, tests, and documentation in English.
- Explain user-facing findings and results in Arabic; preserve commands, paths, symbols, stack traces, and error text exactly.

## Evidence to Collect

Before editing, capture:

- Exact reproduction steps, starting state, input, expected result, and actual result.
- Frequency: always, intermittent, device-specific, build-mode-specific, or timing-dependent.
- Full error text and untrimmed stack trace, including the first application frame and chained causes.
- Relevant logs, HTTP status and sanitized payload shape, state sequence, and test output.
- Flutter/Dart versions and the repository's pinned dependency versions when environment-sensitive.
- The current working diff and recent history for affected files.
- The narrowest known good and failing cases.

Remove secrets and personal data from captured evidence. Do not paraphrase an exception before preserving its exact text.

Completion criterion: another developer could follow the recorded steps and observe the same failure or a documented intermittent signal.

## Procedure

### 1. Reproduce the Exact Failure

Run the smallest deterministic path that exhibits the bug. Prefer an existing failing test; otherwise reproduce through the narrowest feature, widget, Cubit method, repository call, or parser entry point.

For intermittent defects, control one source of nondeterminism at a time:

- Fixed clock and timezone.
- Deterministic scheduler or awaited futures.
- Controlled response ordering.
- Fixed locale, text scale, screen size, platform, and build mode.
- Stable fixture payloads and cache contents.

Do not change production code while trying to reproduce.

Completion criterion: the failure is repeatable, or its intermittency is measured with a repeatable harness and captured evidence.

### 2. Read the Full Error and Locate the First Bad Boundary

Read the complete stack trace and follow the first relevant application frame both upward to its caller and downward to its dependencies. Distinguish where the failure is observed from where invalid data or state first enters the system.

Classify the affected path across these boundaries:

1. **API/client:** request construction, status handling, transport exceptions, response shape.
2. **Cache/data source:** keying, freshness, persistence, fallback, null or corrupt data.
3. **Repository:** source selection, mapping, policy, failure translation.
4. **Use case/domain:** validation, invariants, orchestration, business rule.
5. **Cubit:** command lifecycle, async ordering, state equality, transitions, effects.
6. **Widget:** trigger timing, provider scope, listener/build conditions, rendering.

Completion criterion: the first boundary that violates an explicit contract is identified, not merely the final widget or line that crashes.

### 3. Inspect Recent Changes and Existing Conventions

Review the current diff and recent changes touching the failing symbols, data shape, dependencies, generated code, and tests. Treat recency as evidence, not proof.

Also inspect nearby working features and tests to learn the repository's current conventions for:

- Results and failures.
- JSON and model mapping.
- Cache policy.
- Dependency injection.
- Cubit state and effect handling.
- Cancellation, stale-response protection, or repeated calls.
- Widget listeners and rebuild conditions.

Do not revert or overwrite unrelated local work.

Completion criterion: suspicious recent changes are linked to a mechanism that can explain the repro, and all pre-existing local modifications remain accounted for.

### 4. Build Ranked, Falsifiable Hypotheses

List a small set of hypotheses. For each, specify:

- Evidence that supports it.
- Evidence that contradicts it.
- A single observation or probe that would falsify it.
- The boundary where the probe belongs.

Test the highest-value hypothesis first. Change one variable per probe. Prefer breakpoints, focused logging, isolated tests, fixture variation, and direct boundary calls over speculative code edits.

Stop pursuing a hypothesis when evidence falsifies it. Do not stack multiple speculative fixes.

Completion criterion: one hypothesis explains the exact repro, full error, and relevant state/data sequence without contradiction.

### 5. Prove the Root Cause

Demonstrate the causal chain:

1. A specific input, state, timing, or dependency result reaches a boundary.
2. That boundary violates or misapplies a known contract.
3. The violation produces the observed downstream error or behavior.
4. Controlling or correcting that single mechanism removes the failure.

Examples of root causes include wrong mapping at the repository boundary, an expired cache treated as fresh, stale async completion in a Cubit, state equality suppressing a needed transition, or a widget listener handling a durable state as a one-shot effect.

"Null check added," "race condition," and "API issue" are not root causes without the specific producer, violated contract, and causal path.

Completion criterion: the root cause can be stated in one sentence naming the faulty boundary, violated contract, and resulting symptom.

### 6. RED — Add a Regression Test

Create the narrowest deterministic test that fails for the proven reason:

- Parser/mapper defect: use a minimal local fixture.
- Repository defect: stub data sources and assert source policy, mapping, or failure translation.
- Use-case defect: fake the repository and assert domain behavior.
- Cubit defect: control futures, invoke the public method, and assert ordered states/effects.
- Widget defect: reproduce the trigger and visible/listener outcome in a widget test.

For races, explicitly control completion order. For duplicate effects, assert the exact count. For cache/API defects, use fakes or stubs; never call the live network in a unit test.

Run the test before editing production code and verify it fails because the root cause is still present.

Completion criterion: the regression test is red with the expected assertion, not a setup failure or unrelated exception.

### 7. GREEN — Fix the Owning Boundary

Apply the smallest fix at the boundary that owns the violated contract.

- Validate or map data where the data contract is owned.
- Translate failures once at the established repository/domain boundary.
- Prevent stale Cubit completions using the project's existing cancellation, token, or serialization convention.
- Separate durable render state from one-shot effects only through existing project conventions.
- Correct listener/build conditions in the widget when state is valid but consumption is wrong.

Do not:

- Catch and ignore broad exceptions.
- Add arbitrary delays or retries.
- Force unwrap, default, or clamp invalid data without confirming the domain rule.
- Disable assertions, analyzer rules, or tests.
- Add a dependency or upgrade packages to avoid understanding the bug.
- Change a public contract without explicit approval.

Completion criterion: the regression test passes with one root-cause fix and no unrelated production changes.

### 8. REFACTOR Without Expanding Scope

Clean only duplication or ambiguity introduced by the fix. Preserve behavior, public contracts, package versions, and established architecture. Run the regression test after each meaningful refactor.

Completion criterion: the regression test remains green and the diff is limited to the defect, its test, and minimal supporting code.

### 9. Verify Narrowly, Then Broadly

Run, in order:

1. The new regression test alone.
2. The affected test file or feature suite.
3. Tests for every touched architectural boundary.
4. The repository's broader Flutter/Dart tests when feasible.
5. The configured static analysis command, normally `flutter analyze` unless repository instructions specify another command.
6. Required formatting, code generation, or platform-specific checks.
7. The original manual reproduction, when applicable.

Compare the post-fix state sequence, logs, and output against the original evidence. Confirm the bug is gone without introducing duplicate requests, duplicate effects, stale state, or changed unrelated behavior.

Completion criterion: the original repro no longer fails, the regression test protects the causal mechanism, affected tests pass, and analysis reports no new issue.

## Completion Criteria

- [ ] Exact repro steps, expected behavior, actual behavior, and frequency are recorded.
- [ ] Full error and stack trace were inspected without losing the first relevant application frame.
- [ ] The current diff and recent affected changes were reviewed without disturbing local work.
- [ ] The path through API, cache, repository, use case, Cubit, and widget was checked where applicable.
- [ ] Ranked hypotheses were tested one variable at a time.
- [ ] The root cause names the owning boundary and violated contract.
- [ ] A deterministic regression test failed before the production fix and passes after it.
- [ ] The fix addresses the root cause rather than suppressing the symptom.
- [ ] No unit test accesses the live network or another uncontrolled service.
- [ ] Public contracts, packages, and versions remain unchanged unless approved.
- [ ] The diff is local and contains no unrelated cleanup.
- [ ] Focused tests, affected/full applicable tests, static analysis, and the original repro were run.
- [ ] The user-facing report is in Arabic with exact technical evidence preserved in English.

## Pitfalls

- Editing before reproducing, which destroys evidence and encourages guesswork.
- Trimming the stack trace to the final exception while losing the first application frame.
- Treating the line that throws as the source of invalid state.
- Blaming the most recent diff without proving its mechanism.
- Logging everything instead of placing one hypothesis-driven probe.
- Fixing a widget symptom when the repository or mapper violated the contract.
- Using broad `catch` blocks, fallback defaults, delays, retries, or force unwraps to hide the failure.
- Writing a test that passes before the fix or fails because of mock setup.
- Leaving async completion order uncontrolled in a Cubit race test.
- Hitting a live API in a unit test.
- Changing packages, architecture, generated files, or public APIs during a narrow fix.
- Running only the regression test and skipping affected suites and static analysis.

## Verification Report

Report to the user in Arabic, concisely:

- Exact symptom and confirmed root cause.
- The owning boundary and violated contract.
- The regression test that was red before the fix and green after it.
- The minimal fix and user-visible result.
- Exact verification commands and outcomes, including the original repro.
- Any pre-existing unrelated failure or remaining limitation.

Keep code snippets, identifiers, commands, paths, error messages, and stack traces in English exactly as produced.
