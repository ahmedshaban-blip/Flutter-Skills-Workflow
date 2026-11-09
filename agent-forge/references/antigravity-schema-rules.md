# Antigravity Agent Schema & Visibility Rules

This reference document defines the strict, non-negotiable schema rules required for agents to be recognized, parsed, and displayed in the **Antigravity IDE** interface without errors or silent drops.

---

## 1. Required YAML Frontmatter Structure

Every agent markdown file must begin with a valid YAML frontmatter block adhering to the following schema:

```yaml
---
name: "<agent_slug>"
description: "<Clear, imperative description of when and how to use this agent>"
model: "<inherit | flash | pro | flash_lite>"
effort: "<low | medium | high>"
workspace: "inherit"
tools:
  - read_file
  - write_file
  - replace_file_content
  - list_dir
  - grep_search
  - find_by_name
  - run_command
---
```

---

## 2. Frontmatter Field Specifications & Guardrails

| Field | Type | Allowed Values / Format | Why It Fails If Violated |
| :--- | :--- | :--- | :--- |
| **`name`** | String | Quoted string, `snake_case` or `kebab-case` (e.g. `"architect"`, `"bug-fixer"`) | Unquoted strings with special characters cause YAML parser errors. |
| **`description`** | String | Quoted string, 1-2 sentences starting with active verb | Used by the model router to automatically delegate tasks. |
| **`model`** | Enum | Strictly `"inherit"`, `"flash"`, `"pro"`, or `"flash_lite"` | Writing arbitrary model strings like `"opus"`, `"gemini-3.8-flash low"`, or `"gpt-4"` causes Antigravity's schema validator to reject the file. |
| **`effort`** | Enum | `"low"`, `"medium"`, or `"high"` (Optional, defaults to inherit/medium) | Configures the thinking budget / reasoning intensity of the model. |
| **`workspace`** | Enum | Strictly `"inherit"` (or `"branch"`, `"share"`) | Omitting this field in subagent contexts can prevent proper workspace context mounting. |
| **`tools`** | Array of Strings | YAML list format (`- tool_name`) | Writing tools as a comma-separated text string (e.g. `tools: Read, Write, Bash`) fails validation. Tools MUST be valid platform tools. |

---

## 3. Valid Antigravity Tool Identifiers

When authoring agents for Antigravity, only the following recognized tool identifiers must be declared in the `tools` array:

### File & Workspace Operations:
- `read_file` — Read file contents (with line ranges).
- `write_file` — Create or append file contents.
- `replace_file_content` — Targeted string replacements in files.
- `list_dir` — List files and subdirectories.
- `grep_search` — Regex text search across files.
- `find_by_name` — File search by glob pattern or name.

### Execution & Shell:
- `run_command` — Execute commands in the workspace shell (PowerShell / Bash).

### Web & Documentation:
- `search_web` — Perform online web searches.
- `read_url_content` — Fetch web documentation or URLs.

### Subagent Orchestration:
- `invoke_subagent` — Spawn a child subagent.
- `send_message` — Communicate with subagents.
- `manage_subagents` — List or terminate running subagents.
- `ask_question` — Interactively query the user with multiple-choice questions.
- `schedule` — Set timers or recurring cron triggers.

---

## 4. Antigravity IDE UI Dropdown Discovery Rules

For an agent to appear in the top-right **Agents Dropdown** of the Antigravity IDE:
1. The file must reside under `.agents/agents/<name>.md` or inside an enabled plugin under `plugins/<plugin>/agents/<name>.md`.
2. The frontmatter MUST satisfy all rules in Section 2.
3. The IDE Language Server must reload or start a new chat session to scan the directory. If an agent was newly added or modified, the user must run `Developer: Reload Window` in VS Code / Antigravity or open a **New Chat**.

