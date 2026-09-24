---
name: flutter-backend-integrations
description: Integrate Flutter apps with secure backend services.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, firebase, supabase, rest, graphql]
    related_skills: []
---

# Flutter Backend Integrations

Integrate an existing Flutter application with Firebase, Supabase, REST, or GraphQL while preserving its architecture and dependency constraints. Inspect before changing code, keep secrets outside source control, and treat every remote mutation as approval-gated.

## When to Use

- Add or repair Firebase or Supabase integration in a Flutter project.
- Connect Flutter features to REST or GraphQL APIs.
- Implement authentication, token refresh, pagination, caching, or offline behavior.
- Align DTOs, generated clients, repositories, and domain models with a backend contract.
- Add contract, repository, serialization, or boundary tests.

Do not use this skill to deploy a backend, mutate remote data, apply a migration, publish security rules, or change cloud infrastructure without explicit user confirmation for that exact action.

## Non-Negotiable Safety Gate

**Request explicit user confirmation immediately before every remote mutation.** This applies separately to each operation that can change remote state, including:

- database migrations, schema changes, seed operations, and remote function execution;
- inserts, updates, deletes, backfills, imports, and destructive test data changes;
- Firebase or Supabase rules, indexes, storage policies, functions, configuration, or deployments;
- cloud deployments, API configuration changes, secret changes, and infrastructure changes;
- mutations sent to a shared development, staging, or production service.

Before requesting approval, state the exact command or operation, target project/environment, expected effect, rollback or recovery path, and risk. Approval for one operation does not authorize another. Do not treat a general request to “set up the backend” as mutation approval. Read-only inspection and local/emulator mutations do not require remote-mutation approval, but clearly identify the target first. If the target cannot be proven local, treat it as remote.

## Prerequisites

- Locate the Flutter project root and confirm the intended feature scope.
- Use `read_file` and `search_files` to inspect project instructions, dependency manifests, lockfiles, flavor configuration, environment loaders, generated-code configuration, and tests.
- Determine which backend environment is intended: emulator/local, development, staging, or production.
- Prefer an existing emulator, local stack, mock server, or development project over shared or production services.
- Confirm required CLIs or code generators with `terminal` before invoking them.
- Obtain secrets only through the project’s established secret store, environment mechanism, CI secret provider, or platform configuration. Never ask the user to paste secret values into chat or write them into source files.

## Procedure

### 1. Establish Project Constraints

Inspect, at minimum:

- `pubspec.yaml` and the active lockfile;
- repository instructions and architecture documentation;
- existing API clients, backend SDK initialization, repositories, data sources, DTOs, domain models, and mappers;
- authentication/session code, interceptors or links, secure storage, and refresh coordination;
- flavors, entrypoints, environment files, generated options, and build-time definitions;
- serialization and code-generation tools and their checked-in output policy;
- cache, offline, pagination, retry, timeout, cancellation, logging, and error conventions;
- Firebase/Supabase schema, migrations, rules, policies, indexes, functions, or emulator configuration when present;
- relevant tests and established fake/mock libraries.

Preserve the project’s packages and pinned versions. Do not add, remove, upgrade, or downgrade a dependency unless the user explicitly requests it or approves a clearly justified change. Prefer the project’s current client and generation stack over introducing a parallel one.

**Completion criterion:** record the existing architecture, dependency constraints, backend target, generation commands, and security conventions before editing.

### 2. Trace the Contract End to End

For each affected operation, trace:

1. backend schema or API contract;
2. generated or handwritten transport client;
3. request and response DTOs;
4. DTO-to-domain mapping;
5. repository or service boundary;
6. state-management consumer;
7. UI-visible success, loading, empty, and failure states.

Validate nullability, enum handling, date/time zones, numeric precision, identifiers, field naming, pagination metadata, and forward compatibility. Keep transport concerns out of domain entities. Map DTOs to domain models explicitly unless the existing architecture deliberately combines them.

Represent failures using the project’s typed error model. If none exists, introduce the smallest local typed failure boundary needed to distinguish at least validation, authentication, authorization, not-found, conflict, rate-limit, timeout, cancellation, connectivity, server, serialization, and unknown failures without leaking raw secrets or response bodies.

**Completion criterion:** every changed endpoint or query has a documented path from contract to consumer, with success and failure mappings accounted for.

### 3. Design Authentication and Transport Behavior

Follow the existing authentication design and verify:

- tokens are read from the approved secure/session store rather than constants;
- authorization is attached centrally where the current client supports it;
- refresh is single-flight so concurrent failures do not trigger refresh storms;
- a refreshed credential is persisted and the original request is replayed at most once;
- refresh failure clears or invalidates the session through the existing flow;
- logs redact tokens, cookies, API keys, authorization headers, personal data, and sensitive payload fields;
- timeouts are explicit and consistent with current conventions;
- cancellation reaches the underlying request where the client supports it;
- retries apply only to safe/idempotent operations, or to operations protected by a server-supported idempotency key;
- retry count is bounded and uses the existing backoff/jitter policy;
- `401`, `403`, `409`, `429`, and server errors retain distinct semantics.

Never blindly retry non-idempotent mutations. Never place privileged server credentials, service-role keys, admin SDK credentials, or signing secrets in a Flutter client. Treat client-visible configuration as public and enforce authorization server-side with rules, policies, or API checks.

**Completion criterion:** authentication, refresh, timeout, cancellation, retry, and redaction behavior are explicit and covered at the boundary.

### 4. Implement Within Existing Architecture

Make the smallest coherent change:

