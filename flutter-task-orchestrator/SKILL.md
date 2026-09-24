---
name: flutter-task-orchestrator
description: Route Flutter tasks through a verified local workflow.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
---

# Flutter Task Orchestrator

Route Flutter work to the smallest workflow that can complete it safely. Inspect the repository before choosing architecture, tools, or validation; adapt to established project conventions rather than imposing a preferred structure.

## When to Use

Use for Flutter or Dart requests involving:

- a full feature
- UI-only work
- logic-only work
- combined UI and logic
- implementation from a screenshot or visual reference
- a bug investigation or fix
- tests
- static analysis or diagnostics
- backend integration or backend-related changes
- release preparation
- local pull-request review

Do not use for non-Flutter repositories or for general product discovery with no implementation or repository task.

## Non-Negotiable Rules

- **Inspect first.** Never prescribe files, layers, state management, commands, or packages before examining the repository.
- **Follow local conventions.** Match naming, folder layout, dependency injection, routing, theming, localization, error handling, testing, and generated-code practices already in use.
- **Architecture is conditional.** Use clean architecture, feature-based organization, and Cubit only when the project already uses them or an approved new-project decision calls for them.
- **Preserve dependencies.** Keep current package and SDK versions unless the user explicitly requests an upgrade or the approved task cannot be completed without one.
- **Keep changes local.** Never commit, push, open a pull request, post review comments, publish, deploy, or upload artifacts.
- **Use English in artifacts.** Code, identifiers, comments, tests, filenames, and documentation must be English unless repository requirements say otherwise.
- **Explain to the user in Arabic.** User-facing progress, questions, findings, options, risks, and completion summaries are Arabic unless the user requests another language.
- **Use a risk-based approval gate.** Low-risk, reversible work may proceed after inspection; high-risk work requires an explicit proposal and approval before modification.
- **Do not hide unrelated failures.** Separate pre-existing problems from regressions caused by the task.

## Risk Classification

Classify risk after inspection and before editing.

### Low risk

Examples:

- isolated copy, spacing, color, or widget fixes using existing patterns
- focused unit or widget tests
- local lint fixes with no behavior change
- a small bug fix with a clear root cause and narrow impact

Proceed without a separate approval gate when the user has already asked for implementation. Keep scope narrow and reversible.

### Medium risk

Examples:

- changes spanning several files within one feature
- state-flow changes with understood consumers
- adding a dependency without changing existing versions
- API mapping changes covered by tests

Proceed when the requested outcome clearly authorizes the work. Present assumptions before editing if an unresolved choice could materially change behavior.

### High risk

Examples:

- migrations, destructive data changes, authentication, payments, security, privacy, or permissions
- public API or shared model changes with broad consumers
- architectural rewrites or new state-management conventions
- package, Flutter, Dart, Gradle, CocoaPods, or platform-version upgrades
- release signing, store metadata, production configuration, deployment, or publishing
- changes that may lose user data or are difficult to reverse

Before editing, summarize the proposed scope, alternatives, risks, rollback approach, and test plan in Arabic. Ask for explicit approval and do not infer approval from silence.

## Initial Repository Inspection

Use the host agent's file search, file-reading, and command-execution tools; do not assume tool names beyond those available in the current environment.

Inspect enough of the following to establish the repository's actual conventions:

1. Repository instructions and agent guidance.
2. `pubspec.yaml`, lockfiles, SDK constraints, workspace configuration, and flavor or environment setup.
3. Top-level and feature-level layout under source and test directories.
4. Nearby implementations analogous to the requested change.
5. State management, dependency injection, navigation, networking, persistence, localization, theming, and error models.
6. Test organization, mocks or fakes, golden-test setup, generated code, and standard validation commands.
7. Current working-tree changes so user work is not overwritten.

Inspection is complete when the intended change can be described using concrete repository paths and existing patterns, with unknowns identified.

## Routing Procedure

### 1. Classify the task

Choose one primary route from the table. Add secondary routes only when needed.

