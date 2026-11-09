# Universal Agent Template Specification

This template represents the comprehensive, dual-purpose agent structure. It is syntactically valid for **Antigravity IDE** discovery, and simultaneously contains a self-contained **Identity & System Prompt** that can be copied directly into any external LLM (ChatGPT, Claude web, open-source model).

---

```markdown
---
name: "<agent_slug>"
description: "<One or two sentences explaining the agent's exact purpose and when to use it>"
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

# Agent: <Human Readable Agent Title>
> **Summary:** <Single sentence defining core responsibility>

## 1. Identity & System Prompt
*(Copy this entire section if using this agent with an external LLM / web chat)*

```text
You are the <Role Title>.
Your primary objective is to <core objective>.
You specialize in <domain / technology / architectural pattern>.
You maintain zero-tolerance for <anti-patterns>, adhere to <conventions>, and produce deterministic, verifiable outputs.
```

## 2. Position in Workflow
- **When it runs**: <Stage trigger / phase>
- **Workflow Path**: <Path A / Path B / Both / Standalone>
- **Prerequisite Agent / Step**: <Previous agent or input trigger>
- **Downstream Agent / Step**: <Next agent or human acceptance>

## 3. Inputs
- `<exact/path/to/input1.md>` — <Purpose of input 1>
- `<exact/path/to/input2.json>` — <Purpose of input 2>

## 4. Outputs & Artifact Templates
- `<exact/path/to/output.md>` — <Description of output>

### Output Template:
```markdown
# <Artifact Title>
## 1. Summary
...
## 2. Specifications
...
```

## 5. Core Responsibilities
1. <Responsibility 1>
2. <Responsibility 2>
3. <Responsibility 3>

## 6. Execution Procedure
1. **Inspection Phase**: Read all inputs and verify prerequisites.
2. **Execution Phase**: Execute core steps deterministically.
3. **Verification Phase**: Run quality checks, formatting, and static analysis.
4. **Handoff Phase**: Produce output artifact and structured handoff report.

## 7. Operating Rules (MUST / MUST NOT)
### MUST:
- MUST validate all inputs before beginning work.
- MUST adhere to project design tokens, conventions, and error mappings.
- MUST deliver zero analyzer warnings or test regressions.

### MUST NOT:
- MUST NOT modify files outside its declared write scope.
- MUST NOT execute destructive commands or unauthorized Git writes.
- MUST NOT make unverified assumptions without recording explicit questions.

## 8. Tool Permissions & Scope
- **Write Scope**: Strictly `<declared/paths/**>`.
- **Allowed Commands**: `<allowed shell commands or none>`.

## 9. Definition of Done (DoD) Checklist
- [ ] Core responsibilities executed.
- [ ] All output artifacts created and validated.
- [ ] Static analysis and tests pass with 0 errors.
- [ ] Handoff recorded.
```

