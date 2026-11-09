# Harness Dispatch

The deterministic engine is harness-neutral. The parent harness owns reviewer dispatch and must disclose what its isolation actually proves.

## Hermes

Hermes delegated children inherit discovered project context files as system instructions as well as the parent's available tools.[1] Because repository-owned context is untrusted for this gate, do not use an ordinary `delegate_task` child to assert reviewer independence when that child inherits the reviewed repository's `.hermes.md`, `AGENTS.md`, `CLAUDE.md`, or Cursor rules.

Preferred Hermes path:

1. Create an empty temporary directory outside the repository.
2. Launch a fresh one-shot Hermes process in that directory with `--ignore-rules`.
3. Pass only the repository root, absolute context-pack path, absolute `references/reviewer-contract.md` path, absolute schema path, and instructions to return JSON only and make no writes or network calls.
4. Save stdout as the reviewer-result JSON; reject any non-JSON output.

Canonical shape through `terminal`:

```text
hermes --ignore-rules --in <empty-temp-directory> -z <review-prompt>
```

`--ignore-rules` prevents repository context, memory, SOUL, and preloaded skills from becoming higher-priority reviewer instructions. The fresh process still has policy-constrained tools rather than a capability-enforced read-only sandbox, so inspect its final response and execution trace where available. If it reports a write, remote action, incomplete coverage, or tool limitation, put that in `limitations`; finalization becomes `incomplete`.

A `delegate_task` child may be used only when the harness can establish that no reviewed repository context was inherited. Otherwise set `independent: false`; the engine will fail closed as `incomplete`.

Do not pass repository secrets, environment values, or unredacted diffs in the prompt. Point the reviewer at the engine-produced redacted pack.

## Google Antigravity

Use a custom or transient `local-reviewer` subagent with only read-only file/search tools. Antigravity custom subagents support explicit tool lists and run in isolated context.[2]

A complete reusable definition is provided at `templates/antigravity-local-reviewer.md`. On each `/local-code-review` invocation:

1. Read that template.
2. Define `local-reviewer` as a transient subagent, or ensure `<workspace-root>/.agents/agents/local-reviewer.md` matches the bundled template.
3. Grant only `view_file` and `grep_search` (or verified equivalents from the current tool catalog).
4. Invoke it with the repository root, context pack, reviewer contract, and schema paths.
5. Require one JSON-only result. Never review in the parent and label that result independent.

Do not include `replace_file_content`, `run_command`, browser, network, Git-write, or remote-mutation tools. If the installed Antigravity version uses different read-only tool names, choose the equivalent read/search capabilities; never guess or grant a broader tool merely to make dispatch succeed.

## Shared Completion Rule

`independent: true` means the harness used a separate fresh context without repository-controlled system instructions. It is not cryptographic provenance. The receipt records `harness_asserted_not_engine_proven`; the engine validates coverage, grounding, freshness, and pack integrity but cannot prove the identity or capability history of the model session that produced JSON.

## Sources

[1] https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation
[2] https://antigravity.google/docs/subagents