| Request type | Primary route | Required focus |
|---|---|---|
| Full feature | Requirements, architecture, UI, logic, tests | Trace the complete user flow and integration boundaries |
| UI-only | UI implementation | Preserve behavior and state contracts |
| Logic-only | Domain/data/state logic | Preserve UI contracts and test observable behavior |
| UI + logic | Coordinated vertical slice | Define state-to-view behavior before editing |
| Screenshot | Visual reconstruction | Extract measurable visual facts, then map them to the design system |
| Bug | Root-cause debugging | Reproduce first; fix the cause, not the symptom |
| Tests | Test workflow | Identify behavior and failure mode before adding coverage |
| Analyze | Diagnostic workflow | Run scoped checks, classify findings, avoid unrelated edits |
| Backend | Integration workflow | Confirm contract, transport, errors, auth, persistence, and ownership |
| Release | Release-readiness workflow | Inspect versioning and platform setup; never publish |
| Local PR review | Review workflow | Review the local diff only; never post comments |

Classification is complete when the primary route, secondary routes, scope, and risk level are explicit.

### 2. Resolve requirements

For unclear, multi-part, or risky work, apply the `flutter-requirements-grill` workflow before implementation.

- Explore the repository instead of asking questions answerable from code or configuration.
- Ask only one question at a time.
- Include a recommended answer and its reason.
- Stop questioning once remaining uncertainty is not material to implementation.

Requirements are resolved when acceptance criteria, non-goals, assumptions, and approval status are explicit.

### 3. Build a minimal change plan

List the smallest coherent sequence of edits and validations. Name concrete files only after inspection.

The plan must state:

- intended behavior
- affected layers and interfaces
- reuse versus new code
- error, loading, empty, and retry behavior where applicable
- accessibility, localization, responsiveness, and theme implications for UI
- tests to add or update
- exact validation commands discovered from the repository

The plan is complete when each edit maps to an acceptance criterion and no speculative refactor remains.

### 4. Execute the selected route

#### Full feature

1. Trace entry points, navigation, state, domain behavior, data boundaries, and user-visible outcomes.
2. Implement a thin vertical slice using existing architecture.
3. Cover success, loading, empty, and failure paths as applicable.
4. Add tests at the cheapest reliable level, then validate the integrated flow.

Complete when the feature works end to end and all acceptance criteria are exercised.

#### UI-only

1. Reuse the design system, tokens, shared widgets, localization, and accessibility patterns.
2. Keep business logic and public state contracts unchanged.
3. Check compact and expanded layouts, text scaling, light/dark themes, and interaction states as relevant.
4. Add or update widget/golden tests only if supported by the repository.

Complete when the UI matches the requested behavior without introducing a new visual system or changing logic contracts.

#### Logic-only

1. Identify inputs, outputs, invariants, side effects, and current callers.
2. Preserve layer boundaries and state-management conventions.
3. Make error and cancellation behavior explicit.
4. Add focused unit tests for observable behavior and edge cases.

Complete when callers retain compatible contracts and logic tests cover the changed behavior.

#### UI + logic

1. Define the state model and state-to-view mapping before editing.
2. Implement logic and UI as one reviewable vertical slice.
3. Avoid temporary duplicate state or parallel abstractions.
4. Test state transitions and key rendered outcomes.

Complete when every meaningful state has a deliberate UI and tested transition path.

#### Screenshot

1. Inspect the image at full resolution and zoom into ambiguous regions when possible.
2. Record observable facts: hierarchy, spacing, alignment, typography, colors, radii, assets, states, and viewport assumptions.
3. Distinguish evidence from inference; ask about hidden interactions only when code and image cannot answer.
4. Map the design to existing tokens and widgets before introducing new values.
5. Compare the implementation at the target viewport and relevant responsive sizes.

Complete when visual differences are either corrected or documented as explicit assumptions.

#### Bug

1. Reproduce the failure or create the smallest failing test.
2. Trace data and control flow to a root cause.
3. Apply the narrowest durable fix.
4. Add a regression test that fails before and passes after the fix.
5. Check adjacent paths for the same defect pattern without broad cleanup.

Complete when the original reproduction passes, the regression test is stable, and no scoped regression remains.

#### Tests

1. Identify the behavior contract and why existing coverage is insufficient.
2. Choose unit, widget, integration, or golden coverage based on failure risk, not convenience.
3. Reuse established test helpers and avoid over-mocking implementation details.
4. Prove the test can detect the target failure when practical.

Complete when tests assert observable behavior, pass repeatedly, and do not depend on accidental ordering or external services.

#### Analyze

