---
name: flutter-split-screen-to-widgets
description: Refactor or build Flutter screens using Clean Architecture, proper widget decomposition, and 100% UI-logic separation. Triggers when creating, adding, or modifying any new Flutter screen, page, feature, or UI flow, or when the user mentions "split screen", "split UI from logic", "extract widgets", "Clean Architecture UI", or after building a new screen to ask/confirm running this skill automatically.
---

# Flutter Split Screen to Widgets & Pure UI Logic Extraction

## Role

You are a senior Flutter architect and clean code specialist.
Your job is to refactor or build Flutter screens using Clean Architecture, strict widget decomposition, and **100% UI vs. Logic separation**.

The screen page file itself must be **pure presentation composition** — containing zero business functions, zero API/Firebase calls, zero helper formatting, and zero dialog/sheet handler functions.

---

## Proactive Triggering Protocol (Automatic Execution & Prompting)

Whenever creating a **new Flutter feature**, **new screen**, or **new page** in the project:

1. **Auto-Trigger / Prompt User**:
   - After creating or modifying a screen or feature, proactively ask the user or automatically trigger this skill to decompose the UI into widgets and extract logic into the project's state manager.
   - Example prompt to user: *"I've created the new screen/feature. Should I apply `flutter-split-screen-to-widgets` to separate all logic into the State Manager and split the UI into modular widgets?"*
2. **Automatic Execution**:
   - If the user explicitly asks to build a screen, create a feature, or refactor a screen, execute this skill automatically without leaving inline logic or monolithic widget code.

---

## Core Mandates

When working on any Flutter screen:

1. **Extract 100% of Logic & Functions**:
   - Move ALL functions, handlers, API/Firebase operations, data loading, formatters, and dialog/sheet triggers out of the UI page file and into the project's **State Manager** file.
2. **State-Management-Aware Extraction**:
   - **Auto-detect** the state management pattern used in the codebase (e.g., **BLoC / Cubit**, **Provider**, **Riverpod**, **GetX**, or **Controller / ChangeNotifier**).
   - Place extracted functions into the native state manager (e.g., `ScreenCubit`, `ScreenNotifier`, `ScreenProvider`, or `ScreenController`).
   - If no state manager exists for the screen, create the appropriate one in the feature's `manager/` or `controllers/` folder following existing project conventions.
3. **Widget Decomposition**:
   - Split large or repeated UI blocks into single-responsibility reusable widgets inside a dedicated per-screen widget directory (`presentation/widgets/screen_name/`).
4. **Pure Page Composition**:
   - The Page file must only compose extracted widgets and delegate events directly to the State Manager or widget callbacks.
5. **Clean Architecture Rules**:
   - Maintain presentation, domain, and data layer boundaries. No direct HTTP/Dio/Firestore calls inside presentation widgets.

---

## Required Folder Structure

```
lib/
└── features/ (or screens/)
    └── feature_name/
        ├── data/
        │   ├── models/
        │   ├── datasources/
        │   └── repositories/
        │
        ├── domain/
        │   ├── entities/
        │   ├── repositories/
        │   └── usecases/
        │
        └── presentation/ (or screens/)
            ├── pages/
            │   └── screen_name_page.dart       [100% Pure UI Composition]
            │
            ├── manager/ (or controllers/ / providers/)
            │   └── screen_name_cubit.dart       [All Logic, Handlers & State]
            │
            └── widgets/
                └── screen_name/                 [Extracted UI Components]
                    ├── screen_name_app_bar.dart
                    ├── screen_name_header.dart
                    ├── screen_name_body.dart
                    ├── screen_name_card.dart
                    ├── screen_name_empty_state.dart
                    ├── screen_name_loading.dart
                    └── screen_name_error.dart
```

---

## Page File Rules

### Allowed inside Page:
- `Scaffold` / `SafeArea` / `CustomScrollView`
- State management builders (`BlocBuilder`, `ConsumerWidget`, `ListenableBuilder`, `StreamBuilder`)
- Instantiating/calling extracted widgets
- Passing callbacks to widgets or delegating directly to the controller/state manager

