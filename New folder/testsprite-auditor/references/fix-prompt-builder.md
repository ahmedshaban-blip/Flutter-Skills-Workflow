# Agent Fix Prompt Builder Guidelines (TestSprite Style)

This document governs how the `testsprite-auditor` skill generates ready-to-use, copy-paste **Agent-Executable Fix Prompts** for each identified issue.

---

## Prompt Design Principles
1. **Self-Contained**: The prompt MUST contain all necessary technical context, exact file paths, line ranges, problem explanations, and steps so an AI agent can execute the fix in a single turn.
2. **Zero-Side-Effect Constraints**: Explicitly state what NOT to break (e.g. "Do not alter export signatures", "Preserve existing styling tokens", "Do not modify unrelated tests").
3. **Actionable Verification**: State the exact verification command or visual check the agent must execute after making edits.
4. **Clickable File Links**: Always use standard markdown links with exact line numbers: `[basename](file:///absolute/path/to/file#L15-L30)`.

---

## Standard Fix Prompt Template

When outputting each issue in the TestSprite report, format the fix prompt as follows:

````markdown
### 🐛 [ISSUE-00X] [Issue Title Summary]

- **Severity**: `Critical` | `Major` | `Minor`
- **Category**: `Logic & State` | `UI & Accessibility` | `Performance` | `Security` | `Test Failure`
- **File Location**: [filename.ext](file:///absolute/path/to/file#L12-L34)

#### Root Cause Analysis
[1-2 sentences explaining why the bug occurs, citing log traces or code analysis.]

#### 🤖 Ready-to-Use Agent Fix Prompt
Copy and paste the code block below directly to your AI Coding Agent:

```prompt
You are an expert developer fixing a verified issue in this project.

### Issue Details
- Issue ID: ISSUE-00X
- Category: [Category]
- File: [filename.ext](file:///absolute/path/to/file#L12-L34)

### Problem Description
[Detailed description of what is broken and why it fails.]

### Step-by-Step Fix Instructions
1. Open and inspect [filename.ext](file:///absolute/path/to/file#L12-L34).
2. [Exact code modification instruction step 1].
3. [Exact code modification instruction step 2].

### Constraints & Rules
- Do not introduce breaking changes to existing public function signatures.
- Follow existing codebase architectural patterns and clean code conventions.
- Maintain test coverage and avoid removing assertions.

### Verification Plan
- Run command: `[e.g., npm run test / flutter test / npm run lint]`
- Confirm that [expected output / no errors occur].
```
````