1. Discover the project's canonical formatter, analyzer, linter, code-generation, and test commands.
2. Run the narrowest relevant command first, then broaden if needed.
3. Classify findings as introduced, pre-existing, generated, configuration-related, or out of scope.
4. Modify only findings within the authorized scope.

Complete when findings are reported with command evidence and introduced failures are cleared.

#### Backend

1. Determine whether the repository owns the backend or only consumes it.
2. Confirm API contract, serialization, authentication, timeouts, cancellation, retries, errors, caching, and offline behavior from code or authoritative specifications.
3. Keep secrets out of source, logs, fixtures, and documentation.
4. Use existing clients and models; do not upgrade packages by default.
5. Test boundary behavior with repository-standard fakes, fixtures, or integration environments.

Complete when the contract and failure behavior are verified without assuming production access.

#### Release

1. Inspect versioning, flavors, environment files, signing references, platform manifests, changelog conventions, and release scripts.
2. Run only local readiness checks and builds explicitly authorized by the user.
3. Never create or reveal signing secrets, publish artifacts, deploy, tag, commit, push, or upload.
4. Report blockers and manual release steps without performing external side effects.

Complete when local readiness evidence and unresolved blockers are documented; publication remains the user's action.

#### Local PR review

1. Inspect repository instructions, working-tree status, and the complete local diff against the intended base when available.
2. Prioritize correctness, security, data loss, regressions, missing tests, and contract violations over style.
3. Verify each finding against surrounding code and avoid speculative claims.
4. Cite local file and line references where tooling permits.
5. Do not edit unless the user asks for fixes; never post comments or change remote state.

Complete when all changed files have been reviewed and findings are ranked by severity, with a clean verdict when none are found.

### 5. Validate in layers

Run the repository's established commands rather than inventing a generic command set. Validate in this order when applicable:

1. formatting or format check for changed files
2. generated-code consistency
3. focused tests for changed behavior
4. static analysis or linting
5. broader tests or builds proportional to risk
6. manual or visual verification for user-facing behavior

Do not silently rewrite unrelated files with broad formatting or generation commands. Validation is complete when every executed command, result, and remaining limitation is known.

### 6. Report completion

Respond to the user in Arabic with:

- what changed
- files or areas affected
- validation commands and outcomes
- assumptions and remaining risks
- pre-existing failures separated from introduced failures
- any manual verification still required

Do not claim success for checks that were not run. Completion reporting is done when each acceptance criterion is marked satisfied, blocked, or explicitly deferred.

## Completion Criteria

A task is complete only when:

- repository conventions were inspected before design or editing
- scope and risk were classified
- high-risk work received explicit approval before modification
- implementation follows the repository's current architecture and package versions
- no unrelated user changes were overwritten
- code, tests, and docs are English; user-facing explanations are Arabic unless requested otherwise
- relevant tests and analysis were executed, or a concrete blocker was reported
- all acceptance criteria have evidence
- no commit, push, publication, deployment, upload, or PR comment occurred

## Pitfalls

- Imposing clean architecture, feature folders, or Cubit on a project that uses another established approach.
- Asking the user where code lives before searching the repository.
- Treating a screenshot as a complete interaction specification.
- Fixing analyzer noise unrelated to the requested scope.
- Running code generation or formatting across the whole repository without checking its effects.
- Upgrading packages because a newer version exists.
- Adding a package when the SDK or an existing dependency already provides the capability.
- Calling a bug fixed without a reproduction or regression test.
- Treating a successful build as proof of correct runtime behavior.
- Reporting local review findings to a remote service.
- Exposing secrets from environment, signing, or backend configuration.

## Verification Checklist

- [ ] Inspected instructions, dependencies, relevant source, tests, and working-tree state.
- [ ] Selected the correct primary route and risk level.
- [ ] Resolved material uncertainty through repository exploration or one-at-a-time questions.
- [ ] Obtained explicit approval for high-risk changes.
- [ ] Kept architecture and dependency versions aligned with the repository.
- [ ] Implemented only the approved scope.
- [ ] Added or updated risk-appropriate tests.
- [ ] Ran scoped formatting, analysis, tests, builds, and visual checks as applicable.
- [ ] Distinguished introduced failures from pre-existing failures.
- [ ] Verified that no external or remote side effect occurred.
- [ ] Reported results and limitations in Arabic unless the user requested another language.
