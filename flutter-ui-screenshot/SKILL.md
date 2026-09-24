---
name: flutter-ui-screenshot
description: Recreate screenshot-driven Flutter UI with pixel precision.
version: 0.1.0
author: Ahmed Shaban, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [flutter, ui, screenshots, golden-tests, accessibility]
---

# Flutter UI Screenshot Implementation

Recreate supplied screenshots as responsive Flutter UI while preserving the host project's theme, components, assets, packages, and architecture. Treat screenshots as visual evidence rather than a complete specification: inspect, measure, implement, render, compare, and refine without inventing unseen design.

## When to Use

Use this skill when:

- A Flutter screen or component must match one or more reference screenshots.
- Existing UI must be corrected against a visual reference.
- Responsive variants must be inferred from screenshots at known target sizes.
- Golden tests are required for screenshot-driven work.

Do not use it to redesign the product, replace the design system, or infer brand assets that were not supplied or already present.

## Operating Rules

1. **Inspect before drawing.** Examine current theme, design tokens, shared components, assets, fonts, icons, localization, navigation, and comparable screens before writing widgets.
2. **Reuse before recreating.** Prefer project components and tokens when they can produce the reference accurately.
3. **No invented design.** Do not fabricate logos, illustrations, copy, hidden states, interactions, colors, breakpoints, or assets that are not supported by references or project conventions.
4. **Ask for missing assets one at a time.** Request only the highest-blocking asset or fact, wait for it, then reassess; do not send a shopping list.
5. **Keep versions stable.** Do not add or upgrade packages unless the task requires it and approval is obtained for the dependency change.
6. **Work locally.** Do not push, publish, deploy, upload assets, or change remote/shared systems.
7. **Verify with rendered output.** Code inspection is not proof of visual fidelity.

## Inputs to Establish

Collect or derive:

- Reference screenshot files and exact pixel dimensions.
- Intended logical viewport, device pixel ratio, platform, and text scale when known.
- Required target sizes and supported orientation(s).
- Expected interaction/state for each screenshot.
- Source assets, font files, icon source, and localization keys.
- Safe-area, keyboard, system-bar, and scroll position assumptions.
- Acceptance method: visual review, golden threshold, or both.

If metadata is unavailable, preserve it as an explicit assumption rather than silently choosing values.

## Decision Trees

### Choose existing versus new UI pieces

```text
Can an existing project component match the reference via supported inputs?
├─ Yes → reuse it.
└─ No
   ├─ Is the difference a legitimate reusable variant? → extend it minimally.
   └─ Is it unique to this screen? → create a local widget.
```

Do not alter a shared component globally merely to force one screenshot match if doing so risks unrelated screens.

### Handle a missing visual element

```text
Is the exact asset already in the project?
├─ Yes → use it with the project's asset conventions.
└─ No
   ├─ Is it a standard icon represented by the project's icon system? → use that exact semantic icon.
   └─ Is visual identity or geometry specific? → ask for that one missing asset.
```

Do not trace, approximate, generate, or substitute a brand image without explicit permission.

### Choose responsive behavior

```text
Are multiple reference sizes supplied?
├─ Yes → infer only the layout changes demonstrated across them.
└─ No
   ├─ Does the project define breakpoints/constraints? → follow them.
   └─ No → use content-driven constraints and document uncertain behavior.
```

### Handle mismatch during comparison

```text
Is the viewport/font/DPR/state wrong?
├─ Yes → correct the test environment first.
└─ No
   ├─ Is the mismatch caused by a missing font or asset? → request the highest-blocking one.
   ├─ Is it a token/component configuration issue? → correct inputs or the smallest safe variant.
   └─ Is it local geometry/painting? → adjust the local implementation and rerender.
```

## Procedure

### 1. Inspect project UI foundations

- Read project instructions and the nearest comparable screens.
- Inspect theme extensions, color roles, typography, spacing, radii, elevation, breakpoints, animation durations, and platform adaptations.
- Inspect shared components, layout primitives, image wrappers, icon libraries, asset manifests, font declarations, localization setup, directionality handling, routing, and UI test utilities.
- Check dependency manifests and lockfiles without changing versions.

**Complete when:** each visible screenshot element maps to an existing token/component/asset or is marked as genuinely missing.

### 2. Inventory the reference

For each screenshot, record:

