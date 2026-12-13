# Manual route without an image reviewer

Use this only if no separate image-capable reviewer is available. State clearly that a checklist cannot verify whether the design improved. Apply known-good heuristics, one focused commit at a time, and show before/after screenshots to the user.

## Layout and responsive behavior
- Test 320–390 CSS px, tablet and desktop; no accidental horizontal scrolling or clipped controls.
- Use a consistent spacing scale and align related content; avoid unnecessary cards, borders and decoration.
- Ensure content reflows naturally; avoid fixed widths/heights that break with zoom, translations or longer data.
- Keep touch targets comfortable (roughly 44×44 CSS px or larger) and separate adjacent actions.
- Check sticky headers, sidebars, dialogs and menus at short viewport heights.

## Type and contrast
- Use a deliberate type scale and readable line length/line-height. Support browser zoom and text enlargement.
- Check text contrast (WCAG AA target: 4.5:1 for normal text, 3:1 for large text and meaningful UI graphics).
- Do not encode meaning by color alone; keep focus indicators visible.

## Interaction and accessibility
- Semantic HTML first: buttons for actions, links for navigation, labels for inputs, landmarks and ordered headings.
- Every interactive control works with keyboard; focus order is logical, visible and not trapped.
- Add useful alt text for meaningful images; empty alt for decorative images.
- Design loading, empty, error, success, disabled and validation states.
- Respect reduced motion and avoid hover-only interactions.

## Content and polish
- Make the primary task/action clear; remove elements that do not support it.
- Use consistent labels, capitalization, date/number formats and locale-aware content.
- Check long names, missing images, slow network and error responses.

Report each item as `done / skipped / why`, include before/after screenshots, and never claim a numeric score.
