# Shared Clean Architecture Guardrails

These guardrails apply to every stack.

## Non-negotiable laws

1. Folder separation alone does not count as Clean Architecture.
2. Dependency direction matters more than naming.
3. Business rules belong inward and must stay independent from framework details.
4. Use cases or application services coordinate behavior through abstractions.
5. Repositories are inward contracts, outward implementations.
6. Infrastructure owns transport, persistence, third-party SDKs, filesystem, and network details.
7. Presentation may depend on inward-facing contracts, never directly on persistence or transport details unless the exception is named and approved.

## Finding heuristics

Classify each finding into exactly one priority level. Not every large or messy file is an architectural violation. Reserve the violation label for cases that break dependency direction or layer separation. Use the improvement label for files that need decomposition for maintainability.

### Critical Violations

Direct breaches of dependency direction or layer separation. Treat these as violations unless the plan names a deliberate exception:

- widgets, components, routes, pages, or screens creating API clients, database calls, or SDK calls directly
- entities importing framework types
- business rules implemented inside the presentation layer instead of domain or use-case layer
- UI files mixing rendering logic with data transformation or mapping

### Moderate Violations

Real architectural violations but lower severity:

- hooks, controllers, blocs, cubits, providers, or view models containing raw transport or persistence logic
- mappers omitted where DTOs and entities have different responsibilities
- complex validation logic inside a widget or component instead of a form controller, validator, or use case
- widgets handling complex navigation logic that belongs at the screen or router level
- state management logic embedded directly inside a widget or component instead of a proper state holder (bloc, cubit, provider, controller, store)

### Decomposition Improvements

Structurally sound files that need splitting for maintainability — not Clean Architecture breaches:

- utility folders becoming cross-layer dumping grounds
- a single presentation file containing multiple classes, widgets, or components
- the same UI section or component logic duplicated across multiple files (extraction candidate)
- components or widgets receiving excessive dependencies or parameters (likely needs splitting or redesign)
- hardcoded strings or values in the UI instead of constants or localization
- files exceeding the tiered size thresholds (see the router skill for stack-specific numbers)
- crowded or deeply nested UI trees that should be extracted even if they sit below the numeric threshold

## Migration rules

- move seams, not chaos
- preserve behavior while improving boundaries
- prefer small inward seams over one massive rewrite
- document every approved exception in the plan