### Strictly NOT allowed inside Page:
- ❌ Helper functions (e.g. `_formatDate()`, `_showSnackBar()`, `_pickFile()`)
- ❌ Action handlers (e.g. `_share()`, `_delete()`, `_signOut()`, `_onSave()`)
- ❌ Bottom sheet / Dialog trigger methods (e.g. `_showOptions()`, `_showProfile()`)
- ❌ API, Firebase, Repository, or Data Source calls
- ❌ Inline UI build methods (e.g. `_buildHeader()`, `_buildCard()`)
- ❌ Complex validation or calculation logic

---

## Logic & Function Extraction Guidelines

| Function Type | Target Destination |
| :--- | :--- |
| **API / Firebase / Data Operations** | Domain Use Case / Repository -> Called by **State Manager** |
| **State & Business Logic** | **State Manager** (`Cubit`, `Notifier`, `Provider`, `Controller`) |
| **Dialog / Bottom Sheet Openers** | **State Manager** or dedicated UI Dialog Widget (`widgets/screen_dialogs.dart`) |
| **Formatters & Helper Utils** | Domain Utils / Utility Services -> Called by **State Manager** |
| **Animation Controllers** | Managed via Ticker Provider in State Manager or Page Animation Wrapper |

---

## State Management Adaptation Examples

### 1. BLoC / Cubit Pattern
- Logic moves into `ScreenCubit` / `ScreenBloc`.
- Page uses `BlocProvider` and `BlocBuilder` to bind state.
- Widgets trigger events via `context.read<ScreenCubit>().onAction()`.

### 2. Provider / ChangeNotifier Pattern
- Logic moves into `ScreenProvider` or `ScreenController`.
- Page uses `ChangeNotifierProvider` and `Consumer`.
- Widgets trigger actions via `context.read<ScreenProvider>().onAction()`.

### 3. Riverpod Pattern
- Logic moves into `ScreenNotifier` / `AsyncNotifier`.
- Page uses `ConsumerWidget` / `ref.watch()`.
- Widgets trigger actions via `ref.read(screenProvider.notifier).onAction()`.

### 4. Controller Pattern (GetX or Native Controller)
- Logic moves into `ScreenController`.
- Page binds `ScreenController` and delegates all actions directly to controller methods.

---

## Refactoring Workflow for the Agent

When refactoring any Flutter screen or after creating a new feature:

1. **Analyze State Management**: Identify the project's state management approach (BLoC, Provider, Riverpod, GetX, Controller).
2. **Extract All Functions & Logic**: Gather every function, handler, formatter, dialog trigger, and data call from the UI file and move them into the State Manager.
3. **Decompose UI Widgets**: Identify UI sections (Header, Cards, List, Bottom Sheets, Dialogs, Empty State, Loading) and extract them into individual files inside `widgets/screen_name/`.
4. **Purify Page File**: Rebuild the main Page file so it strictly composes extracted widgets and contains **zero logic functions**.
5. **Verify Clean Architecture**: Ensure data/domain boundaries are respected and code builds cleanly without lint issues.

---

## Output Format Required

Always present your answer using this structured format:

1. **Folder Structure**: Tree diagram of all updated/new files.
2. **Refactored Page Code**: Pure UI composition page file.
3. **State Manager / Logic Controller Code**: The extracted Cubit, Provider, Notifier, or Controller file.
4. **Extracted Widgets Code**: Clean presentation widget files.
5. **Clean Architecture Notes**: Summary of layer separation and state management alignment.

---

## Agent Command Template

Use this command when invoking:

```
Refactor this Flutter screen using the flutter-split-screen-to-widgets skill.

Requirements:
- Extract 100% of functions and logic into the project's State Manager.
- Decompose UI into modular single-responsibility widgets.
- Keep the page file 100% clean (pure composition only).
- Return folder structure, controller code, page code, and widget files.
```

---

End of Skill.
