---
name: flutter-clean-architecture
description: Build Flutter features with clean architecture and Cubit.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, dart, clean-architecture, cubit, tdd]
---

# Flutter Clean Architecture

Implement and change Flutter features without fighting the host project. Preserve established architecture, packages, naming, state patterns, and dependency wiring; use the defaults in this skill only when the project has no clear convention.

## When to Use

Use this skill for:

- New Flutter features or substantial feature changes.
- Domain logic, repositories, use cases, data sources, Cubits, and states.
- Refactors that cross data, domain, and presentation boundaries.
- Tests for business logic and state transitions.

Do not use it to impose clean architecture on a project that deliberately uses another coherent pattern. For screenshot-driven UI work, follow the project's UI workflow or a dedicated screenshot implementation skill alongside this one.

## Operating Rules

1. **Adapt before adding.** Reuse the project's folder layout, naming, packages, result types, dependency injection, navigation, networking, persistence, and testing style.
2. **No speculative abstractions.** Add a boundary only when a current requirement, dependency direction, test seam, or repeated project convention needs it.
3. **Preserve versions.** Do not upgrade, downgrade, replace, or add packages unless the task requires it and approval has been obtained when the change is architectural or high risk.
4. **Keep dependencies inward.** Presentation may depend on domain; data may implement domain contracts; domain must not depend on Flutter, presentation, or concrete data infrastructure.
5. **Work locally.** Modify only local project files and run local tools. Do not push, publish, deploy, release, change remote services, or mutate shared environments.
6. **Keep the requested scope.** Do not opportunistically migrate unrelated features.

## Default Architecture

Use this layout only when the project has no established equivalent:

```text
lib/
  features/
    <feature>/
      data/
        datasources/
        models/
        repositories/
      domain/
        entities/
        failures/
        repositories/
        usecases/
      presentation/
        cubit/
        pages/
        widgets/
test/
  features/
    <feature>/
      data/
      domain/
      presentation/
```

Responsibilities:

- **Domain entities:** Stable business concepts; plain Dart where practical.
- **Use cases:** One meaningful application action per class or project-equivalent unit; coordinate domain rules without UI or transport concerns.
- **Repository contracts:** Domain-owned interfaces expressed in domain types.
- **Domain failures:** Explicit, meaningful failure values; do not leak HTTP clients, database exceptions, or framework errors inward.
- **Data sources:** Isolate remote, local, device, or platform access.
- **Data models/mappers:** Translate serialized or infrastructure representations to and from domain entities.
- **Repository implementations:** Implement domain contracts, coordinate sources, and translate infrastructure exceptions into domain failures.
- **Presentation:** Render state, collect intent, invoke Cubit actions, and handle presentation-only effects.

Do not create one class per folder mechanically. Omit empty layers or artifacts that add no boundary or behavior, while preserving the dependency rule.

## Risk and Approval Gate

Classify the proposed work before editing:

- **Low risk:** Local implementation behind existing contracts, tests, private widgets, bug fixes with unchanged persistence and public APIs. Proceed.
- **Medium risk:** New internal abstraction, dependency registration, navigation entry, package addition, or behavior affecting several features. Explain the smallest change and its alternatives; obtain approval when it changes architecture or project-wide conventions.
- **High risk:** Public API or repository contract break, database/storage schema or migration, serialization contract, generated model shape, authentication behavior, cross-feature architecture, package replacement/version change, or destructive data behavior. Stop and obtain explicit approval before editing.

Approval must name the consequential change. Approval for a feature is not approval for an unrelated migration or contract break.

## Decision Trees

### Choose the architecture

```text
Is there an established feature pattern?
├─ Yes → follow it, including deviations from this default.
└─ No
   ├─ Is this only a small view-local change? → keep it local; do not add layers.
   └─ Is there business logic or external data? → use feature-based data/domain/presentation.
```

### Choose a domain boundary

```text
Does code express a business concept or rule?
├─ Yes → domain entity, value, failure, or use case.
└─ No
   ├─ Does it access/translate infrastructure? → data layer.
   └─ Does it render UI or coordinate user intent? → presentation layer.
```

### Choose repository and use-case artifacts

```text
Does the domain need data or an external capability?
├─ Yes → define the smallest domain-owned repository contract.
└─ No → do not create a repository.

Is an application action reused, rule-bearing, or independently testable?
├─ Yes → represent it as a use case in the project's style.
└─ No → keep simple orchestration in the existing boundary.
```

### Choose Cubit state style

```text
Does the project use sealed classes, Freezed, Equatable, or plain immutable states?
├─ Yes → match it exactly.
└─ No → use the simplest immutable state shape supported by existing dependencies.
```

Never add Freezed, Equatable, code generation, or another state package merely to satisfy this skill.

## Procedure

### 1. Inspect the project

- Read project guidance and relevant feature folders.
- Inspect dependency manifests and lockfiles without changing versions.
- Find the nearest comparable feature and trace its UI, state, use cases, repository contract, implementation, data sources, models, dependency registration, routes, and tests.
- Record conventions for naming, imports, generated files, errors/results, serialization, dependency injection, Cubit states, side effects, fixtures, and test doubles.

**Complete when:** every planned artifact has either an existing project analogue or an explicit reason why none exists.

### 2. Define scope and risk

- State required behavior, non-goals, touched layers, affected contracts, and observable acceptance criteria.
- Identify public contracts, persistence schemas, wire formats, generated code, shared registrations, navigation, and package changes.
- Apply the approval gate before consequential edits.

