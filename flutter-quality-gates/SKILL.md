---
name: flutter-quality-gates
description: Run baseline-aware quality gates for Flutter changes.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, dart, quality, analyze, verification]
---

# Flutter Quality Gates

Verify Flutter changes against the repository's established baseline and report evidence, not assumptions. Keep verification local, preserve package versions, and distinguish newly introduced failures from existing project debt.

## When to Use

- Before declaring Flutter implementation work complete.
- Before a local commit or handoff.
- After changing Dart code, tests, assets, generated models, localization, plugins, or platform configuration.
- When asked to format, analyze, test, build, or verify a Flutter project.
- When a failing gate must be classified as introduced or pre-existing.

Use during implementation for focused feedback and at the end for the full required gate sequence.

## Gate Policy

Required for applicable Flutter changes:

1. Capture a baseline before changes where practical.
2. Run a Dart format check.
3. Run `flutter analyze`; introduce zero new warnings or errors.
4. Run targeted tests for changed behavior.
5. Run the full `flutter test` suite.
6. Verify generated code is fresh when generation inputs or outputs are involved.
7. Run relevant integration tests when a critical flow or integration boundary changed.
8. Build only when requested or when the change creates build-specific risk.

Additional rules:

- Reuse the repository's Flutter/FVM/Melos/task-runner commands and configuration.
- Keep dependency and package versions unchanged unless an upgrade was requested.
- Do not silently suppress, ignore, exclude, or downgrade diagnostics to pass a gate.
- Keep all actions local. Do not push, publish, deploy, upload artifacts, update remote baselines, or trigger remote workflows.
- Never discard, stash, reset, overwrite, or reformat unrelated user changes.

## Result Classification

Classify every failing diagnostic or test as one of:

- **Introduced:** absent from a valid baseline and attributable to the current changes. This blocks completion.
- **Pre-existing:** present in the baseline and unchanged by the current work. Report it; do not silently fix it or claim the repository is clean.
- **Environment-blocked:** the command cannot run because a required SDK, generated input, device, service, or platform tool is unavailable. Report the exact blocker and affected gate.
- **Unclassified:** baseline evidence is insufficient to determine origin. Treat it as blocking until investigated or explicitly accepted by the user.

A command's nonzero exit code is evidence, not automatically proof that the current change caused the failure.

## Procedure

### 1. Discover the Canonical Workflow

Inspect repository guidance and configuration before running gates:

- `README` and contributor or agent instructions.
- `pubspec.yaml`, lockfile, analysis options, test configuration, and workspace files.
- FVM, Melos, Make, task-runner, or package scripts.
- Existing generation, localization, golden, test, integration, and build commands.
- Flutter and Dart SDK constraints already selected by the repository.

Use the project wrapper consistently. Do not run `flutter pub upgrade`, edit constraints, or select newer package versions as part of verification.

**Completion criterion:** each gate is mapped to the repository's canonical command, or explicitly marked unavailable with a reason.

### 2. Capture the Baseline Before Changes

When practical, run baseline gates before editing:

- Record the current revision and working-tree status.
- Record existing modified or untracked files so they are not attributed to this task.
- Run the fastest representative format, analysis, and test commands relevant to the intended scope.
- Preserve command, exit code, and diagnostic or failing-test identity.

A baseline is practical when it does not overwrite local work and completes at reasonable cost. If unrelated local changes already exist, do not stash or reset them automatically. Use existing CI evidence, a safe separate worktree, or a clearly scoped comparison only when available and non-destructive.

If work has already started and no trustworthy baseline exists, say so. Do not relabel unexplained failures as pre-existing based on intuition.

**Completion criterion:** baseline evidence is recorded, or the report states why a safe baseline could not be obtained.

### 3. Identify the Verification Scope

Inspect the current diff and map changed files to gates:

| Change | Required scope beyond core gates |
| --- | --- |
| Business logic, Cubit, use case, repository | Focused unit tests |
| Widget or screen | Focused widget tests; goldens when used by the project and visually relevant |
| Navigation or critical cross-layer flow | Relevant integration test |
| Serialization, mocks, routing, DI, localization generation | Generated-code freshness check |
| Assets, fonts, shaders, plugins, manifests, native configuration | Relevant target build when requested or risk justifies it |
| Golden source or baseline | Golden tests and visual review |

