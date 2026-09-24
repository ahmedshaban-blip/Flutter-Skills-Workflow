---
name: flutter-requirements-grill
description: Clarify Flutter requirements one question at a time.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
---

# Flutter Requirements Grill

Turn an ambiguous Flutter request into an implementation-ready agreement without making the user repeat facts available in the repository. Inspect first, ask one high-value question at a time, recommend a default answer, and stop when remaining uncertainty no longer changes the implementation or risk.

## When to Use

Use before implementation when a Flutter task has one or more of these conditions:

- unclear user outcome or acceptance criteria
- multiple plausible UI, state, data, or navigation behaviors
- a request spanning several features or layers
- screenshot-based work with hidden interactions or states
- backend contracts or failure behavior that cannot be established from code
- migrations, authentication, payments, privacy, security, data loss, or release risk
- a new project or an explicit architectural decision
- conflicting repository evidence or requested behavior

Skip the grill when inspection establishes a single low-risk interpretation and the user's request already authorizes the work. Do not use it to delay a straightforward task.

## Language and Scope Rules

- Ask questions and explain options in Arabic unless the user requests another language.
- Keep code, identifiers, tests, filenames, documentation, and proposed artifact text in English unless the repository requires otherwise.
- Adapt to existing project conventions.
- Treat clean architecture, feature-based organization, and Cubit as conditional choices, not defaults; use them only when already established or explicitly approved for a new project.
- Preserve current package and SDK versions unless the user requests an upgrade or an approved requirement makes one unavoidable.
- Keep all work local. Never commit, push, open a pull request, post comments, deploy, publish, or upload.

## Core Question Rule

Ask exactly **one question per user turn**.

Every question must contain:

1. the decision that is still unresolved
2. only the options that materially affect implementation
3. a clearly labeled recommended answer
4. one short reason for the recommendation
5. a way for the user to choose a different option or provide a constraint

Use this Arabic shape unless a different language is requested:

> **السؤال:** ...؟  
> **الخيارات:** ...  
> **إجابتي المقترحة:** ...  
> **السبب:** ...

Do not attach a second question, even as a final sentence, bullet, parenthetical, or “also.” If several decisions remain, choose the highest-impact unresolved decision and wait for the answer.

## Inspect Before Asking

Use available file search, file-reading, command-execution, and image-inspection tools before the first question and between answers when new repository evidence becomes relevant.

Inspect, as applicable:

1. repository and agent instructions
2. `pubspec.yaml`, lockfiles, SDK constraints, workspace setup, flavors, and environments
3. relevant feature folders, neighboring screens, widgets, state objects, models, repositories, services, and routes
4. design tokens, shared components, localization, accessibility, themes, and assets
5. backend clients, API models, fixtures, error handling, caching, authentication, and persistence
6. tests, mocks, fakes, golden infrastructure, and standard validation commands
7. current working-tree changes
8. supplied screenshots or references, including zoomed regions when details are ambiguous

Never ask the user:

- where a file or feature is located before searching
- which state-management package is used when dependencies and code answer it
- whether the project uses clean architecture, feature folders, Cubit, routing, localization, or theming when inspection can establish it
- for package versions already recorded in project files
- what an existing screen does when tests or implementation answer it
- to paste code that is locally available

Inspection is complete when each open question is marked either **answerable from evidence** or **requires user intent**.

## Procedure

### 1. Translate the request into a provisional brief

Record internally:

- desired user outcome
- affected users and entry points
- visible behavior
- state and data changes
- external systems
- constraints explicitly stated by the user
- likely acceptance criteria
- explicit non-goals
- unknowns

Do not present assumptions as facts. This step is complete when every part of the request is represented or marked unknown.

### 2. Explore the repository and references

Follow the paths from relevant UI entry points through state, domain, and data boundaries. Compare nearby implementations before proposing new structure.

For screenshot tasks, separate:

- **observed:** directly visible hierarchy, spacing, typography, color, assets, and state
- **inferred:** hidden behavior, navigation, animation, validation, loading, empty, and failure states
- **unknown:** choices that neither code nor image establishes

This step is complete when questions answerable by inspection have been removed from the queue.

### 3. Build and rank a decision queue

Keep an internal queue ordered by impact:

1. user outcome and acceptance criteria
2. destructive, security, privacy, payment, authentication, or release risk
3. data ownership and backend contract
4. navigation and user-flow boundaries
5. behavior for loading, empty, error, offline, retry, and cancellation states
6. architecture or state-management choice only when not established by the project
7. visual and interaction details that affect implementation
8. test and rollout expectations
9. minor preferences that can safely follow repository convention

Drop any decision whose answer would not change implementation, validation, risk, or acceptance. The queue is ready when the next item is the single highest-impact unresolved user-intent decision.

### 4. Ask one question with a recommendation

Form the narrowest question that unlocks meaningful progress.

Good questions:

- distinguish two materially different behaviors
- name the default behavior inferred from repository precedent
- explain a concrete tradeoff in one sentence
- make the recommended answer easy to accept

Bad questions:

- bundle several decisions
- ask “anything else?” before presenting the synthesis
- ask for technical choices the repository already made
- present a long questionnaire
- ask broad preference questions with no implementation consequence
- recommend a package upgrade without need

This step is complete only after exactly one question has been sent and the workflow waits for the user's answer.

### 5. Incorporate the answer and re-inspect

After each answer:

1. update the brief and decision queue
2. preserve the user's wording for identifiers, values, and explicit constraints
3. inspect any newly relevant code or configuration
4. detect conflicts with repository conventions or prior answers
5. ask the next single question only if a material decision remains

