# The route with no reviewer

Use when the user has no second session available, or a model that cannot read images. Say once, plainly, that this cannot verify that the screen improved — it only applies known-good rules.

Work in this order on a Flutter screen, one commit per item, capturing before/after for the user (not for a judge):

**Layout and rhythm**
- One spacing scale (4/8/16/24/32) used everywhere; no stray `12` and `14`. Padding inside a card matches between siblings.
- Align on a grid: leading edges of titles, values and icons line up down the screen.
- Touch targets ≥ 48dp, and gaps between tappable rows ≥ 8dp.
- Nothing overflows at 320dp wide; long text wraps or ellipses deliberately, not by accident.
- Safe areas respected: no content under the status bar, the notch, or the gesture bar.

**Type**
- One type scale (e.g. `displaySmall`, `titleMedium`, `bodyMedium`, `labelSmall` from Material 3) — pick tokens, stop using raw `fontSize`.
- Line height set for body text (1.4–1.6); headings tighter (1.1–1.25).
- Contrast ≥ 4.5:1 for body, ≥ 3:1 for large text and icons. Check with the theme's `colorScheme.onSurface` rather than `Colors.grey`.
- Text scale 1.3 does not clip labels or break rows.

**Colour and theme**
- Use `Theme.of(context).colorScheme`, never hard-coded hex; dark mode is a real state, not an afterthought.
- One accent for primary action per screen; destructive actions are not the accent colour.
- Surfaces have a reason to differ (elevation or tonal), not decoration.

**States**
- Every screen that loads has loading, empty, error and success states designed — not just the happy path.
- Disabled controls look disabled; focus rings visible on keyboard navigation.
- Destructive actions get confirmation; the confirm label says the action, not "OK".

**Content**
- Every element earns its place: if removing it does not hurt the task, remove it.
- Labels speak the user's words, in the app's chosen language, with consistent sentence case.
- Numbers, dates and units are formatted for the locale, not concatenated strings.

**Platform fit**
- Back gesture and Android back button do the expected thing from every screen and sheet.
- Pull-to-refresh on lists; keyboard dismisses on scroll where appropriate.
- `SnackBar`/`Sheet`/`Dialog` chosen by weight: transient → snackbar, blocking → dialog, contextual → bottom sheet.

Report as a checklist with `done / skipped / why`, and show the before/after captures to the user. Never claim a score.