The core format, analysis, targeted-test, and full-test gates remain required even when the change appears small, unless the repository itself has no applicable Dart or test target.

**Completion criterion:** every changed file and behavior is accounted for by at least one gate.

### 4. Verify Generated Code Freshness

Detect code generation from repository configuration and committed outputs. Use the existing project command for tools such as build runner, localization generation, serializers, mocks, routers, dependency injection, or asset generators.

When relevant:

1. Record the diff before generation.
2. Run the canonical generation or generation-check command locally.
3. Inspect the resulting diff.
4. Include expected generated changes with their source changes.
5. Re-run generation and confirm it produces no further diff when the generator is expected to be idempotent.

Do not hand-edit generated files. Do not add or upgrade a generator package merely to perform this check. If generation cannot run under the repository's locked toolchain, classify the gate as environment-blocked.

**Completion criterion:** generation is not applicable, or canonical generation is idempotent and committed outputs match their inputs.

### 5. Check Formatting

Run the repository's format check. When no wrapper exists, the plain command is:

```text
terminal(command="dart format --output=none --set-exit-if-changed .")
```

A formatting gate should check without rewriting first. If it reports files in scope, format only the intended files with the canonical formatter, then rerun the check. Do not mass-format unrelated files to make a whole-repository baseline pass.

Compare broad failures with baseline evidence. An in-scope formatting difference introduced by the change is blocking even if unrelated files were already unformatted.

**Completion criterion:** all changed Dart files pass the format check, and any repository-wide pre-existing format failures are listed separately.

### 6. Run Static Analysis

Run the repository analyzer command. When no wrapper exists, use:

```text
terminal(command="flutter analyze")
```

Capture every warning and error with file, location, rule, and message. Compare against the baseline by diagnostic identity rather than only the total count.

Requirements:

- Zero newly introduced analyzer warnings or errors.
- No new blanket ignores, file exclusions, severity downgrades, or `ignore_for_file` directives used only to pass verification.
- No removal of existing diagnostics by hiding them instead of correcting the cause.

Fix introduced diagnostics in scope and rerun analysis. Leave unrelated pre-existing diagnostics untouched unless the user expands scope.

**Completion criterion:** `flutter analyze` passes, or every remaining diagnostic is evidenced as pre-existing and zero new warnings or errors remain.

### 7. Run Targeted Tests

Run the smallest test commands that directly exercise changed behavior first. Include every added or modified test file and relevant neighboring suites. Plain Flutter examples are:

```text
terminal(command="flutter test test/path/to/changed_test.dart")
terminal(command="flutter test test/path/to/changed_test.dart --plain-name 'specific behavior'")
```

For test-driven changes, preserve evidence that the new test failed for the expected reason before implementation and passed afterward. Do not use network services or nondeterministic external state to make a targeted test pass.

**Completion criterion:** all tests that directly cover the change have executed and passed; no added or modified test remains unrun.

### 8. Run the Full Flutter Test Suite

After targeted tests pass, run the full non-integration test suite using the canonical project command. When no wrapper exists, use:

```text
terminal(command="flutter test")
```

Record exit code and failing test names. Compare failures with the baseline. If tests are split across workspace packages, run the workspace command or each affected package as established by the repository; do not mistake one package's pass for the full workspace result.

**Completion criterion:** the full applicable Flutter test suite passes, or remaining failures are precisely classified with baseline evidence and no introduced failure remains.

### 9. Run Integration Tests When Relevant

Integration tests are required when:

- An integration test was added or changed.
- A critical flow changed across multiple layers.
- Navigation, platform channels, plugins, persistence, deep links, or application startup behavior changed in a way unit and widget tests cannot prove.

Use the project's selected device, emulator, browser, or test target. A plain example is:

```text
terminal(command="flutter test integration_test/critical_flow_test.dart -d <device>")
```

Do not run integration tests against production services. If no suitable target or controlled test environment exists, mark the gate environment-blocked and name the exact command or target still required.

**Completion criterion:** relevant integration tests pass on the intended target, or the final report identifies the blocker and does not claim full verification.

### 10. Build Only When Requested or Relevant

