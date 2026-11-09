# Configuration

The engine uses strict JSON from `.local-review.json` in the repository root. YAML is intentionally unsupported so the stdlib-only engine can reject duplicate keys, unknown fields, and ambiguous parsing consistently.

## Example

```json
{
  "schema_version": 1,
  "profile": "balanced",
  "fail_on": ["critical", "major"],
  "ignore": [
    ".git/**",
    "build/**",
    ".dart_tool/**",
    "node_modules/**",
    "dist/**",
    "coverage/**"
  ],
  "generated": [
    "**/*.g.dart",
    "**/*.freezed.dart",
    "**/*.mocks.dart",
    "**/*.gr.dart",
    "**/*.gen.dart"
  ],
  "checks": "auto",
  "limits": {
    "config_bytes": 65536,
    "requirements_bytes": 262144,
    "max_files": 500,
    "max_untracked_files": 500,
    "max_file_bytes": 2000000,
    "max_file_diff_chars": 200000,
    "max_total_diff_chars": 600000,
    "check_timeout_seconds": 600,
    "check_output_bytes": 100000
  },
  "reviewer": {
    "require_independent": true
  }
}
```

## Fields

- `schema_version`: must be `1`.
- `profile`: `quiet`, `balanced`, or `assertive`; advisory context for the reviewer.
- `fail_on`: additional severities that block a pass; `critical` and `major` are always enforced and cannot be removed by repository configuration.
- `ignore`: path patterns intentionally omitted; a matching target file makes the review `incomplete` rather than silently passing.
- `generated`: generated-path patterns; a matching target file is classified and makes the review `incomplete`.
- `checks`: `auto` or additional built-in IDs. Repository configuration cannot remove automatically detected mandatory Flutter/Dart gates.
- `limits`: bounded file, diff, output, and timeout limits with engine-enforced hard ceilings.
- `reviewer.require_independent`: must remain `true`; repository configuration cannot disable the fresh-context gate.

Built-in check IDs:

- `flutter_format`
- `flutter_analyze`
- `flutter_test`
- `dart_format`
- `dart_analyze`
- `dart_test`

No arbitrary command strings are accepted. Project scripts that need shell execution must be run separately under the project's normal approval and safety rules, then cited as additional evidence; they do not become trusted engine checks.

Detected checks do not execute by default. `prepare --run-checks` requires explicit user approval because analyzers/tests execute repository code. The engine uses a temporary copy, a minimal allow-listed environment, timeout/output caps, and `--no-pub` where available, but it cannot provide an OS-level network sandbox.

## Profiles

Profiles do not silently change mandatory safety gates:

- `quiet`: report high-confidence, material findings.
- `balanced`: default correctness/security/reliability depth.
- `assertive`: include lower-impact maintainability and testability findings.

## Path Rules and Learnings

Formal path-specific rules belong in repository `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, architecture docs, or a project-scoped copy of this skill. Incremental preferences use `learn-add` only after explicit user approval. Learnings remain advisory and cannot change `fail_on`, checks, evidence grounding, freshness, or independence.
