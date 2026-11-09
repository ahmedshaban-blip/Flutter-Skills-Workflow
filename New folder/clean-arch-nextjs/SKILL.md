---
name: clean-arch-nextjs
description: Next.js Clean Architecture execution. Use when the user has approved a Clean Architecture migration plan for a Next.js project, or when another skill needs Next.js-specific client/server boundary rules after approval.
user-invocable: true
---

Executes approved Next.js Clean Architecture refactors.

## Gate

Do not mutate code unless an approved markdown plan already exists.

Before editing, verify all of these:

- the repo is Next.js
- an approval markdown file exists under [`plans/`](../../../plans/)
- the user explicitly approved that plan
- the plan names Next.js as the selected execution path

If any check fails, route back to [clean-arch-router](../clean-arch-router/SKILL.md).

## Next.js rules

Read [../clean-arch-router/reference/shared-guardrails.md](../clean-arch-router/reference/shared-guardrails.md) first.

Then enforce these stack-specific rules:

- Separate domain logic from route handlers, server actions, and UI.
- Keep request and response shaping in adapters, not in use cases.
- Prevent direct ORM, database, or transport leakage into pages, components, and client hooks.
- Distinguish server-only infrastructure from reusable application logic.
- Repository contracts belong inward, implementations outward.
- `app/` structure or route placement does not define the architecture by itself.
- Shared server utilities must not become cross-layer dumping grounds.
- Treat oversized Next.js presentation files as seams that should usually be decomposed.
- Inspect all presentation-layer files, not just route-entry files under `app/` or `pages/`. Do not skip files based on naming conventions.
- Apply tiered size thresholds: route-entry files above roughly 200 lines, ordinary component files above roughly 300 lines.
- Any file with multiple embedded local components should be flagged regardless of line count.
- If a route-entry file is oversized, extract presentational subparts into a local `components/` folder.
- If an ordinary component file (not a route entry) is oversized, extract embedded components into separate files in the same directory or a subfolder named after the parent component.
- Keep the main route-entry file responsible for composition, boundary wiring, and calling extracted components.
- Do not move business rules, transport shaping, or infrastructure calls into extracted components unless the approved plan names the exception.
- Execute decomposition for all files listed in the approved plan. Files the user excluded before approval must not be touched.

## Steps

### 1. Re-read the approved plan

Extract the target feature boundaries, dependency inversions, and file moves from the approved markdown.

Completion criterion: every planned seam to be changed in this pass is listed before editing.

### 2. Build inward contracts

Create or refine domain models, use cases, and repository interfaces first.

Completion criterion: every inward contract needed by the refactor exists before adapter rewiring.

### 3. Move adapters outward

Place route handlers, server actions, persistence adapters, external service clients, and serializers around the inner layers.

Completion criterion: transport and persistence depend inward through contracts.

### 4. Rewire server and client surfaces

Make pages, components, handlers, and actions call application-facing seams rather than raw infrastructure.

For every presentation file the approved plan identified for decomposition (route entries or ordinary components), split embedded UI sections into separate files. For route entries, extract into a local `components/` folder. For ordinary component files, extract into the same directory or a subfolder named after the parent component. Preserve the original file as the composition layer.

Completion criterion: presentation and transport surfaces no longer reach directly into infrastructure in the changed scope.

### 5. Validate the seam

Check dependency direction and document any approved exception.

Also confirm that any changed route-entry or component file remains thin enough to act mainly as composition after extraction, unless the approved plan documents an exception.

Completion criterion: every changed dependency points inward or is named as an approved exception.

