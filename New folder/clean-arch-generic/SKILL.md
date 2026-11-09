---
name: clean-arch-generic
description: Generic fallback for Clean Architecture planning and execution in mixed or unsupported stacks.
user-invocable: true
disable-model-invocation: true
---

Fallback Clean Architecture executor for mixed or unsupported stacks.

## Gate

Do not mutate code unless an approved markdown plan already exists.

Before editing, verify all of these:

- the router selected the generic path
- an approval markdown file exists under [`plans/`](../../../plans/)
- the user explicitly approved that plan

If any check fails, route back to [clean-arch-router](../clean-arch-router/SKILL.md).

## Generic laws

Read [../clean-arch-router/reference/shared-guardrails.md](../clean-arch-router/reference/shared-guardrails.md) first.

If a plan includes screen, page, or route-entry splitting rules, prefer to keep the detailed extraction behavior in the stack-specific execution skills whenever a concrete stack path exists.

When inspecting presentation files, apply the same exhaustive inspection and tiered classification described in [../clean-arch-router/reference/shared-guardrails.md](../clean-arch-router/reference/shared-guardrails.md). Do not skip files based on naming conventions like screen, page, widget, or component. Classify findings as Critical Violations, Moderate Violations, or Decomposition Improvements.

Then enforce these abstractions:

- identify stable business policy
- isolate side effects at the edges
- invert dependencies around business-facing contracts
- separate delivery from application logic
- separate persistence and integration details from core policy

## Steps

### 1. Re-read the approved plan

Extract the architectural seams, constraints, and approved exceptions from the markdown plan.

Completion criterion: the changed scope and target seams are explicitly listed before editing.

### 2. Carve inward policy

Create stable business-facing contracts and move policy inward.

Completion criterion: business policy no longer depends on outward technical details in the changed scope.

### 3. Push side effects outward

Wrap transport, persistence, SDK, and integration behavior behind outward adapters.

Completion criterion: side effects are reachable through inward-facing seams.

### 4. Rewire callers

Make delivery surfaces depend on inward contracts instead of raw implementations.

Completion criterion: changed callers no longer reach directly into infrastructure.

### 5. Validate the seam

Check dependency direction and document any approved exception.

Completion criterion: every changed dependency points inward or is named as an approved exception.