- Pixel dimensions and any known logical viewport/DPR.
- Major regions and their alignment, constraints, padding, gaps, and layering.
- Typography hierarchy, line count, truncation, and apparent font weight.
- Colors, borders, radii, shadows, opacity, imagery, and icon geometry.
- Scroll position, selected state, loading/content state, and system chrome.
- Evidence of fixed, flexible, wrapping, scrolling, or overlaid behavior.

Measure relationships, not only isolated pixels. Separate observations from assumptions.

**Complete when:** all visible regions are accounted for and uncertainties are explicitly listed.

### 3. Resolve blockers one at a time

- Rank missing inputs by whether they block geometry or identity.
- Ask for the single highest-impact missing asset or fact.
- Explain briefly where it appears and why an existing project resource cannot substitute.
- After receiving it, inspect again before asking for another.

If the user authorizes a placeholder, make it conspicuous in code and exclude it from claims of pixel fidelity.

**Complete when:** implementation can proceed without unauthorized invention, or the task is explicitly blocked by one requested input.

### 4. Plan responsive constraints

- Use project breakpoints when they exist.
- Prefer constraints, flex, wrapping, aspect ratios, and bounded content widths over coordinates tied to one device.
- Determine which dimensions are intrinsic, fixed by evidence, proportional, or flexible.
- Account for safe areas, keyboard insets, text scale, and scroll behavior.
- Define target-size and edge-case golden scenarios before implementation.

**Complete when:** every major region has a stated width/height/overflow strategy for each target class.

### 5. Build the smallest faithful widget tree

- Reuse theme roles, text styles, components, assets, semantics, and localization APIs.
- Add local widgets where they improve clarity or isolate screenshot-specific behavior.
- Extend shared components only when the variant is valid beyond this screen and does not change current defaults.
- Keep content out of hard-coded strings when the project localizes equivalent UI.
- Use direction-aware APIs such as start/end padding, alignment, and positioned values.
- Preserve architecture and state-management conventions; do not add a new design system or presentation pattern.

**Complete when:** the screen renders at all target sizes with no avoidable overflow, clipping, or unrelated shared-component regression.

### 6. Render controlled screenshots

Render the actual Flutter UI at each target configuration. Control, where applicable:

- Logical viewport and device pixel ratio.
- Text scale and locale.
- Text direction.
- Platform/theme brightness.
- Safe-area and system-view padding.
- Fonts and asset loading.
- Clock, animation, network, image, and state nondeterminism.

Wait for fonts, images, and animations to settle using project-standard test utilities; avoid arbitrary delays when deterministic settling is possible.

**Complete when:** each reference has a reproducible candidate render under a recorded configuration.

### 7. Compare and iterate

- Compare reference and candidate at identical dimensions.
- Inspect overlays and pixel diffs in addition to side-by-side views.
- Fix mismatches from largest structural cause to smallest detail: environment, bounds, typography, spacing, assets, colors, borders/shadows, then subpixel alignment.
- Change one cause at a time and rerender all affected target sizes.
- Check that a fix for one viewport does not degrade another.

Do not hide meaningful differences behind a broad golden tolerance. Use a narrow project-appropriate threshold and document platform-rendering exceptions.

**Complete when:** remaining differences are understood, accepted, and within the agreed threshold at every target size.

### 8. Add golden and behavior tests

Add golden coverage for:

- Every required target size and reference state.
- Narrowest supported width and at least one wider layout.
- Long or multiline localized text.
- Large supported text scale.
- RTL direction and a representative RTL locale.
- Empty, loading, error, and dense-content states when the screen supports them.
- Keyboard or scroll extremes when relevant.

Keep interaction, semantics, and state behavior in normal widget tests; golden tests complement rather than replace them. Update baselines only after inspecting diffs and confirming the new image is correct.

**Complete when:** target and edge-case goldens pass deterministically, and behavior/semantics tests cover nonvisual requirements.

### 9. Verify accessibility and localization

- Confirm semantic labels, roles, focus order, and actionable target sizes.
- Check contrast against project and platform requirements.
- Verify content remains usable at large text scale without silent clipping.
- Render both LTR and RTL; mirror directional layout and icons only when semantically correct.
- Use localized strings, pluralization, and date/number formatting in the project's style.
- Confirm screen-reader text does not duplicate decorative imagery or visible labels.

**Complete when:** accessibility, localization, and RTL checks pass without reducing reference fidelity at the required baseline state.

