---
name: flutter-existing-screen-redesign
description: Redesign an existing Flutter screen while preserving its current data source, state management, navigation, callbacks, API or repository integration, and business logic. Use when a user provides an existing Flutter screen and wants only the UI or layout changed, including redesigns based on screenshots, mockups, wireframes, Figma references, or text design descriptions. Keep the main screen file as composition only and move each extracted UI widget into its own Dart file inside that screen's dedicated `widgets/` folder.
---

# Flutter Existing Screen Redesign

Redesign the presentation layer of an existing Flutter screen without breaking the existing behavior, data flow, or integration points.

Treat the redesigned screen as a clean presentation composition layer. Keep business logic and bindings in the existing screen file, and keep extracted UI parts in a widget folder dedicated to that specific screen.

## Core Rule

Change the UI only unless the user explicitly approves logic changes.

Preserve:

- Existing API calls
- Existing repository or service usage
- Existing Cubit, Bloc, Provider, Riverpod, GetX, controller, or builder connection
- Existing models
- Existing state handling
- Existing navigation
- Existing callbacks
- Existing route arguments and parameters
- Existing permissions
- Existing analytics or tracking calls
- Existing side effects
- Existing loading, error, empty, and success states

Change only:

- Layout
- Visual hierarchy
- Spacing and padding
- Colors
- Typography
- Border radius
- Shadows
- Icons when visually required
- Widget composition and extraction
- Responsiveness

## Follow This Workflow

1. Inspect the existing screen before changing any UI.
2. Identify the current data source and state-management flow.
3. Identify all existing actions, callbacks, navigation paths, and side effects.
4. Analyze the new target design.
5. Ask for clarification if an unclear design decision could affect behavior or important UI structure.
6. Redesign the screen while preserving existing bindings and states.
7. Split the UI into focused widgets without moving business logic into them.
8. Return complete updated files.

## Inspect the Existing Screen

Before editing, identify:

- Where data comes from: Cubit, Bloc, Provider, Riverpod, GetX, `FutureBuilder`, `StreamBuilder`, repository, service, API call, local database, static list, or route arguments
- How state changes are represented: loading, success, error, empty, pagination, refresh, filter, search, selection
- Which interactions already exist: taps, navigation, back actions, form submission, refresh, pagination, search, dialogs, sheets, menus
- Which imports and dependencies are required for functionality

Do not replace or remove the screen's source of truth.

Remove imports only when they are clearly unused after the redesign.

## Analyze the New Design

Extract the intended UI structure from the screenshot, mockup, wireframe, Figma description, or text description:

- Overall layout
- Header or app bar
- Scroll behavior
- Cards, lists, grids, sections, buttons, and banners
- Empty, loading, and error presentation
- Icons, images, colors, typography, spacing, radius, and shadows
- Fixed versus scrollable areas

## Ask When a Decision Is Risky

Do not guess when uncertainty could affect:

- Functionality
- Data binding
- Navigation
- State management
- User actions
- Required fields
- API behavior
- Screen structure
- Important UI decisions

When required, stop and ask one clear question using this format:

```text
I need one clarification before changing this part:

[Question]

Choose one:
1. [Option A]
2. [Option B]
3. [Option C]
4. Keep the current behavior/design
```

## Keep the Existing Structure Alive

The main screen or view should:

- Keep the current state-management wrapper
- Keep the current listeners, builders, and bindings
- Keep the current route arguments
- Compose the redesigned UI using extracted widgets where appropriate
- Stay as the orchestration file, not the place for large UI section classes

Child widgets should:

- Receive data through constructor parameters
- Receive callbacks through constructor parameters
- Stay presentation-focused
- Avoid fetching data again
- Avoid introducing new state-management instances unless the original screen already depended on that pattern locally
- Live in separate Dart files inside that screen's dedicated `widgets/` folder

Pass existing dynamic values downward. Do not replace them with hardcoded placeholder content.

Good:

```dart
ProductCard(
  product: product,
  onTap: () => openProductDetails(product),
)
```

Bad:

```dart
const Text('Product Name')
const Text('120 EGP')
```

## Preserve Screen States

If the old screen supports loading, error, empty, success, refresh, or pagination states, keep them all.

You may redesign their appearance. Do not remove them just because the new screenshot does not show them.

## Organize Files

Follow the project's existing structure first.

When redesigning an existing screen, prefer keeping the current screen file path to avoid ripple effects.

If the project structure is unclear, default to a per-screen folder like:

```text
lib/
  features/
    feature_name/
      views/
        existing_screen/
          existing_screen.dart
          widgets/
            screen_header.dart
            screen_content.dart
            screen_item_card.dart
            screen_empty_state.dart
            screen_loading_view.dart
            screen_error_view.dart
```

If the screen file must remain in place, create a dedicated widget folder for that screen near it, for example:

```text
lib/features/home/views/home_screen.dart
lib/features/home/views/widgets/home_screen/home_header.dart
lib/features/home/views/widgets/home_screen/home_content.dart
```

If the project uses `screens/`, `modules/`, `features/`, `presentation/`, `ui/`, or `pages/`, adapt to that instead of forcing a new convention.

For every redesigned screen:

- Give that screen its own dedicated widget folder.
- Keep extracted widgets isolated from other screens by folder.
- Create one Dart file per extracted widget.
- Extract visually distinct sections and states instead of keeping them as private classes in the screen file.
- Do not place a redesigned screen's widgets in a broad shared folder when a dedicated screen folder is possible.

## Make the Redesign Responsive

Use the project's current responsive approach when available:

- `flutter_screenutil`
- `MediaQuery`
- `LayoutBuilder`
- `Expanded`
- `Flexible`
- `AspectRatio`
- `Wrap`

Do not introduce a new responsive package unless the project already uses it or the user explicitly asks for it.

## Reuse Existing Styling Systems

Prefer the project's current style system when available:

- Theme colors
- Text styles
- App color constants
- Shared dimensions
- Existing reusable widgets
- Existing assets

Create local styles only when necessary to match the redesign.

Do not invent unrelated design language if the app already has a clear system.

## Output Format

Structure the response like this:

### 1. Existing Screen Analysis

Summarize:

- Current data source
- Current state management
- Important callbacks and actions
- States that must be preserved

### 2. New Design Plan

Summarize:

- What changes visually
- What remains connected to the existing logic
- How the UI will be split into widgets
- Where the dedicated widget folder for this screen will live

### 3. Clarifying Questions

If needed, stop here and ask the question before writing final code.

### 4. File Structure

List changed and new files.

The file structure must show the updated screen plus its dedicated `widgets/` folder and one file per extracted widget.

### 5. Code Changes

For each changed or new file, provide:

- File path
- Correct imports
- Full class code
- Constructor parameters
- Existing data passed correctly
- Existing callbacks preserved

### 6. Notes

State any safe assumptions. If something could not be verified from the provided code, say so clearly.

## Non-Negotiable Rules

- Redesign only the UI unless the user explicitly asks for logic changes.
- Preserve the existing data source and source of truth.
- Preserve state management.
- Preserve API, repository, and service calls.
- Preserve navigation and callbacks.
- Preserve loading, error, empty, and success behavior.
- Do not hardcode dynamic data.
- Do not replace real data with mock data.
- Do not remove existing functionality.
- Do not change models unless explicitly approved.
- Do not change route names or route arguments unless explicitly approved.
- Split the UI into widgets when it improves clarity.
- Keep the main screen file focused on composition and existing bindings.
- Place each extracted widget in its own Dart file inside that screen's dedicated `widgets/` folder.
- Do not keep major section widgets as private classes in the screen file.
- Do not mix widgets from multiple screens in one shared folder unless the project already forces that structure.
- Keep the main screen in the project's compatible screen or view location.
