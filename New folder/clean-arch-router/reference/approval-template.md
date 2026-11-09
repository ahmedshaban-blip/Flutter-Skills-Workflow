# Clean Architecture Approval Template

Use this structure exactly. Replace the placeholders with repo-specific findings.

## 1. Request summary

- Requested outcome:
- Scope in this pass:
- Out-of-scope items:

## 2. Detected stack

- Primary stack:
- Detection evidence:
- Selected execution skill:

## 3. Current architecture snapshot

- Current top-level shape:
- Main business areas or features:
- Existing state-management or dependency-injection approach:
- Existing data-access approach:

## 4. Findings

### 4a. Critical Architectural Violations

Direct breaches of dependency direction or layer separation.

List each finding as:

1. **Finding**
   - File(s):
   - Evidence:
   - Why it breaks Clean Architecture:
   - Impact:

### 4b. Moderate Architectural Violations

Real violations but lower severity.

List each finding as:

1. **Finding**
   - File(s):
   - Evidence:
   - Why it breaks Clean Architecture:
   - Impact:

### 4c. Decomposition Improvements

Large, crowded, or duplicated files that need structural improvement but do not break architectural rules.

List each finding as:

1. **Finding**
   - File(s):
   - Current size / embedded widget or component count:
   - Recommended action:

## 5. Target architecture shape

Describe the intended shape. Prefer feature-first organization when it makes the domain easier to navigate.

Minimum expectation:

- inner policy layers are framework-agnostic
- outer implementation layers depend inward
- repository contracts sit inward, implementations sit outward

## 6. Dependency-direction rules

- Domain must not depend on framework, transport, persistence, or SDK details.
- Application or use-case logic may depend on abstractions only.
- Infrastructure may implement abstractions and depend inward.
- Presentation may call application-facing contracts, not persistence details.
- Approved exceptions:

## 7. Migration steps

Write an ordered, concrete sequence. Each step should change one coherent architectural seam.

## 8. Files and folders likely to change

- Create:
- Move:
- Update:
- Delete, if any:

## 9. Risks and compatibility notes

- Build risk:
- Runtime risk:
- State or data migration risk:
- Test impact:

## 10. Approval gate

Implementation must not begin until the user explicitly approves this plan.

You may exclude specific files or findings from this plan before approving. Any file not explicitly excluded will be addressed during execution. Decomposition Improvements (section 4c) can be deferred entirely if they are not a current priority.