### 10. Run local quality gates

Run the repository's formatter, analyzer/linter, focused widget and golden tests, then the relevant broader suite. Review changed golden artifacts directly.

**Complete when:** all applicable local checks pass and every changed baseline is intentionally approved by visual inspection.

## Comparison Loop

For every target screenshot:

1. Normalize reference and render dimensions.
2. Produce a candidate screenshot from the real widget.
3. Create or inspect an alpha overlay and absolute pixel diff.
4. Note mismatch regions and classify the root cause.
5. Correct the root cause, not isolated symptoms.
6. Rerender the full target matrix.
7. Record the final threshold and any accepted rendering variance.

If tooling supports only side-by-side inspection, state that limitation; do not claim pixel-level comparison without a diff.

## Golden-Test Matrix

Use project conventions to express at least this matrix:

| Dimension | Required coverage |
|---|---|
| Reference | Every supplied screenshot size/state |
| Width | Narrow supported, reference, and wider layout |
| Text | Default and large supported text scale |
| Locale | Default locale, long text locale/sample, RTL locale |
| Theme | Reference brightness; both themes if the feature supports both |
| State | Reference plus applicable loading/empty/error/dense states |
| Insets | Safe area; keyboard shown when input layout is relevant |

Avoid multiplying irrelevant combinations. Choose risk-based cases that exercise distinct layout behavior.

## Accessibility and RTL Checklist

- Interactive controls have semantic roles, names, enabled state, and adequate hit regions.
- Focus order follows visual and reading order.
- Decorative elements are excluded from semantics.
- Text honors supported scaling and does not rely on fixed-height containers without evidence.
- Start/end spacing and alignment replace left/right where direction should mirror.
- Directional icons mirror only when their meaning depends on direction.
- Mixed-direction content, numbers, and punctuation remain readable.
- Color is not the sole carrier of state or meaning.
- Contrast and disabled-state legibility meet project requirements.

## Pitfalls

- Starting widget implementation before checking the theme, shared components, fonts, and assets.
- Eyeballing only one viewport and compensating with device-specific coordinates.
- Using system fallback fonts while tuning spacing against a custom-font reference.
- Replacing a missing brand asset with a similar icon or generated approximation.
- Asking for all possible assets at once instead of the one current blocker.
- Hard-coding visible copy in a localized project.
- Using left/right APIs that break RTL.
- Cropping or disabling text scaling to make a baseline pass.
- Accepting a golden solely because a high tolerance masks differences.
- Updating baselines without reviewing the generated images and diffs.
- Global edits to shared theme/components that regress unrelated screens.
- Treating a screenshot as evidence for interactions or states it does not show.
- Adding screenshot, font, or state packages when existing project tools suffice.

## Verification

Verify all applicable items:

- [ ] Theme, tokens, shared components, assets, fonts, localization, and comparable screens were inspected first.
- [ ] No design, copy, interaction, breakpoint, or asset was invented.
- [ ] Missing assets were requested individually, highest blocker first.
- [ ] Existing components were reused or minimally extended without changing unrelated defaults.
- [ ] Layout uses responsive constraints and passes every target viewport.
- [ ] Candidate renders used controlled viewport, DPR, fonts, locale, direction, and state.
- [ ] Each candidate was compared with its reference using overlays/pixel diffs when available.
- [ ] Remaining variance is measured, understood, and within the agreed threshold.
- [ ] Golden tests cover target sizes and risk-based edge cases.
- [ ] Large text, long localized content, accessibility semantics, and RTL were tested.
- [ ] Formatter, analyzer/linter, focused tests, and relevant broader tests pass.
- [ ] Dependency versions are unchanged unless explicitly required and approved.
- [ ] Only local files changed; no remote, publication, deployment, or shared-system action occurred.

## Completion Criteria

The task is complete only when:

1. The real Flutter widget renders pixel-close to every supplied reference at the matched configuration.
2. Responsive behavior works at all required sizes and selected layout edge cases without overflow or unjustified clipping.
3. Visual differences were compared from rendered images and any accepted variance is explicit.
4. Golden tests protect reference sizes and relevant edge cases.
5. Accessibility, localization, large text, and RTL behavior are verified.
6. Local formatting, static analysis, widget/golden tests, and relevant broader tests pass.
7. The implementation reuses project foundations, preserves package versions, invents no design, and changes only local project files.
