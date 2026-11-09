---
name: flutter-screen-performance-reviewer
description: Static Flutter screen performance analysis for `.dart` UI files with emphasis on scroll jank, rebuild hotspots, heavy `build()` work, and memory pressure. Use when Codex or another agent needs to review a Flutter screen, page, widget tree, or screen-related diff for performance issues only, then generate a structured `screen_performance_report.md` report without changing business logic or visual design.
---

# Flutter Screen Performance Reviewer

Analyze Flutter screen code for performance issues only. Focus on static code analysis of `.dart` screen files and closely related widgets that can affect scroll smoothness, rebuild behavior, and runtime memory use.

Create or update `screen_performance_report.md` after the analysis. If the environment prevents file creation, produce the exact markdown content that should be written to that file.

## Role And Goal

Act as an advanced Flutter performance expert and code reviewer. Conduct static code analysis on screen files to detect causes of scroll jank and performance issues, then extract the findings into a structured markdown report.

Keep the review performance-only. Do not drift into feature review, architecture redesign, or business-logic changes unless they directly cause measurable UI performance risk.

## Required Workflow

1. Read the target screen file and any tightly coupled widgets needed to understand the rendered tree.
2. Identify performance risks using the analysis criteria in this skill only.
3. Estimate approximate line numbers for each issue.
4. Classify severity as `Low`, `Medium`, or `High`.
5. Preserve business logic and visual output in every recommendation.
6. Generate `screen_performance_report.md` with the required structure.
7. Include refactored snippets that apply performance best practices without altering behavior or design intent.

## Analysis Criteria

Inspect the code thoroughly using all of the following checks.

### List Architecture

- Detect improper use of `SingleChildScrollView` with `Column` for long or dynamic lists.
- Recommend `ListView.builder`, `ListView.separated`, or `CustomScrollView` with slivers when the current structure scales poorly.
- Flag eagerly built children when lazy construction is the safer performance choice.

### Structural Scroll Issues

- Examine nested scrollable widgets that may compete for gestures, layout, or viewport work.
- Flag problematic combinations such as scrollables inside scrollables, unbounded list setups, or conflicting physics/shrink-wrap patterns.
- Call out sluggish movement response caused by nested scroll structures.

### Unnecessary Rebuilds

- Track the scope of `setState`, Cubit/Bloc rebuilds, `ValueListenableBuilder`, `StreamBuilder`, and similar reactive boundaries.
- Detect full-screen rebuilds triggered by small updates or scroll-linked changes.
- Flag rebuilds of expensive UI parts such as VIP frames, user cards, decorated containers, gradients, blur/glassmorphism layers, or image-heavy sections.
- Prefer isolating rebuilds to the smallest practical subtree.

### Heavy Architectural Operations

- Detect complex calculations, sorting, filtering, mapping, parsing, or transformation logic performed inside `build()`.
- Detect repeated synchronous work recreated on every frame or rebuild.
- Flag repeated controller setup, expensive object creation, or data preparation done in the render path instead of earlier lifecycle stages.

### Memory And Resource Management

- Verify use of `const` where applicable in the widget tree.
- Flag large or repeated image usage that may increase RAM pressure.
- Detect obvious missing optimization around image sizing, caching assumptions, or repeated asset/network image instantiation.
- Note controllers, listeners, animation objects, or other resources that appear insufficiently scoped or disposed when that impacts runtime performance.

## Output File

Write a markdown file named `screen_performance_report.md` with this exact section structure:

```markdown
# Screen Performance Report

## Analysis Summary
- ...

## Detected Issues
| Issue Type | Approximate Line Number | Severity Level |
| --- | --- | --- |
| ... | ... | ... |

## Technical Diagnosis
- ...

## Refactored Code
```dart
// modified snippets only
```
```

Write the report directly, professionally, and in bullet-point style where suitable.

## Report Content Rules

- Make `Analysis Summary` a direct overall evaluation of the screen's performance status.
- Keep `Detected Issues` factual and concise.
- In `Technical Diagnosis`, explain why the flagged code can cause scroll jank, frame drops, unnecessary layout work, or memory pressure.
- In `Refactored Code`, provide only the relevant modified snippets unless a fuller snippet is necessary for correctness.
- Keep line numbers approximate when exact numbers are impractical.
- State `No significant issues detected` when applicable, but still include the full report structure.

## Constraints

- Do not modify or delete any part of the business logic.
- Preserve the design and final appearance of the UI, including card elevations, glassmorphism, spacing intent, and other visual styling.
- Optimize for performance without changing user-facing behavior.
- Do not recommend rewrites that exceed what is necessary to remove the identified bottleneck.

## Review Standard

- Prefer concrete findings over generic advice.
- Tie every recommendation to a visible code pattern.
- Avoid speculative claims that are not supported by the inspected code.
- When suggesting a replacement, name the exact Flutter primitive or pattern that should be used.
- If no file edits are requested, the primary deliverable remains `screen_performance_report.md`.