Do not build every platform by default. Run a build when the user requests it or the change has build-specific risk, including:

- Native plugin or platform configuration changes.
- Manifest, entitlement, signing-independent configuration, or build script changes.
- Asset, font, shader, icon, or bundling changes.
- Obfuscation, flavor, entrypoint, or conditional compilation changes.
- A release artifact explicitly requested by the user.

Use the repository's target, flavor, and mode. Avoid publishing, signing with production credentials, or uploading artifacts. A test pass does not prove a platform build, and a build pass does not replace tests.

**Completion criterion:** each requested or risk-relevant target builds locally, or each unbuilt target and blocker is explicit.

### 11. Reconcile the Final Diff

After fixes, formatting, and generation:

- Confirm the diff contains only intended source, test, generated, and configuration changes.
- Confirm no package or SDK version changed without explicit approval.
- Confirm unrelated local files are untouched.
- Rerun any gate invalidated by the final edits.
- Preserve the final command results for reporting.

**Completion criterion:** every final changed file is intentional and every invalidated gate has been rerun against the final state.

## Decision Rules

- **PASS:** required gates ran against the final state, all introduced issues are fixed, and any pre-existing issues are separately evidenced.
- **PASS WITH PRE-EXISTING ISSUES:** no introduced failures remain, but baseline-confirmed repository issues still exist. Never abbreviate this to a clean pass.
- **BLOCKED:** an environment prerequisite prevents a required gate. State what remains unverified.
- **FAIL:** an introduced or unclassified warning, error, test failure, stale generated output, format difference, or required build failure remains.

Do not convert FAIL or BLOCKED into PASS because most gates succeeded.

## Pitfalls

- **No baseline, confident attribution:** without evidence, classify uncertain findings as unclassified rather than pre-existing.
- **Comparing only counts:** one fixed warning and one new warning preserve the count but still introduce a diagnostic.
- **Analyzer suppression as a fix:** ignores, exclusions, and severity changes hide evidence and require explicit justification.
- **Formatting the whole repository:** this creates unrelated churn and destroys baseline clarity.
- **Running only targeted tests:** focused feedback does not replace the full `flutter test` suite.
- **Treating one package as the workspace:** discover all packages and use the repository orchestration command.
- **Stale generated code:** source changes can analyze successfully while committed outputs remain outdated.
- **Automatic dependency churn:** `pub upgrade`, lockfile rewrites, or tool-version changes are outside verification scope.
- **Unnecessary builds:** broad multi-platform builds waste time and can introduce signing or environment noise.
- **Skipping relevant integration:** full unit/widget success cannot prove a critical cross-layer flow or platform boundary.
- **Destructive baseline recovery:** never stash, reset, or overwrite user work without explicit permission.
- **Remote side effects:** local verification must not publish, deploy, upload, or update remote baselines.

## Verification Report

Report a concise table or list containing:

- Baseline status and revision or evidence source.
- Final scope and changed files considered.
- Format command and result.
- Analyze command and result, including introduced versus pre-existing diagnostics.
- Targeted test commands and results.
- Full Flutter test command and result.
- Integration command and result, or why it was not relevant or was blocked.
- Generation command and idempotence result, or why generation was not applicable.
- Build command and result, or why no build was relevant.
- Dependency/version-change check.
- Final verdict: PASS, PASS WITH PRE-EXISTING ISSUES, BLOCKED, or FAIL.

Before reporting completion, verify:

- [ ] A safe baseline was captured where practical; missing baseline evidence is disclosed.
- [ ] All changed Dart files pass formatting.
- [ ] `flutter analyze` has zero new warnings or errors.
- [ ] Every targeted test added or changed was run and passed.
- [ ] The full `flutter test` suite ran against the final state.
- [ ] Relevant integration tests ran, or their exact environment blocker is stated.
- [ ] Generated code is fresh and generation is idempotent when applicable.
- [ ] Builds ran only when requested or risk-relevant.
- [ ] Findings are classified as introduced, pre-existing, environment-blocked, or unclassified.
- [ ] No diagnostic was silently suppressed.
- [ ] Package and SDK versions remained unchanged unless explicitly requested.
- [ ] No unrelated local or remote state was modified.