If the answer introduces a high-risk choice, explain that risk in the next appropriate question or in the final approval summary. This step is complete when the answer is reflected in acceptance criteria and no evidence-backed follow-up remains unanswered.

### 6. Stop at sufficient clarity

Stop asking questions when all of the following are true:

- the user outcome is testable
- in-scope and out-of-scope behavior are distinguishable
- relevant success, loading, empty, error, offline, retry, and cancellation states are decided or safely inherited from repository convention
- data and backend boundaries are understood enough for the task
- architecture follows established conventions or an approved new-project decision
- visual ambiguity no longer blocks implementation
- the validation approach is known
- remaining assumptions are low risk, reversible, and explicitly listable

Do not seek certainty about every minor detail. Prefer an explicit assumption based on repository precedent over another low-value question.

### 7. Present the implementation agreement

When questioning is complete, summarize in Arabic unless another language was requested.

Use this structure:

#### الفهم النهائي

- user outcome
- concrete behavior
- scope and non-goals
- repository conventions to preserve
- assumptions

#### الخيارات والقرار المقترح

- viable options considered
- recommended option
- why it best fits existing conventions and constraints
- rejected options only when the tradeoff matters

#### المخاطر وخطة التراجع

- risk level: low, medium, or high
- affected data, contracts, platforms, users, or release flow
- mitigation and rollback approach
- package or SDK impact; default is no version changes

#### خطة التنفيذ

- affected areas or concrete files discovered during inspection
- smallest ordered set of changes
- no speculative refactors

#### خطة الاختبار والتحقق

- focused tests
- static analysis and formatting
- build, integration, visual, accessibility, localization, responsive, or manual checks as applicable
- how pre-existing failures will be separated from introduced failures

#### معايير القبول

- observable, testable checklist

The agreement is complete when each material user answer appears in the summary and no invented requirement appears.

### 8. Apply the risk-based approval gate

#### Low risk

If the original request already asked for implementation, proceed after the agreement without another approval question. Examples include isolated UI polish, focused tests, and narrow fixes with a proven cause.

#### Medium risk

Proceed when the request and answers clearly authorize the proposed behavior. Ask one final approval question only if an unresolved tradeoff materially changes scope, behavior, or dependencies.

#### High risk

Always ask one explicit approval question after presenting the full agreement and before modifying files.

Use this shape:

> **السؤال:** هل توافق على تنفيذ الخيار المقترح بالنطاق والمخاطر وخطة الاختبار الموضحة أعلاه؟  
> **إجابتي المقترحة:** نعم، إذا كانت خطة التراجع مناسبة لك.  
> **السبب:** التغيير عالي المخاطر ويتطلب موافقة صريحة قبل تعديل الملفات.

Silence, partial agreement, or an answer to a different question is not approval. The gate is complete only when explicit approval is recorded or the task is paused.

## Risk Guide

### Low risk

- narrow, reversible UI or copy changes
- focused tests
- isolated local logic fixes with clear contracts

### Medium risk

- several files within one feature
- state transitions with known consumers
- a necessary new dependency without version upgrades
- API mapping changes with stable contracts and tests

### High risk

- destructive migration or potential data loss
- authentication, authorization, payments, security, privacy, or permissions
- broad public API or shared-model changes
- architectural rewrite or new state-management convention
- package, Flutter, Dart, Gradle, CocoaPods, or platform-version upgrades
- release signing, store metadata, production configuration, deployment, or publication
- difficult-to-reverse changes or poorly understood blast radius

When risk is uncertain, inspect further. Classify as high risk only when the remaining uncertainty itself creates high impact; do not inflate routine work.

## Completion Criteria

The requirements grill is complete when:

- repository evidence was gathered before questioning
- no question asked for facts available in local code or configuration
- only one question was asked per user turn
- every question included a recommended answer and reason
- acceptance criteria, scope, non-goals, and assumptions are explicit
- implementation options and the recommended option are summarized
- risks, rollback, and package-version impact are stated
- the test and verification plan is proportional to risk
- high-risk work has explicit approval before any modification
- code and documentation remain English while user-facing explanation is Arabic unless requested otherwise
- no commit, push, PR comment, publication, deployment, or upload occurred

## Pitfalls

- Starting with a questionnaire instead of repository inspection.
- Asking several questions in one message through bullets or parentheticals.
- Asking the user to choose Cubit or clean architecture when the existing project already decides the issue.
- Treating clean architecture, feature-based organization, or Cubit as universal Flutter defaults.
- Converting every unknown into a question instead of using nearby code as evidence.
- Asking low-impact visual preferences before resolving data, behavior, or risk.
- Treating a screenshot as evidence for hidden states or interactions.
- Recommending package upgrades as part of unrelated work.
- Continuing to question after the task is implementation-ready.
- Seeking approval before presenting enough information for an informed decision.
- Proceeding with high-risk edits after vague or implicit approval.
- Mixing English implementation artifacts into an otherwise Arabic user explanation without need.

## Verification Checklist

- [ ] Inspected project instructions, dependencies, relevant code, tests, references, and working-tree state.
- [ ] Separated facts, inferences, assumptions, and user-intent decisions.
- [ ] Removed every question answerable from the repository.
- [ ] Asked exactly one question in each questioning turn.
- [ ] Included a recommended answer and reason with each question.
- [ ] Preserved existing architecture and package versions by default.
- [ ] Defined outcome, scope, non-goals, states, contracts, and acceptance criteria.
- [ ] Summarized options, recommendation, risks, rollback, implementation plan, and test plan.
- [ ] Received explicit approval before high-risk modification.
- [ ] Kept all activity local with no remote side effects.