- reuse the established Firebase, Supabase, REST, or GraphQL client;
- preserve package versions and source-generation conventions;
- keep environment selection in existing flavor/configuration mechanisms;
- keep secrets out of Dart constants, assets, generated sources, fixtures, snapshots, logs, and version control;
- validate generated diffs rather than editing generated files by hand unless project instructions require it;
- map backend DTOs into stable domain models;
- expose typed failures instead of transport exceptions across repository boundaries;
- implement cursor, offset, or page-number pagination according to the actual contract;
- preserve ordering, deduplicate page boundaries, and define refresh/end-of-list behavior;
- integrate offline/cache behavior only through the project’s existing design; do not invent a second cache layer;
- define cache keys, freshness, invalidation, optimistic-update rollback, and conflict behavior when applicable.

For Firebase and Supabase, inspect rules or row-level security together with client queries: a query that works only with broad permissions is not complete. For GraphQL, inspect fragments, operation names, generated types, normalized-cache configuration, and error policies. For REST, inspect base URL selection, interceptors, serializers, status handling, and idempotency support.

**Completion criterion:** implementation conforms to the discovered architecture and contains no new secret, unapproved package-version change, or duplicate infrastructure layer.

### 5. Use Local or Development Services

Prefer, in order:

1. an existing fake or mock boundary;
2. a local API/mock server;
3. Firebase Emulator Suite or a local Supabase stack;
4. an explicitly identified development environment;
5. staging only when necessary and approved for any mutation;
6. production only when explicitly requested and approved for every mutation.

Confirm emulator/local endpoints cannot silently fall back to production. Keep test data isolated and deterministic. Before any shared remote write, stop and invoke the safety gate.

**Completion criterion:** test execution identifies its backend target, and no shared remote state changes without immediate explicit approval.

### 6. Test Boundaries and Contracts

Use the project’s existing test and fake/mock libraries. Add focused tests for applicable behavior:

- DTO serialization/deserialization and DTO-to-domain mapping;
- client request shape, headers, variables, and response parsing;
- repository success and typed failure mapping;
- token attachment, one-time refresh, concurrent refresh, and refresh failure;
- timeout and cancellation propagation;
- retry eligibility, attempt bounds, and non-idempotent no-retry behavior;
- pagination merge, deduplication, terminal page, and refresh reset;
- cache hit/miss, stale data, invalidation, offline reads, and optimistic rollback;
- malformed, partial, null, unauthorized, forbidden, conflict, rate-limited, and server responses;
- Firebase rules or Supabase policies through local/emulator tests when the project supports them;
- GraphQL or REST contract fixtures without depending on a live shared service.

Mock or fake the network/SDK boundary, not internal implementation details. Contract tests must use sanitized fixtures and must not contain credentials or personal production data.

**Completion criterion:** relevant tests fail for a broken contract or boundary and pass without mutating a shared remote environment.

### 7. Analyze and Verify

Use `terminal` with the project’s documented commands. At minimum, when available and in scope:

- fetch dependencies without changing constraints;
- run the configured code generator;
- format changed Dart files;
- run static analysis;
- run targeted tests, then the broader relevant test suite;
- inspect the final local diff and generated changes;
- scan changed files for secrets, debug endpoints, sensitive logging, and accidental production targeting.

Do not claim a command passed unless it was actually run. Report skipped checks and blockers with their reason.

**Completion criterion:** all available relevant checks pass, or remaining failures are reported with exact scope and evidence.

## Git and Change Scope

- Local working-tree changes only.
- Do not commit, push, open a pull request, or alter remote branches.
- Do not overwrite unrelated user changes.
- Do not change package versions unless explicitly requested or approved.
- Do not perform remote mutations under the guise of testing or verification.

## Pitfalls

- Firebase client configuration is not a secret, but privileged credentials are; never confuse public identifiers with authorization.
- Supabase anonymous keys are client-visible, while service-role keys must never ship in a client.
- A successful API call does not prove rules, policies, offline behavior, or token refresh are correct.
- Generated code may be checked in or ignored; inspect project policy before regenerating.
- Retrying every failure can duplicate payments, messages, uploads, or writes.
- `401` is not interchangeable with `403`; repeated refresh on authorization failure can create loops.
- Cache-first behavior can hide schema incompatibility unless network and stale-cache cases are tested separately.
- Emulator commands may target a linked cloud project; verify target indicators before mutation.
- Migrations and rules deployment are remote mutations even when the source files are local.

## Verification

- [ ] Existing clients, schema/contracts, models, code generation, rules/policies, and tests were inspected.
- [ ] Backend target and environment were positively identified.
- [ ] Existing packages and versions were preserved unless explicitly approved.
- [ ] No secrets or privileged credentials were added to code, assets, fixtures, logs, or generated output.
- [ ] DTOs map explicitly into domain models according to project conventions.
- [ ] Typed failures cover relevant transport and domain cases.
- [ ] Auth, refresh, pagination, retry safety, timeout, cancellation, and cache/offline behavior were verified where applicable.
- [ ] Tests mock/fake boundaries and cover contract behavior.
- [ ] Static analysis and relevant tests were actually run, with results reported accurately.
- [ ] Every remote mutation received separate, immediate, explicit confirmation before execution.
- [ ] No commit, push, deployment, or unrelated change occurred.

## Completion Criteria

The task is complete only when the requested integration works through the project’s existing layers; relevant generated code, formatting, analysis, and tests have been exercised; security and secret handling have been checked; every changed file is accounted for; and any unrun check, unresolved risk, or approval-gated remote action is clearly listed.