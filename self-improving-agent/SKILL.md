---
name: self-improving-agent
description: Universal cross-agent self-improvement and memory curation skill for Antigravity and any coding agent. Discovers and reads all memory backends (local MEMORY.md/memory.md, project memory/ folder, agentmemory MCP) plus Antigravity/other-agent temp, brain, and conversation history logs to extract mistakes, failed commands, root causes, and fixes. Consolidates learnings into a shared cross-agent reference (memory/, AGENTS.md, .agents/rules/, agentmemory) and extracts recurring solutions into reusable skills. Use when reviewing past mistakes or session history, curating or cleaning memory, promoting recurring patterns to permanent rules, checking memory health, or extracting a fix into a skill.
---

# Self-Improving Agent (Antigravity & Cross-Agent Edition)

> Any memory backend. Any agent's history. One shared source of truth.

This skill adapts `alirezarezvani/claude-skills/self-improving-agent` for **Antigravity** and **multi-agent workflows**. It bridges local markdown memory, structured `memory/` folders, `agentmemory` MCP, and agent temp/conversation logs into a shared, durable reference that every agent in the workspace can read.

---

## 1. Supported Sources (Auto-Discovery Order)

When invoked, scan and use **whichever sources exist** in the current environment (never assume only one exists):

### A. Memory Backends
1. **Project structured memory (`memory/`)**:
   - `memory/project_context.md`, `memory/current_state.md`, `memory/decisions.md`, `memory/work_log.md`, `memory/lessons.md`
2. **Local flat memory files**:
   - `./MEMORY.md`, `./memory.md`, `./.agents/memory.md`
   - Claude Code auto-memory (if present): `~/.claude/projects/*/memory/MEMORY.md` and `*.md`
3. **Persistent MCP memory (`agentmemory`)**:
   - Use `memory_recall`, `memory_smart_search`, `memory_sessions`, and `memory_save` when the `agentmemory` MCP server is available.

### B. Temp, Brain & Conversation History (Error & Fix Mining)
Scan these locations (read-only) to discover mistakes the agent made, why they happened, and how they were resolved:
1. **Antigravity App Data** (`%USERPROFILE%\.gemini\antigravity\` on Windows, `~/.gemini/antigravity/` on macOS/Linux):
   - `brain/<conversation-id>/` — artifacts, `scratch/`, and `.system_generated/steps/*/output.txt` (command failures, stack traces, tool outputs)
   - `conversations/` — past conversation logs
   - `knowledge/` & `implicit/` — implicit/extracted knowledge
   - `scratch/` — temporary scratch scripts/files
2. **Workspace agent artifacts**:
   - `.agents/workspace/**` (e.g. `handoffs/*.json`, `qa-report.md`, `final-qa-report.md`, `refactor-log.md`)
   - `.scratch/**` (local issue tracker / debug notes)
3. **Other agents' history (if present)**:
   - `~/.claude/projects/**`, `~/.codex/**`, `.cursor/**`

---

## 2. Shared Cross-Agent Reference Targets

Write curated knowledge where **every agent** (Antigravity, Claude Code, Codex, Cursor, sub-agents) automatically reads it:

| Knowledge Type | Primary Target (Cross-Agent) | Secondary Sync (if present) |
|---|---|---|
| **Hard rules & standards** | `AGENTS.md` (project root) | `CLAUDE.md` |
| **Scoped/path-specific rules** | `.agents/rules/<topic>.md` | `.claude/rules/<topic>.md` |
| **Mistakes, root causes & fixes** | `memory/lessons.md` + `memory/work_log.md` | `agentmemory` (`memory_save`) + `MEMORY.md` |
| **Architectural decisions** | `memory/decisions.md` | `agentmemory` (`memory_save`) |
| **Reusable workflows** | `.agents/skills/<name>/SKILL.md` (project) or `~/.gemini/config/skills/<name>/SKILL.md` (global) | — |

---

## 3. Core Workflows

Detailed checklists for each operation live in `workflows/` and `reference/`:

1. **Error & History Mining (Scan Temp / Conversations)**
   - Inspect recent Antigravity `brain/` step outputs, `conversations/`, `.agents/workspace/**/handoffs/`, and `memory/work_log.md`.
   - Extract each non-trivial failure using the **Error-Fix Record** format:
     - **Symptom / Error**: Exact error message or failed command.
     - **Root Cause**: Why it actually failed.
     - **Fix**: What resolved it and verified it.
     - **Prevention Rule**: Short rule so future agents avoid repeating it.
   - Deduplicate against existing `memory/lessons.md`, `AGENTS.md`, and `agentmemory` (`memory_recall`) before saving.

2. **Memory Review (`workflows/memory-review.md`)**
   - Audit all discovered memory backends (`memory/`, `MEMORY.md`/`memory.md`, `agentmemory`).
   - Identify:
     - **Promotion candidates** (patterns/fixes seen 2+ times → promote to `AGENTS.md` or `.agents/rules/`).
     - **Stale entries** (referencing deleted files, old APIs, or superseded decisions).
     - **Duplicates / conflicts** across `memory/`, `MEMORY.md`, and `agentmemory`.

3. **Promote (`workflows/promote.md`)**
   - Graduate proven patterns from scratchpad memory (`memory/lessons.md`, `MEMORY.md`, `agentmemory`) into enforced rules in `AGENTS.md` or `.agents/rules/<topic>.md` (using `templates/rule-template.md`).
   - Always confirm with the user before modifying `AGENTS.md` or `.agents/rules/`.

4. **Remember (`workflows/remember.md`)**
   - Save important knowledge, user corrections, or error fixes into the active shared memory:
     - Write/append to `memory/lessons.md` (or `memory/decisions.md` for architecture).
     - Call `memory_save` if `agentmemory` MCP is connected.
     - Update `MEMORY.md` / `memory.md` if the project uses one.

5. **Extract Skill (`workflows/extract.md`)**
   - Turn a recurring, multi-step fix or workflow into a standalone skill using `templates/skill-template.md`.
   - Save to `.agents/skills/<skill-name>/SKILL.md` (project-scoped) or `C:\Users\AhmedShaban\.gemini\config\skills\<skill-name>\SKILL.md` (global).

6. **Memory Status (`workflows/memory-status.md`)**
   - Report a health dashboard: which memory backends exist, file sizes/line counts, `agentmemory` status, recent uncurated brain/temp logs, and concrete cleanup recommendations.

---

## 4. Rules & Guardrails

- **Never fabricate history**: Only record errors, commands, and fixes directly observed in files, logs, or tool outputs.
- **Keep `AGENTS.md` lean**: Only promote high-signal, project-wide rules. Put file-type-specific rules in `.agents/rules/<topic>.md`.
- **Respect write approval**: Ask before deleting stale memories or rewriting `AGENTS.md` rules; appending verified lessons to `memory/lessons.md` or `agentmemory` should stay concise and non-destructive.
- **Cross-agent compatibility**: Write all rules and lessons in clear, tool-agnostic Markdown so Antigravity, Claude Code, Codex, and Cursor can all consume them without tool-specific assumptions.

---

## 5. Supporting Files

- `reference/memory-architecture.md` — Memory hierarchy and loading behavior
- `reference/promotion-rules.md` — Criteria for promoting notes to permanent rules
- `reference/rules-directory-patterns.md` — Path-scoped rule patterns
- `templates/rule-template.md` — Template for new rule files
- `templates/skill-template.md` — Template for extracted skills
- `workflows/` — Step-by-step procedures for `memory-review`, `promote`, `extract`, `remember`, and `memory-status`

