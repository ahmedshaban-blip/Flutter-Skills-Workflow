# Design system discovery

Do this before drawing anything. The goal is a token sheet that says, for this project: which colours, which type, which spacing steps, which radii, which elevation language, which motion already exists.

## 1. Find the theme

Read in this order and stop as soon as you have the answer:

1. `lib/main.dart` (or `lib/app.dart`) for `MaterialApp`, `ThemeData`, `ColorScheme`, `textTheme`, `pageTransitionsTheme`.
2. Theme files: `lib/core/theme/`, `lib/theme/`, `lib/src/theme/`, `app_theme.dart`, `app_colors.dart`, `app_text_styles.dart`, `dimens.dart`, `spacing.dart`, `app_sizes.dart`.
3. `ThemeExtension` subclasses: these are the project's real token objects; use them and extend them rather than adding parallel constants.
4. `pubspec.yaml` for `fonts:`, `google_fonts`, `flutter_screenutil`, `animations`, `flutter_animate`, `lottie`, `rive`.
5. Shared widgets that already encode the design (`lib/core/widgets/`, `lib/shared/`, `lib/features/*/presentation/widgets/`).

Useful searches:

```bash
rg -n "ThemeData|ColorScheme|TextTheme|ThemeExtension|pageTransitionsTheme" lib
rg -n "Color\(0x|Colors\.|ColorScheme\." lib | head -60
rg -n "EdgeInsets|SizedBox\(height|SizedBox\(width|BorderRadius|elevation:|BoxShadow" lib | head -100
rg -n "fontFamily|fontSize|letterSpacing|height:" lib | head -60
rg -n "Duration\(milliseconds" lib | head -40
rg -n "fontFamily|google_fonts|screenutil|animations:|lottie|rive" pubspec.yaml
ls lib/core/theme lib/theme lib/src/theme 2>/dev/null
```

## 2. What counts as "found"

A token is found only when the app already uses it as a system:

- the colour is in the `ColorScheme` or a shared colours file, or
- the size comes from the project's spacing/dimension constants or a shared widget, or
- the type style comes from `textTheme` or a shared text-style file.

A `Color(0xFF1F2A44)` written inside one widget is **not** a token. Treat it as a hint, not a source of truth: note it, then confirm with the project's real palette, or ask.

## 3. The token sheet

Write this out (in your working notes or the report) before designing:

| Slot | Found? | Source | Value |
|---|---|---|---|
| background / surface / surfaceContainer | | | |
| primary text / secondary text / disabled | | | |
| accent (one only) | | | |
| border / hairline | | | |
| error / success / warning | | | |
| display, title, body, label, caption sizes + weights | | | |
| Arabic font family, Latin font family | | | |
| spacing scale (4 or 8 base) | | | |
| card radius, control radius, pill radius | | | |
| elevation language (shadow vs hairline vs tint) | | | |
| existing motion durations / curves | | | |

Any empty row is a question, unless the answer is genuinely irrelevant to this screen (a settings list does not need a success colour).

## 4. The five questions, asked once

Rules:

- Maximum five. One message. Never a second round for the same screen.
- Attach your best guess to each question so a one-word answer closes it.
- Do not ask what you can read. Do not ask about anything that will not change the screen.
- If the answer is "whatever the project does", use the project.

**Arabic template, ready to send:**

```
عايز أبني شاشة [اسم الشاشة] ومحتاج منك 5 حاجات مرة واحدة:
1. الألوان: لون الأكسنت + الخلفية والأسطح + النص الأساسي والثانوي (هيكس لو موجودين).
2. الخطوط: خط عربي + خط إنجليزي، ومقاسات (عنوان / عنوان فرعي / نص / كابشن).
3. المسافات والزوايا: الوحدة الأساسية (4 ولا 8) + نصف قطر الكروت + ظل ولا خط رفيع.
4. الحركة: كالم / متوسط / جرئ كوضع افتراضي للشاشة دي.
5. الهوية: فيه براند أو بالِت رسمي للمشروع (ملف توكنز أو هيكس) ولا نبدأ من الصفر؟

لو حاجة مش مهمة قولي "سيبها زي المشروع".
```

