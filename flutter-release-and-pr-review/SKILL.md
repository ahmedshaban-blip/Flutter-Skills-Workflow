---
name: flutter-release-and-pr-review
description: Review Flutter PRs and prepare verified releases.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, release, pull-request, review, build]
    related_skills: []
---

# Flutter Release and PR Review

Run one of two independent workflows: prepare and verify a Flutter release, or perform a local pull-request review. Release work stops before publishing or uploading; review work produces a local report and never changes the reviewed code unless separately requested.

## When to Use

- Prepare Android, iOS, web, Windows, macOS, or Linux Flutter release artifacts.
- Audit release versions, flavors, environment selection, signing readiness, and build outputs.
- Review a pull request, branch, commit range, patch, or local diff in a Flutter project.
- Produce evidence-backed release or review findings without changing remote state.

Choose the **Release Workflow** for build/release preparation and the **PR Review Workflow** for code review. If both are requested, complete and report them separately.

## Global Constraints

- Preserve existing package versions unless the user explicitly requests a dependency change.
- Make local working-tree changes only when the selected workflow permits them.
- Never commit, push, tag, create a release, alter a remote branch, or publish/upload an artifact.
- Never expose signing keys, passwords, tokens, provisioning material, private environment values, or secret file contents.
- Use project instructions and existing scripts before generic Flutter commands.
- Do not claim a test, analyzer, build, checksum, or artifact exists unless it was actually produced and verified.

# Release Workflow

## Release Intake

At task time, dynamically ask for any missing release dimensions before building:

1. **target platform:** Android, iOS, web, Windows, macOS, or Linux;
2. **release channel:** the project’s actual channel, such as internal, alpha, beta, staging, production, App Store, Play internal testing, or another named track;
3. **flavor or entrypoint:** when the project has more than one;
4. **environment:** local, development, staging, or production configuration;
5. **artifact type:** for example APK, app bundle, IPA/archive, web bundle, or desktop package;
6. **version/build intent:** use current values or apply a specifically requested local version change.

Do not invent missing platform/channel values or infer production merely from “release.” If the answer is already explicit in the request and project configuration, do not ask again.

**Completion criterion:** target platform, channel, flavor, environment, artifact type, and version intent are known before a release build starts.

## Release Procedure

### 1. Inspect Project Release Rules

Use `read_file` and `search_files` to inspect:

- project and repository instructions;
- `pubspec.yaml`, lockfiles, Flutter/Dart version managers, and toolchain pins;
- flavors, entrypoints, build scripts, CI workflows, and release documentation;
- Android Gradle configuration, application IDs, manifests, ProGuard/R8 rules, and signing references;
- iOS/macOS bundle identifiers, schemes, configurations, entitlements, export settings, and signing references;
- web base path, renderer/configuration, headers, service workers, and environment injection;
- desktop packaging metadata, identities, capabilities, and installer configuration;
- environment loaders, compile-time definitions, generated options, and backend project selection;
- version name/build number sources and platform-specific overrides;
- expected output directories and artifact naming.

Preserve package and tool versions. Do not run broad upgrades, lockfile refreshes, CocoaPods updates, Gradle version changes, or code-generator upgrades unless required by project instructions or explicitly requested.

**Completion criterion:** the exact project-supported build command and its configuration inputs are identified.

### 2. Audit Version, Flavor, Environment, and Signing

Verify consistency across the selected target:

- marketing version and build number/version code;
- application/bundle ID and selected flavor/scheme;
- channel-to-environment mapping;
- API/backend target and feature flags;
- release mode versus debug/profile mode;
- required signing files, identities, profiles, aliases, and environment variables by presence and metadata only.

Never print secret values or read private key material into the report. Redact sensitive command output. It is acceptable to report that a required secret or signing input is present, absent, expired, mismatched, or inaccessible. Avoid commands that dump complete environments, key stores, profiles, or credential files.

If a version change is needed but was not explicitly requested, report it as a blocker rather than editing it.

**Completion criterion:** configuration points to the requested target/channel, and signing readiness is established without exposing secrets.

### 3. Run Quality Gates

Use the repository’s documented scripts where available. Otherwise use `terminal` for the applicable checks:

- dependency resolution without changing constraints;
- configured code generation and generated-diff inspection;
- formatting verification;
- static analysis;
- targeted tests and the relevant full unit/widget test suite;
- integration tests only when their target and side effects are safe and known;
- platform-specific lint, test, or validation steps already required by the project.

