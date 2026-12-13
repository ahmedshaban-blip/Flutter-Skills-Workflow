# Verify changed behavior

Screenshots cannot show these. Run them on the last kept build before you report.

Exercise the changed flows on the last kept build, on the device you captured from. Use the agreed languages, themes and text scales. Choose checks that apply to the changed surface.

- Navigate with a hardware keyboard and with TalkBack or VoiceOver: focus order, focus visibility, activation, dismissal and focus return. Check input composition if Enter or Escape is intercepted.
- Flutter: test at 320dp wide and with `MediaQuery.textScalerOf` at 1.3; a `ListView` or `Row` that overflows only at that scale is the usual defect. Check clipping, wrapping and scrolling, including right-to-left layouts when in scope.
- For sheets, dialogs and FABs: open them, scroll the content behind, rotate, and open the on-screen keyboard. Check placement above the keyboard and at the screen edges.
- For asynchronous changes, check slow loads, failures, retries and selection changes while the control is open.

Reproduce defects before fixing them. Use regression tests where practical. Recheck affected behavior after fixes. If a fix changes the judged appearance, recapture and rejudge within the agreed budget or report it as unverified. Request independent diff review only when authorized and useful. Report what you exercised and any material gaps.