**Complete when:** scope is bounded, risks are classified, and required approvals are recorded.

### 3. Design the thinnest dependency path

- Start from user-visible behavior and required domain operation.
- Define or reuse domain entities, failures, use cases, and repository contracts only as needed.
- Keep framework, JSON, HTTP, database, and plugin types outside domain APIs.
- Reuse shared abstractions only when the project already treats them as shared.

**Complete when:** dependencies point inward and no proposed abstraction exists solely for hypothetical reuse.

### 4. Write tests first for logic

Use a red-green-refactor loop for domain, data mapping, repository behavior, and Cubit transitions:

1. Add the smallest failing test for one behavior or failure path.
2. Run the narrowest relevant test target and confirm it fails for the expected reason.
3. Implement the minimum code to pass.
4. Run the test again, then refactor while green.
5. Add boundary and regression cases.

Prefer project-standard fakes, mocks, matchers, fixtures, and bloc test helpers. Test observable behavior rather than private methods or incidental call order unless ordering is contractual.

**Complete when:** each new logic path had a meaningful failing test first and now passes.

### 5. Implement domain and data layers

- Keep entities stable and independent of transport models.
- Make repository contracts minimal and domain-oriented.
- Translate source exceptions into established domain failures at the data boundary.
- Map nullability, defaults, enums, dates, pagination, and malformed payload behavior explicitly.
- Preserve cache, retry, cancellation, and offline semantics already used by the project.

**Complete when:** infrastructure details do not escape into domain consumers and success/failure paths are covered.

### 6. Implement Cubit and presentation

- Match the project's Cubit construction, naming, dependency injection, state representation, and equality conventions.
- Model durable render state separately from one-time effects such as navigation, snackbars, dialogs, analytics, downloads, or focus requests.
- Handle effects through the project's established listener/effect mechanism; do not encode consumable events as durable state unless that is the explicit convention.
- Prevent stale async results and duplicate submissions using existing cancellation, request identity, throttling, or state guards.
- Keep business rules out of widgets and widget-only concerns out of use cases.

**Complete when:** state transitions are deterministic, effects fire once through the proper channel, and widgets remain presentation-focused.

### 7. Wire the feature

- Update dependency registration and routes in the existing style.
- Keep registrations scoped as narrowly as the project allows.
- Regenerate project-owned generated files only with the repository's existing commands and versions.
- Do not hand-edit generated outputs unless project guidance explicitly requires it.

**Complete when:** the feature is reachable through normal application wiring with no parallel service locator, router, or configuration system.

### 8. Verify locally

Run the project's documented formatter, analyzer/linter, code generation if required, focused tests, then the broader relevant suite. Exercise the feature locally when a runnable target exists.

**Complete when:** verification passes or every failure is reported with its exact scope and no false claim of completion.

## Cubit State Checklist

- State is immutable in the project's chosen style.
- Initial, loading, success/empty, and failure behavior is explicit where applicable.
- Existing usable data is not discarded during refresh unless required.
- Failures expose domain/presentation-safe information, not raw infrastructure exceptions.
- Concurrent requests, disposal, retry, and duplicate actions have defined behavior.
- Equality includes every render-relevant field and excludes non-stateful services.
- One-time effects are separate from durable render state.
- Tests assert emitted states and effects independently.

## Pitfalls

- Creating `core`, `base`, or generic layers before a second real use exists.
- Copying a textbook folder tree over a coherent project convention.
- Using data models as domain entities when transport changes can leak inward.
- Returning HTTP responses, database rows, plugin objects, or exceptions from domain contracts.
- Adding a use case that merely renames one repository method without matching project convention or adding value.
- Introducing a second result, failure, dependency injection, routing, or state-management style.
- Upgrading dependencies while implementing unrelated feature work.
- Emitting navigation or snackbar flags as persistent state and replaying effects after rebuilds.
- Testing only the happy path or only widget rendering while business logic remains untested.
- Broad refactors that make the requested change difficult to review or revert.

## Verification

Verify all applicable items:

- [ ] Project architecture and package conventions were inspected and followed.
- [ ] No dependency or SDK version changed without an explicit requirement and approval.
- [ ] No architectural, public contract, or schema change occurred without risk review and approval.
- [ ] Domain has no Flutter, presentation, or concrete data dependency.
- [ ] Repository contracts use domain types and failures.
- [ ] Infrastructure errors are translated at the data boundary.
- [ ] Cubit state style matches the project.
- [ ] Durable state and one-time side effects are handled separately.
- [ ] New logic was developed with failing tests first.
- [ ] Success, failure, empty, boundary, and concurrency cases are tested as applicable.
- [ ] Formatter, analyzer/linter, focused tests, and relevant broader tests pass.
- [ ] Only local files changed; no remote, deployment, publication, or shared-environment action occurred.
- [ ] The final change contains no unrelated migration or speculative abstraction.

## Completion Criteria

The task is complete only when:

1. Requested behavior works through the project's normal entry point.
2. The implementation follows existing conventions or documents why the fallback architecture was necessary.
3. Dependency direction is inward and domain contracts remain infrastructure-independent.
4. Logic and state transitions have passing regression tests created through TDD.
5. Local formatting, static analysis, and relevant test suites pass.
6. Approved risk boundaries were respected, dependency versions were preserved, and the diff is limited to the requested work.