**English equivalents (same five):**

1. Colours: accent, background/surface, primary and secondary text, hex if you have them.
2. Type: Arabic family, Latin family, and the sizes for title / subtitle / body / caption.
3. Space and shape: base unit (4 or 8), card radius, and whether cards use a shadow or a hairline.
4. Motion: default mode for this screen, calm, medium or bold.
5. Brand: does the project have official brand tokens (a tokens file or hexes), or are we starting from nothing?

Skip any question the project already answers.

## 5. Directions you may offer (never apply silently)

When the project has no palette at all, offer two or three directions as options. Do not drop one in unasked, and never invent hex values for a brand you were not given.

- **Brand tokens exist.** If the project ships a tokens file or a documented palette, that is the only source. Ask for the file if it is not in the repo; never approximate it.
- **Neutral and instrument-like.** Warm or cool greys, one accent used only for "happening now", mono numerals for values, hairlines instead of cards and shadows. Suits dense, data-heavy tools.
- **Deep and quiet.** Dark slate surfaces, low saturation, muted accents, no bright primaries. Suits always-on desktop utilities.
- **Warm and editorial.** Off-white paper surfaces, generous type, one saturated accent, restrained imagery. Suits content and reading apps.

## 6. Design quality rules

Treat these as requirements, not preferences to weigh.

- **Anti-AI-slop.** The screen must look like a professional UI/UX designer made it, or like company work. If it looks like a default template with a gradient, it is wrong.
- **Restrained palette, one accent.** The accent appears only on the active / current / mine state. Everything else is neutral.
- **Inner padding.** Text and icons sit inset from card and container edges. A card with edge-to-edge content reads as unfinished.
- **Labelled fields and values.** Every input and summary value says what it is; the user must never guess which value belongs to which platform or which field is which.
- **Hairlines over shadows** where the project's language allows it. Shadows are for real elevation (sheets, dialogs), not for making cards look important.
- **Arabic and English with proper RTL.** Not translated strings on a left-to-right layout.
- **Professional splash and empty states.** Both are part of the design, not leftovers.
- **Show a preview before coding a redesign.** For an existing screen, show a mockup or a scratch-route build before rewriting the real one.

## 7. RTL and bilingual, concretely

- Use `EdgeInsetsDirectional`, `AlignmentDirectional`, `BorderRadiusDirectional`, `PositionedDirectional`, never `EdgeInsets.only(left:)` for directional spacing.
- Mirror directional icons (back arrow, chevron, send) with `Transform.flip(flipX: true)` or a directional icon; do not mirror logos, media controls, or clocks.
- Numbers, code and file paths stay LTR inside RTL text: wrap them in `Directionality(textDirection: TextDirection.ltr, child: ...)`.
- Localise through `flutter_localizations` + ARB files (`l10n.yaml`, `app_en.arb`, `app_ar.arb`). No hardcoded user-visible strings.
- Check the layout with `Directionality(textDirection: TextDirection.rtl, ...)` at design time, not after shipping.
- Arabic text needs slightly more line height than Latin: prefer the project's Arabic style; if none exists, `height: 1.6` on body text is a safe start.
- Test with `MediaQuery(textScaler: TextScaler.linear(1.3))` to catch clipped labels in both directions.

## 8. Handing the sheet to the design step

Once the sheet is filled, the design step consumes it and nothing else: every colour, size, radius and font in the new screen traces back to a row. If a value cannot be traced, it is either a question already asked or a bug.

## 9. Motion tokens and light/dark token pairs

- Check for `MotionSpec` or any `ThemeExtension` carrying `Duration` or `Curve` fields during step 1.
- Record light and dark colour pairs side by side when the app supports both themes: `surface`, `onSurface`, `outlineVariant`, `primary`, and scrim alpha.
- Keep contrast at 4.5:1 for body text and 3:1 for large text in both themes before adding any theme transition.
- Do not add a second token file for dark mode; pair every surface and hairline token in the existing `ThemeData` or `ThemeExtension`.
