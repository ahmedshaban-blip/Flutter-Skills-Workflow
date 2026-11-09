---
name: testsprite-auditor
description: Autonomous TestSprite-style quality, performance, and bug auditor for Flutter mobile apps and React/Next.js web applications. Executes automated test suites, performs static code, per-page/component performance, and architectural analysis, and generates a structured audit report with ready-to-run fix prompts for AI agents. Use when user mentions "testsprite", "اختبر التطبيق", "افحص الكود", "test app", "audit project", "generate fix prompts", "performance audit", "فحص الأداء", "أداء الصفحات والمكونات", or requests automated testing and performance report for Flutter or React/Next.js.
---

# TestSprite Auditor Skill

An autonomous testing and performance engine that audits Flutter mobile applications and React/Next.js web applications like **TestSprite**. It runs existing test suites, performs multi-layered static code & per-page/component performance analysis, isolates root causes, and generates an actionable report containing copy-paste **Agent-Executable Fix Prompts** for every issue.

---

## Workflow Steps

### Step 1: Stack Detection & Context Discovery
Determine the project technology stack, test setup, and performance configuration before running audits.
- **Inspect project markers**:
  - Flutter: presence of `pubspec.yaml`, `lib/`, `test/`.
  - React / Next.js: presence of `package.json`, `src/`, `next.config.js` / `vite.config.js`, `vitest.config.js` or `playwright.config.js`.
- **Identify active test runners, linters, and performance analyzers**:
  - Flutter: `flutter test`, `flutter analyze`, `dart format`.
  - React/Next.js: `npm run test`, `npm run lint`, `npx playwright test`, `npm run build`, bundle analyzers, Lighthouse configs.

**Completion Criterion**: Target stack (Flutter or React/Next.js) is positively identified, and available CLI tools, key directories, and performance configurations are mapped.

---

### Step 2: Hybrid Test Execution & Output Capture
Execute available test, lint, and build verification suites non-destructively to gather empirical error logs.
- Run linters and type checkers first (`flutter analyze` or `npm run lint`).
- Run unit/integration tests (`flutter test` or `npm run test`).
- Run build verification (`flutter build bundle` or `npm run build`).
- **Log Collection**: Do not halt on the first test failure; capture all failing assertions, unhandled exceptions, performance warnings, and stack trace lines.

**Completion Criterion**: All available automated check outputs and build artifacts are logged and cataloged.

---

### Step 3: Domain, Architecture & Per-Page/Component Performance Audit
Perform targeted static code inspection and granular per-page and per-component performance analysis using the relevant domain reference checklist.

- If **Flutter**, load and apply `references/flutter-checks.md`.
- If **React / Next.js**, load and apply `references/react-checks.md`.

Examine systematically across all pages, screens, and reusable components:
1. **Core Logic & State Mutations** (Memory leaks, invalid async context usage, state race conditions).
2. **UI, Accessibility & Localization** (Overflows, missing RTL handling, missing `aria-*` attributes, semantic HTML, responsive viewports).
3. **Per-Page & Component Performance**:
   - **Flutter**: Rebuild hotspots (`setState` / provider scope), heavy work inside `build()`, missing `const` constructors, scroll jank (`ListView.builder`, `RepaintBoundary`), image cache memory pressure, main-thread CPU bottlenecks (`compute()` / isolates).
   - **React / Next.js**: Component re-render cascades, unmemoized hooks/callbacks, Context provider whole-tree re-renders, route code-splitting, bundle size, Core Web Vitals (LCP, CLS, INP), DOM node overload, unoptimized assets.
4. **Security & Data Safety** (Hardcoded credentials, unvalidated inputs, unsanitized dynamic execution).

**Completion Criterion**: Codebase and individual pages/components audited against all checklist rules; every bug and performance bottleneck mapped to exact file path and line numbers.

---

### Step 4: Issue Cataloging & Root Cause Analysis
For every issue found (from failing automated tests or deep static/performance audit), record:
- **ID**: Sequential identifier (e.g. `ISSUE-001`, `ISSUE-002`).
- **Severity**: `Critical` (crash/security), `Major` (broken feature/severe perf lag), `Minor` (UI flaw/perf tweak).
- **Category**: `Logic & State`, `UI & Accessibility`, `Page & Component Performance`, `Memory & Leaks`, `Security`, `Test Failure`.
- **Location**: Exact file path and line numbers (e.g., `[src/components/Header.jsx](file:///d:/Project/src/components/Header.jsx#L45-L52)`).
- **Root Cause**: Concise technical explanation of why the failure or performance bottleneck occurs.

**Completion Criterion**: Every issue cataloged with severity, category, clickable location link, and root cause summary.

---

### Step 5: Report & Fix Prompt Generation
Generate the final TestSprite Audit Report. Load `references/fix-prompt-builder.md` to format each issue's **Agent-Executable Fix Prompt**.

The report MUST include:
1. **Executive Summary**: Total issues found breakdown by severity and performance impact.
2. **Automated Test & Build Results**: Status of linting, unit tests, performance checks, and build status.
3. **Detailed Issue & Performance Breakdown with Fix Prompts**: For each bug or performance bottleneck, provide full details and a self-contained markdown code block containing a prompt ready for immediate agent execution.

**Completion Criterion**: A complete, structured markdown report generated and presented to the user with actionable copy-paste prompts for every bug and performance bottleneck.

---

## Quality Rules & Defensive Gates
- **Zero Hallucination Gate**: Every reported issue MUST be backed by either empirical log evidence or code inspection findings with exact file line pointers.
- **Clickable Links**: All file locations MUST use standard markdown file links: `[filename](file:///absolute/path/to/file#L10-L25)` without backticks inside the brackets.
- **Independent Fix Prompts**: Each prompt MUST be fully self-contained so an AI agent can execute it in isolation without needing external context.
