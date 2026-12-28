# States, scroll, and Arabic/RTL as measurement

One frame is not a screen. A screen is the set of states it can be in, and
each one is measured the same way.

## The matrix

Capture one spec per row that the screen can actually reach. Skip the rows it
cannot; do not invent them.

| Dimension | What to cover | How |
| --- | --- | --- |
| Default | the state the reference shows | `state: 'default'` |
| Scroll | top, middle, bottom; and a long list | pump, then `drag` and re-capture |
| Empty | no data | point the screen at an empty repository |
| Loading | before data arrives | hold the future, pump one frame |
| Error | a failure | a repository that throws |
| Dense | the longest real content | 3x the longest label |
| Long text | a translated string 1.5x longer | a fake locale, or the longest real one |
| Text scale | 1.0 and 2.0 | `textScale` in the harness |
| Width | narrowest supported, reference, wider | `size` per capture |
| Theme | reference brightness, plus the other | `brightness` |
| Direction | LTR and RTL | `direction: TextDirection.rtl` |
| Keyboard | open, when the screen has inputs | `tester.showKeyboard` |

```dart
testWidgets('checkout, scrolled', (tester) async {
  await captureSpec(tester, app: const MyApp(), screen: 'checkout',
      state: 'scrolled', size: const Size(390, 844), dpr: 3);
  await tester.drag(find.byType(ListView), const Offset(0, -600));
  await tester.pumpAndSettle();
  await captureSpec(tester, app: const MyApp(), screen: 'checkout',
      state: 'scrolled-bottom', size: const Size(390, 844), dpr: 3);
});
```

Name files `<screen>.<state>.json`. `fspec cache list` shows which rows exist,
so a missing state is visible rather than forgotten.

## Arabic and RTL

RTL is not a checklist, it is the same measurement with the origin flipped.
Measure it, do not eyeball it.

- **Force the direction and the locale together.** `direction:
  TextDirection.rtl` alone leaves the strings in English and hides the real
  bug: the one where Arabic text in a left-to-right row overflows or clips.
  Pump the app with `locale: const Locale('ar')` and `supportedLocales`
  including it.
- **Geometry mirrors, numbers do not.** In RTL, a node's `x` is the distance
  from the right edge, so a start-padded row reports its padding on the right.
  Compare the RTL spec against the RTL reference, never against the LTR one;
  a mirrored rect is a correct difference, not a finding.
- **Use `start`/`end`, not `left`/`right`.** If the RTL spec shows a row whose
  first child sits at the right edge while its `pad` is on the left, the code
  is using `left`/`right` somewhere. That is a real finding.
- **Line height is not the Latin line height.** Arabic glyphs sit lower and
  need more leading. A reference at `lh 24` for Latin is often `lh 26-28` for
  Arabic at the same size. Measure the Arabic line, do not reuse the number.
- **Numbers and Latin inside Arabic** stay left-to-right inside a right-to-left
  line. Check the measured `x` of a price: it should sit at the reading-order
  end of its line, not at the geometric left.
- **Icons mirror only when the meaning is directional.** A back arrow mirrors;
  a clock, a logo and a play button do not. If the reference shows an
  unmirrored icon in RTL, that is the truth; do not "fix" it.
- **Truncation is measured.** In RTL, overflow usually clips at the left. If
  the reference shows the full string and the build clips, the finding is on
  `w` or on the text, and it is real.

## What a state matrix costs

Each state is one table, so the budget multiplies by the number of states you
capture. Measure the states the user cares about, and re-read only the states
that changed since the last check: `fspec diff` against the previous spec of
the same state tells you whether it moved at all.
