# Verify behavior outside screenshots

Screenshots can judge visible presentation, not interaction, accessibility or browser behavior. Run relevant checks on the last kept build before reporting.

- Keyboard only: logical tab order, visible focus, skip links, activation, Escape behavior, focus return after dialogs/menus, and no keyboard traps.
- Screen reader: meaningful names/roles/states, heading order, landmarks, form labels/errors, and status announcements. Check a screen reader where practical.
- Responsive: narrow phone (320–390 CSS px), tablet, desktop, zoom at 200%, text resizing, horizontal overflow, long translated strings and RTL if supported.
- Interactions changed: links, menus, dialogs, forms, validation, loading/empty/error states, pagination and scroll restoration.
- Respect `prefers-reduced-motion`; verify sticky/fixed UI, overlays and mobile virtual keyboard behavior.
- Browser console/network: no uncaught errors, failed assets or layout shifts that affect the flow.

Use automated accessibility and regression tests where practical, but manually reproduce findings. Recheck after fixes. If a fix changes the judged appearance, recapture and rejudge within budget or report it as unverified. Report what you tested and what remains unchecked.
