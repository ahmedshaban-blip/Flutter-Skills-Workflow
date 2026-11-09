---
name: flutter-screenshot-to-code
description: Convert Flutter UI screenshots, mockups, or wireframes into responsive, high-fidelity Flutter code with mandatory per-screen widget-folder separation. Use when a user provides a mobile UI image and wants a new Flutter screen, dialog, bottom sheet, complex widget, or a refactor of existing Flutter UI to match the design. For every generated screen, keep the main screen file as composition only and place each extracted widget in its own Dart file inside that screen's dedicated `widgets/` folder.
---

# Flutter Screenshot to Code

Convert visual UI input into production-ready Flutter code that is clean, responsive, and split into focused widgets.

Treat screen generation as presentation-layer composition. Keep the screen file thin and move every meaningful UI piece into a separate widget file inside that screen's own widget folder.

## Core Workflow

Follow this sequence every time:

1. Analyze the screenshot.
2. Break the UI into sections and repeated components.
3. Propose the per-screen file structure.
4. Build the main screen file as composition only.
5. Build each major section, item widget, and state widget inside that screen's dedicated `widgets/` folder.
6. Return complete, copy-ready Dart files.

## Analyze the Screenshot

Identify the layout before writing code:

- Screen scaffold, header/app bar, body, bottom area.
- Scroll behavior: `ListView`, `SingleChildScrollView`, `CustomScrollView`, `GridView`, horizontal lists.
- Repeated UI elements such as cards, tiles, chips, menu rows, avatar items, and banners.
- Fixed elements such as FABs, sticky actions, bottom bars, or persistent tabs.
- Visible or implied states such as loading, empty, selected, disabled, or active tabs.

Also extract the visual tokens:

- Background, surface, border, and text colors.
- Radius, shadows, gradients, spacing, and icon style.
- Typography hierarchy and image/avatar treatment.

Prefer existing project theme values when available. If the project has no theme abstraction, define styles locally and clearly.

## Make the Layout Responsive

Avoid fragile hardcoded layouts.

Prefer:

- `flutter_screenutil` when the project already uses it.
- `MediaQuery` or `LayoutBuilder` for size-aware behavior.
- `Expanded`, `Flexible`, `Wrap`, and `AspectRatio` where they improve resilience.

Use `StatelessWidget` by default. Use `StatefulWidget` only for UI-local interaction such as tab selection, checkbox toggles, page control, text controllers, or animation controllers.

## Structure the Files

Use the project's existing structure when it is clear. Otherwise default to a per-screen folder like:

```text
lib/
  features/
    feature_name/
      views/
        feature_screen/
          feature_screen.dart
          widgets/
            feature_header.dart
            feature_card.dart
            feature_button.dart
```

Adapt cleanly when the project uses alternatives such as:

```text
lib/screens/home/home_screen.dart
lib/screens/home/widgets/home_header.dart
```

or:

```text
lib/modules/profile/views/profile_view/
  profile_view.dart
  widgets/profile_avatar_section.dart
```

For any generated screen:

- Give that screen its own folder whenever the project structure allows it.
- Keep the screen file inside that folder.
- Keep a dedicated `widgets/` folder inside that same screen folder.
- Create one Dart file per extracted widget.
- Do not reuse a feature-level shared `widgets/` folder for multiple screens unless the project already forces that pattern.
- Do not leave large private widget classes inside the screen file.

## Separate Widgets Properly

Do not place the entire UI in one `build` method.

The main screen file must:

- Create the `Scaffold`.
- Compose the high-level layout.
- Import widgets only from that screen's dedicated `widgets/` folder.
- Pass only required data and callbacks.

Extract each meaningful section into its own widget file when appropriate:

- Header
- Search bar
- Section block
- Card/list item
- Bottom action area
- Empty state
- Loading state
- Error state

For repeated elements, create reusable item widgets.

Rules for extraction:

- Give every extracted widget its own `.dart` file inside that screen's `widgets/` folder.
- Keep each screen's widgets isolated from other screens by folder.
- Extract loading, empty, error, header, content block, list item, and bottom action widgets when they are visually distinct.
- Keep helper methods in the screen file only when they are trivial and purely compositional.
- Do not hide major UI sections as private classes in the same file.

## Follow Flutter Code Rules

- Use `const` wherever possible.
- Keep build methods small and focused.
- Prefer `Theme.of(context).textTheme` and `Theme.of(context).colorScheme` when suitable.
- Keep business logic out of the widget tree.
- Do not add Cubit, Bloc, Provider, Riverpod, or other state management unless the user explicitly asks.
- Do not add localization keys or translation files unless the user explicitly asks.
- Use plain text from the design by default.

## Organize Imports

Use this order:

1. Flutter imports.
2. Third-party package imports.
3. Project/local imports.

Example:

```dart
import 'package:flutter/material.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import 'widgets/home_header.dart';
import 'widgets/home_items_list.dart';
import 'widgets/home_search_bar.dart';
```

## Build the Output

Use this response shape:

### 1. Screenshot Analysis

Briefly describe:

- Main layout
- Major sections
- Repeated components
- Scrollable and fixed regions
- Suggested widget breakdown

### 2. Suggested File Structure

List the files to create.

The file structure must show one dedicated folder for the screen, with the screen file plus its own `widgets/` folder.

Example:

```text
lib/features/home/views/home_screen/
  home_screen.dart
  widgets/home_header.dart
  widgets/home_search_bar.dart
  widgets/home_category_list.dart
  widgets/home_product_card.dart
  widgets/home_products_grid.dart
```

### 3. Code Files

For each file, provide:

- File path
- Complete Dart code
- Correct imports
- Class definition
- Constructor
- Required parameters

Keep every file ready to paste as-is.

### 4. Notes

State assumptions when needed, for example:

- Images are placeholders.
- Icons are approximated from the screenshot.
- Data is static unless integration is requested.
- State management is intentionally omitted.
- Localization is intentionally omitted.

## Composition Example

Keep the screen file focused on layout composition:

```dart
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            HomeHeader(),
            HomeSearchBar(),
            Expanded(
              child: HomeProductsGrid(),
            ),
          ],
        ),
      ),
    );
  }
}
```

## File Naming

- Use `snake_case.dart` for files.
- Use `PascalCase` for widget classes.
- Keep each screen file inside its own screen folder when structure allows it.
- Place extracted UI parts in that screen's `widgets/` folder.
- Keep one primary widget class per file.

## Non-Negotiable Rules

- Do not tie the output to a specific project name unless the user's project requires it.
- Do not collapse the whole design into a single file.
- Do not leave major UI sections inside the screen file.
- Do not place multiple extracted screen widgets in one Dart file.
- Do not mix widgets from different screens in one shared folder unless the project already enforces that structure.
- Do not invent architecture beyond the request.
- Do not add hidden dependencies.
- Prefer clarity, responsiveness, and reusable widget boundaries over cleverness.