Do not “fix” a failing gate by upgrading packages or weakening lints/tests unless separately requested. Report pre-existing and newly introduced failures distinctly when the evidence supports that distinction.

**Completion criterion:** every required quality gate either passes or is listed as a release blocker with command evidence.

### 4. Build the Requested Artifact

Run only the project-supported command for the selected platform, flavor, environment, channel, and artifact type. Ensure secrets are supplied through established secure mechanisms and are not embedded into logs or command text visible in reports.

A build is local preparation, not authorization to distribute it. **Never publish, upload, notarize, submit, deploy, promote, or create a remote release without explicit user approval immediately before that exact remote action.** Even with approval, do only the approved action and verify its remote result before claiming success.

**Completion criterion:** the requested artifact is built locally, or the exact build failure/blocker is recorded.

### 5. Verify Artifacts

For every claimed artifact:

- verify the file or directory actually exists;
- record its project-relative path;
- record type and size when obtained from a real command;
- validate package metadata or contents with available platform tools without exposing secrets;
- calculate a checksum only when requested or useful and only report a value actually computed with `terminal`;
- distinguish unsigned, development-signed, ad hoc, store-signed, and otherwise packaged outputs accurately.

Do not fabricate conventional output paths. Do not report checksums from memory or placeholders.

**Completion criterion:** every listed artifact and checksum is backed by actual local tool output.

## Release Report

Return a concise local release report containing:

- target platform, channel, flavor, environment, artifact type, version, and build number;
- quality-gate commands and pass/fail/skipped status;
- signing readiness without secret values;
- verified project-relative artifact paths;
- sizes and checksums only if actually calculated;
- blockers, warnings, and skipped checks;
- an explicit statement that no publish/upload/deployment occurred.

## Release Pitfalls

- `flutter build` may use the wrong entrypoint or backend unless flavor and definitions are explicit.
- A successful unsigned build is not a store-ready artifact.
- Android version values may be overridden by Gradle or CI; Apple versions may differ by target/configuration.
- Environment files can contain secrets; verify keys and selection without copying values into output.
- iOS and macOS signing may require host-specific tooling; report platform constraints rather than simulating success.
- Web and desktop “release” can mean build, package, sign, notarize, deploy, or publish; establish the requested artifact boundary first.
- Creating tags, GitHub releases, store submissions, or cloud deployments changes remote state and is outside unapproved preparation.

## Release Verification

- [ ] Platform, channel, flavor, environment, artifact type, and version intent were confirmed dynamically.
- [ ] Project instructions, toolchain pins, versions, environment selection, and signing references were inspected.
- [ ] Secret values and signing material were not exposed.
- [ ] Existing package versions were preserved unless explicitly requested.
- [ ] Formatting, analysis, tests, and platform checks were actually run or clearly marked skipped.
- [ ] Every reported artifact path exists.
- [ ] Every reported checksum was actually calculated.
- [ ] No publish, upload, tag, push, submission, promotion, or deployment occurred without immediate explicit approval.

## Release Completion Criteria

Release preparation is complete only when the requested configuration has been audited, required quality gates have run, the requested local artifact has been built and verified, and all blockers or skipped checks are reported. Distribution is a separate approval-gated task.

# PR Review Workflow

## Review Scope and Safety

The default output is a **local report only**. Do not:

- post comments or reviews;
- approve or request changes;
- change labels, assignees, milestones, or PR state;
- merge, close, or modify the remote branch;
- commit or push;
- modify source, tests, dependencies, generated files, or configuration unless the user separately asks for fixes.

A request to “review” does not authorize edits. If fixes are separately requested, keep them local and still do not commit or push.

## PR Review Procedure

### 1. Establish the Review Range

Inspect repository state and project instructions. Determine the base and head from the user request, local branch metadata, or PR metadata. When tooling and authentication permit, fetch the PR refs or check out a local review branch/worktree without altering the contributor’s working changes. If fetching or checkout is unavailable, review the best available local diff and state the exact range and limitation.

Avoid destructive checkout, reset, clean, stash, or branch operations. Do not overwrite uncommitted work.

**Completion criterion:** the report names the exact base/head, commit range, or local diff reviewed and any missing remote context.

### 2. Inspect Diff and Necessary Context

Review the complete diff, then inspect surrounding code and call sites rather than judging changed lines in isolation. Account for:

