---
name: clean-arch-flutter
description: Flutter Clean Architecture execution. Use when the user has approved a Clean Architecture migration plan for a Flutter project, or when another skill needs Flutter-specific layer rules after approval.
user-invocable: true
---

Executes approved Flutter Clean Architecture refactors.

## Gate

Do not mutate code unless an approved markdown plan already exists.

Before editing, verify all of these:

- the repo is Flutter
- an approval markdown file exists under [`plans/`](../../../plans/)
- the user explicitly approved that plan
- the plan names Flutter as the selected execution path

If any check fails, route back to [clean-arch-router](../clean-arch-router/SKILL.md).

## Flutter rules

Read [../clean-arch-router/reference/shared-guardrails.md](../clean-arch-router/reference/shared-guardrails.md) first.

Then enforce these stack-specific rules:

- Prefer feature-first structure when it improves navigability.
- Within a feature, separate `presentation`, `domain`, and `data` when the scope warrants it.
- Keep widgets, screens, blocs, cubits, providers, and controllers out of `domain`.
- Keep entities and use cases framework-agnostic.
- Repository definitions belong inward, implementations outward.
- Remote data sources, local data sources, DTOs, mappers, and service adapters belong in `data`.
- Dependency wiring belongs in composition roots, setup modules, or feature installers.
- Do not move code into a `domain` folder if it still imports Flutter framework or Firebase transport details.
- Treat oversized Flutter presentation files as seams that should usually be decomposed.
- Inspect all presentation-layer files, not just screen or page entry files. Do not skip files based on naming conventions.
- Apply tiered size thresholds: screen or page entry files above roughly 150 lines, ordinary widget files above roughly 250 lines.
- Any file with multiple embedded local widgets should be flagged regardless of line count.
- If a screen or page file is oversized, extract presentational subparts into a local `widgets/` folder.
- If an ordinary widget file (not a screen) is oversized, extract embedded widgets into separate files in the same directory or a subfolder named after the parent widget.
- Keep the main screen or page file responsible for composition, state hookup, navigation wiring, and calling extracted widgets.
- Do not move business rules into extracted widgets; keep them visual and presentation-focused unless the approved plan says otherwise.
- Execute decomposition for all files listed in the approved plan. Files the user excluded before approval must not be touched.

## Steps

### 1. Re-read the approved plan

Extract the target feature boundaries, dependency inversions, and file moves from the approved markdown.

Completion criterion: every planned seam to be changed in this pass is listed before editing.

### 2. Move inward contracts first

Create or refine entities, repository abstractions, and use cases before moving outward implementations.

Completion criterion: every business-facing contract needed by the refactor exists in the inner layers.

### 3. Move outward implementations second

Shift repositories, data sources, DTOs, mappers, and integrations behind the inward contracts.

Completion criterion: persistence and integration code depends inward through contracts.

### 4. Rewire presentation

Make screens and state-management units call use cases or application-facing contracts instead of raw services.

For every presentation file the approved plan identified for decomposition (screens, pages, or ordinary widgets), split embedded UI sections into separate files. For screens and pages, extract into a local `widgets/` folder. For ordinary widget files, extract into the same directory or a subfolder named after the parent widget. Preserve the original file as the composition layer.

Completion criterion: presentation no longer reaches directly into infrastructure in the changed scope.

### 5. Validate the seam

Confirm that changed domain files are framework-agnostic and that any exception is documented.

Also confirm that any changed screen, page, or widget file remains thin enough to act mainly as composition after extraction, unless the approved plan documents an exception.

Completion criterion: every changed dependency points inward or is named as an approved exception.

