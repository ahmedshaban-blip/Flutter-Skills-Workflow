---
name: clean-arch-router
description: Route Clean Architecture migrations. Use when the user wants to refactor an existing codebase into Clean Architecture, split a project into proper layers, analyze architectural violations before refactoring, or when another skill needs stack detection and an approval-first migration plan.
user-invocable: true
---

Routes Clean Architecture work. Detects stack, inventories violations, writes the approval plan, then stops.

## Leading word

Use **gate** as the execution anchor. This skill opens only the planning gate. It never opens the mutation gate.

## Steps

### 1. Read the repo shape

Inspect the repository structure, dependencies, framework markers, and major entry points.

Detect one of these outcomes:

- Flutter
- React
- Next.js
- mixed or unsupported

Completion criterion: the primary stack or fallback route is explicitly identified with evidence from the repo.

### 2. Inventory findings across all project files

Look for violations against Clean Architecture and decomposition issues, not just naming or folder shape. Inspect **every file** in the project — do not skip files based on naming conventions like screen, page, widget, or component.

#### Graduated inspection strategy

Follow this order to stay thorough without losing focus:

1. Run `list_dir` on all project directories to build a complete map of the project structure.
2. Run `grep_search` for known violation patterns: direct API or database calls in UI files, framework imports in domain files, persistence logic in state holders, and similar signals from [reference/shared-guardrails.md](reference/shared-guardrails.md).
3. Read **every file in the presentation and UI layers** to check size, structure, embedded widgets or components, and dependency direction.
4. Read domain and data layer files to verify that dependency direction points inward and contracts exist where needed.

#### Classification

Classify each finding into exactly one of these priority levels:

- **Critical Violation**: direct breach of dependency direction or layer separation (e.g., UI making API calls, business rules in presentation, entities importing framework types).
- **Moderate Violation**: a real architectural violation but lower severity (e.g., complex validation in a widget, state management embedded in a component, mixed rendering and data mapping).
- **Decomposition Improvement**: the file is structurally sound but too large, crowded, or duplicated and needs splitting for maintainability — not a Clean Architecture breach.

Not every large or messy file is a violation. Reserve the violation label for cases that break dependency direction or layer separation. Use the improvement label for files that need decomposition for maintainability.

#### Size thresholds

Apply tiered thresholds when assessing file size:

- **Screen or page entry files**: above roughly 150 lines (Flutter) or 200 lines (React / Next.js)
- **Ordinary widget or component files**: above roughly 250 lines (Flutter) or 300 lines (React / Next.js)
- **Any file with multiple embedded local widgets or components**: always flag regardless of line count
- **Crowded or deeply nested UI trees**: flag even if below the numeric threshold

Read [reference/shared-guardrails.md](reference/shared-guardrails.md) before finalizing the inventory.

Completion criterion: every finding across all inspected files is captured with the affected file named, the finding classified by priority, and the evidence stated.

### 3. Choose the execution skill

Route to exactly one implementation path:

- [clean-arch-flutter](../clean-arch-flutter/SKILL.md) for Flutter
- [clean-arch-react](../clean-arch-react/SKILL.md) for React
- [clean-arch-nextjs](../clean-arch-nextjs/SKILL.md) for Next.js
- [clean-arch-generic](../clean-arch-generic/SKILL.md) for mixed or unsupported stacks

Completion criterion: one downstream skill is selected and the reason for that route is stated.

### 4. Write the approval plan

Before any code mutation, create a markdown approval file under [`plans/`](../../../plans/) using [reference/approval-template.md](reference/approval-template.md).

The plan must include:

- request summary
- detected stack
- current architecture snapshot
- findings inventory, classified by priority (Critical Violations, Moderate Violations, Decomposition Improvements)
- target architecture shape
- dependency-direction rules
- migration steps
- files and folders likely to change
- risks, constraints, and exceptions
- selected execution skill
- explicit approval gate with a note that the user may exclude specific files or findings before approving

If presentation-structure splitting is part of the plan, include:

- the candidate files (screens, pages, route entries, **and ordinary widgets or components**)
- the heuristic that triggered the split recommendation
- the local extraction target such as `widgets/` or `components/`, or the same directory or a subfolder named after the parent widget or component for non-screen files
- the expectation that the entry file remains a composition layer after extraction

Completion criterion: the approval markdown exists, is specific to the current repo, and names the downstream skill.

### 5. Stop at the gate

After writing the plan, stop. Do not mutate code. Do not delegate implementation yet. Wait for explicit user approval.

Completion criterion: no project code has been edited and the user has a concrete plan to approve or revise.

## Routing rules

- If stack evidence is mixed, ambiguous, or incomplete, prefer [clean-arch-generic](../clean-arch-generic/SKILL.md).
- If the user asks to skip planning and edit immediately, refuse the mutation gate and write the approval plan first.
- If the user already supplied an approved markdown plan, verify that it enforces the guardrails in [reference/shared-guardrails.md](reference/shared-guardrails.md) before routing execution.

## Failure modes

- **Shallow routing**: choosing a stack from file extensions alone without checking dependencies and entry points.
- **Folder theater**: proposing folders without dependency-direction fixes.
- **Gate bypass**: allowing mutation before an approval file exists.
- **File skipping**: inspecting only screens or pages and ignoring ordinary widget or component files that may contain violations or need decomposition.
- **Over-labeling**: classifying every large file as an architectural violation instead of distinguishing true violations from decomposition improvements.