- project architecture and state-management conventions;
- API/model/schema compatibility and generated-code expectations;
- null safety, async lifecycle, cancellation, disposal, and mounted/context use;
- navigation, accessibility, localization, responsive behavior, and platform differences;
- persistence, cache invalidation, migrations, and backward compatibility;
- authentication, authorization, secret handling, logging, and privacy;
- error handling, retries, timeouts, concurrency, races, and idempotency;
- performance-sensitive rebuilds, list behavior, image/memory use, and blocking work;
- dependency or toolchain changes and lockfile consistency;
- tests added, changed, removed, or missing;
- generated files, assets, manifests, native project files, CI, and release impact.

Preserve package versions. Flag unexplained version changes; do not update them during review.

**Completion criterion:** every changed file is classified as reviewed, generated, binary/unreadable, or out of scope with a reason.

### 3. Run Evidence-Producing Checks

Use the project’s documented commands through `terminal`. Run, as applicable:

- formatting verification;
- static analysis;
- tests directly related to changed behavior;
- the broader relevant unit/widget suite;
- code generation consistency checks;
- platform-specific lint/build checks when the diff affects native or release configuration;
- local security scans or targeted searches for credentials, insecure transport, sensitive logging, and authorization regressions.

Do not run integration tests that mutate remote/shared systems without explicit confirmation for each mutation. Do not weaken checks or modify code to make them pass during a review-only task.

**Completion criterion:** test/analyzer/security evidence is captured, and every skipped check has a reason.

### 4. Validate Candidate Findings

Before reporting a finding:

1. locate the exact changed line or smallest relevant range;
2. inspect enough context to prove the behavior;
3. determine whether the issue is introduced by the reviewed diff;
4. identify a concrete user, data, security, compatibility, or maintenance impact;
5. confirm it is not merely a style preference already accepted by project conventions;
6. describe a practical correction direction without editing the code.

Use severity consistently:

- **Critical:** exploitable security issue, irreversible data loss, or release-wide outage likely.
- **High:** major functionality is broken, authorization is bypassed, or common use causes severe impact.
- **Medium:** real bug or compatibility/reliability issue with bounded impact or conditions.
- **Low:** minor correctness, resilience, accessibility, or maintainability defect worth fixing.

Do not inflate severity. Separate blocking findings from non-blocking observations. Do not report speculative concerns without evidence.

**Completion criterion:** each finding has severity, file, line/range, evidence, impact, and correction direction.

## PR Review Report

Return findings first, ordered Critical to Low. Use this shape for each finding:

- **[Severity] Short title**
  - **Location:** `project/relative/file.dart:line` or a precise range
  - **Evidence:** observed behavior, diff/context, and relevant command/test output
  - **Impact:** concrete failure or risk and triggering conditions
  - **Direction:** concise correction approach, without applying changes

Then include:

- reviewed base/head or diff range;
- checks run with pass/fail/skipped status;
- changed files not fully reviewable and why;
- assumptions or residual risks;
- confirmation that no comments, review state, commits, pushes, or code modifications occurred.

If no actionable findings remain after review, state clearly: **“No findings.”** Still list the reviewed range, checks, limitations, and residual risk. Never imply that “No findings” guarantees defect-free code.

## PR Review Pitfalls

- Reviewing only the patch misses contracts and call-site breakage.
- Treating analyzer success as behavioral proof misses runtime and security defects.
- Generated diffs can hide schema or dependency changes; inspect their source and generation policy.
- Failing tests may predate the PR; distinguish causality only when verified.
- A missing test is a finding only when it leaves a concrete changed behavior or regression unprotected.
- PR metadata can be stale; name the actual commit range reviewed.
- Fetching is not the same as posting, but checkout can overwrite local work; preserve the working tree.
- Review comments, approvals, requests for changes, merges, commits, and pushes are prohibited in review-only mode.

## PR Review Verification

- [ ] Exact base/head, commit range, or local diff is stated.
- [ ] Full diff and necessary surrounding context were reviewed.
- [ ] Every changed file is accounted for.
- [ ] Relevant tests, analysis, generation checks, and security checks were run or marked skipped.
- [ ] Findings include severity, file/line, evidence, impact, and correction direction.
- [ ] Findings are caused by or materially exposed by the reviewed changes.
- [ ] “No findings” is stated clearly when appropriate.
- [ ] No source modification, comment, approval, request for changes, commit, push, merge, or remote state change occurred.

## PR Review Completion Criteria

The review is complete only when the review range is explicit, all changed files are accounted for, relevant context and executable checks have been examined, actionable findings are evidence-backed and severity-ranked, and the result remains a local report with all limitations stated.