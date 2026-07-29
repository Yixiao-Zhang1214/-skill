# Report Schema

`build_report.py` accepts one UTF-8 JSON object.

## Contents

- [Minimal shape](#minimal-shape)
- [Usage environment](#usage-environment)
- [First use](#first-use)
- [Skill structure](#skill-structure)
- [Triggers](#triggers)
- [Workflow](#workflow)
- [Workflow preview](#workflow-preview)
- [Components](#components)
- [Dependencies](#dependencies)
- [Strengths, limitations, and lessons](#strengths-limitations-and-lessons)
- [Alternatives](#alternatives)
- [Coverage](#coverage)
- [Evidence](#evidence)

## Minimal shape

```json
{
  "meta": {
    "title": "A plain title",
    "skill_name": "example-skill",
    "generated_at": "2026-07-28T12:00:00+08:00",
    "language": "zh-CN",
    "confidence": "high",
    "research_status": "not_performed",
    "repository_url": "https://github.com/owner/repository"
  },
  "summary": {
    "one_liner": "One sentence naming the tool type and the problem it solves.",
    "audience": "Who benefits.",
    "problem": "What repeated problem it removes.",
    "verdict": "A balanced short verdict.",
    "best_for": ["Use case"],
    "not_for": ["Boundary"]
  },
  "usage_environment": {
    "current_host": {
      "id": "codex",
      "label": "Codex",
      "source": "runtime_context"
    },
    "declared_platforms": [],
    "compatibility": {
      "status": "unknown",
      "summary": "The available files do not confirm direct support.",
      "reasons": []
    }
  },
  "first_use": {
    "status": "ready",
    "status_text": "Prepare one Skill directory and start.",
    "install_documented": false,
    "steps": [],
    "author_installation": [],
    "first_prompt": "Help me understand this Skill.",
    "unknowns": []
  },
  "structure": {
    "root_label": "example-skill/",
    "completeness": "complete",
    "default_node_id": "structure-skill",
    "nodes": []
  },
  "triggers": [],
  "workflow": [],
  "workflow_preview": {
    "mode": "static",
    "label": "Previewed from Skill files; not executed.",
    "example_source": "generated",
    "scenario": "A representative request.",
    "steps": []
  },
  "components": [],
  "dependencies": [],
  "strengths": [],
  "limitations": [],
  "lessons": [],
  "alternatives": [],
  "next_actions": [],
  "coverage": {},
  "evidence": []
}
```

`meta.repository_url` is optional. When present, it must use HTTPS and point to `github.com`. The report shows it as a compact source link in the header.

## Usage environment

`usage_environment` answers whether the analyzed Skill can run in the application the user is currently using.

```json
{
  "current_host": {
    "id": "codex",
    "label": "Codex",
    "source": "runtime_context"
  },
  "declared_platforms": [
    {
      "id": "claude-code",
      "label": "Claude Code",
      "evidence_ids": ["ev-platform"]
    }
  ],
  "compatibility": {
    "status": "adaptation_needed",
    "summary": "Codex can read the files, but the Skill uses a platform-specific question tool.",
    "evidence_ids": [],
    "reasons": [
      {
        "plain": "One interaction tool belongs to another application.",
        "technical": "AskUserQuestion is named in the workflow.",
        "evidence_ids": ["ev-question-tool"]
      }
    ]
  }
}
```

- `current_host.source` is `runtime_context`, `explicit_parameter`, `user_choice`, or another short factual source label.
- `compatibility.status` is `direct`, `adaptation_needed`, or `unknown`.
- Use `direct` only when evidence explicitly supports the current host and no blocking conflict was found.
- A readable `SKILL.md` is not enough to claim direct compatibility.
- Keep platform-specific paths, tools, commands, plugins, and APIs in `reasons`.

## First use

`first_use` tells the reader how to start using the analyzed Skill. It is an action-oriented projection of dependency, trigger, and installation evidence, not a second verdict.

```json
{
  "status": "needs_setup",
  "status_text": "Install the required runtime before starting.",
  "install_documented": true,
  "steps": [
    {
      "title": "Install the runtime",
      "action": "Install the environment named by the Skill documentation.",
      "kind": "install",
      "required": true,
      "evidence_ids": ["ev-1"]
    }
  ],
  "author_installation": [
    {
      "platform": "Claude Code",
      "title": "Install for all projects",
      "action": "Clone the repository into the global skills directory.",
      "command": "git clone https://github.com/owner/repo ~/.claude/skills/example",
      "evidence_ids": ["ev-install"]
    }
  ],
  "first_prompt": "Help me with this task.",
  "unknowns": [
    "The repository does not provide an exact installation command."
  ]
}
```

- `status` is `ready`, `needs_setup`, `incomplete`, or `unknown`.
- `install_documented` records whether the target author provided installation instructions.
- Keep `steps` between one and five items in real execution order.
- `kind` is `environment`, `install`, `prepare`, `authorize`, or `start`.
- `required` is a boolean.
- Every step needs at least one evidence ID.
- `first_prompt` is an empty string only when no supported example exists.
- Use `unknowns` for missing commands, versions, paths, permissions, or data-handling details.
- Keep every author-provided installation method in `author_installation`. `command` may be empty when the author gave only prose.
- When `install_documented` is true, `author_installation` cannot be empty.
- Never invent an installation command.

## Skill structure

`structure` describes files that actually exist in the inspected Skill.

```json
{
  "root_label": "example-skill/",
  "completeness": "complete",
  "default_node_id": "structure-skill",
  "nodes": [
    {
      "node_id": "structure-skill",
      "parent_id": "",
      "path": "SKILL.md",
      "node_type": "file",
      "kind": "instruction",
      "name": "Instructions and rules",
      "role": "Defines when the Skill runs and what work it performs.",
      "importance": "core",
      "core": true,
      "child_count": 0,
      "default_expanded": false,
      "relations": ["scripts/"],
      "evidence_ids": ["ev-1"]
    }
  ]
}
```

Allowed `completeness` values: `complete`, `sampled`, `partial`, `unknown`.

Allowed `node_type` values: `file`, `directory`.

Rules:

- Use one unique `node_id` per node.
- Use an empty `parent_id` only for top-level nodes.
- Every non-empty parent must exist and must be a directory.
- Keep `path` relative to the inspected Skill root.
- Do not include empty conventional folders or invented files.
- Set `default_node_id` to an existing file, normally `SKILL.md`.
- `child_count` must match the number of direct children present in `nodes`.
- `relations` contains relative paths already present in the structure.
- Directory evidence may be empty. Material file claims should cite evidence.
- When inspection is not complete, explain the limitation in `coverage` and use the matching `completeness` value.

## Reusable fields

Many objects may include:

```json
{
  "title": "Short label",
  "plain": "Plain-language explanation.",
  "detail": "Optional technical detail.",
  "evidence_ids": ["ev-1"],
  "confidence": "high"
}
```

Allowed confidence values: `high`, `medium`, `low`, `unknown`. Global confidence stays in the data model for validation but is not shown in the opening summary.

## Triggers

```json
{
  "phrase": "Explain this Skill",
  "kind": "declared",
  "why": "The description explicitly names this request.",
  "evidence_ids": ["ev-1"]
}
```

`kind` is `declared`, `inferred`, `needs_context`, or `non_trigger`.

## Workflow

```json
{
  "action": "Inspect the files",
  "purpose": "Build a safe map before interpreting behavior.",
  "input": "Skill directory",
  "output": "Inspection JSON",
  "optional": false,
  "evidence_ids": ["ev-2"]
}
```

Every new report should add a stable `id`, such as `step-1`, so the preview can refer to the same step.

## Workflow preview

`workflow_preview` gives the reader a concrete, clearly labeled walkthrough without implying that the target Skill ran.

```json
{
  "mode": "static",
  "label": "Previewed from Skill files; not executed.",
  "example_source": "generated",
  "scenario": "A user asks for a concise meeting brief.",
  "steps": [
    {
      "workflow_step_id": "step-1",
      "explanation": "The Skill first finds decisions, owners, dates, and open questions.",
      "example": {
        "user_input": "Here are my meeting notes.",
        "skill_action": "Reads the notes and groups four kinds of information.",
        "result": "A checked list ready for formatting.",
        "status": "simulated"
      },
      "evidence_ids": ["ev-workflow"]
    }
  ]
}
```

- `mode` is `static`, `partial`, `executed`, or `explanation_only`.
- `example_source` is `bundled`, `declared`, `generated`, or `none`.
- Preview steps align one-to-one with workflow steps.
- `example.status` is `simulated`, `blocked`, `executed`, or `explained`.
- Use `executed` only when runtime validation is `passed` or `partial`.
- Use `blocked` at a step that requires unavailable login, authorization, network, runtime, or another external capability.
- Never invent an unverifiable calculation or external result.

## Components

```json
{
  "path": "scripts/inspect_skill.py",
  "role": "Creates a read-only inventory.",
  "kind": "script",
  "importance": "core",
  "evidence_ids": ["ev-3"]
}
```

`kind` may be `instruction`, `script`, `reference`, `asset`, `metadata`, or `other`.

## Dependencies

```json
{
  "name": "Browser user-state",
  "kind": "optional_tool",
  "purpose": "Collect public competitor evidence.",
  "data_access": "Public web pages and signed-in pages visible to the user.",
  "fallback": "Skip external research and label the gap.",
  "risk": "Private Skill text must not be sent to external pages.",
  "setup": {
    "authorization": true,
    "installation": true,
    "note": "Enable the research capability and ask the user to authorize public-web access."
  },
  "evidence_ids": ["ev-4"]
}
```

Every dependency needs `setup`. `authorization` and `installation` are booleans. `note` may be empty only when both booleans are false.

## Strengths, limitations, and lessons

Use the reusable fields. A limitation may add:

```json
{
  "severity": "medium",
  "mitigation": "Open the generated HTML in a real browser."
}
```

A lesson may add:

```json
{
  "pattern": "Static first, JavaScript second",
  "copy_when": "The output must work offline.",
  "caution": "Do not hide essential content behind controls."
}
```

## Alternatives

```json
{
  "name": "General-purpose agent",
  "category": "substitute",
  "best_at": "Quick informal explanation.",
  "tradeoff": "Less consistent evidence and report structure.",
  "source_url": "",
  "source_label": "",
  "retrieved_at": ""
}
```

`category` is `direct`, `competitor`, `substitute`, or `adjacent`.

`direct` and `competitor` name a specific product or Skill and require a safe HTTPS `source_url`. Generic `substitute` and `adjacent` categories may leave source fields empty.

## Coverage

```json
{
  "files_discovered": 12,
  "files_read": 9,
  "files_skipped": 3,
  "bytes_read": 48000,
  "limits": ["Large binary assets were listed but not read."],
  "blind_spots": ["Runtime behavior was not executed."],
  "validation": {
    "static": {
      "status": "passed",
      "note": "Data and HTML validators passed."
    },
    "browser": {
      "status": "passed",
      "note": "Desktop, narrow layout, focus, and disclosures were checked."
    },
    "runtime": {
      "status": "not_performed",
      "note": "The target Skill was not executed."
    }
  }
}
```

`validation` separates three different claims. Allowed status values are `passed`, `partial`, `failed`, and `not_performed`.

- `static` records deterministic data and HTML checks.
- `browser` records visual and interaction inspection of the generated report.
- `runtime` records whether the analyzed Skill itself was executed in a real tool and permission environment.

Passing static or browser checks must not silently change `runtime` to `passed`.

## Evidence

```json
{
  "id": "ev-1",
  "claim_type": "observed",
  "path": "SKILL.md",
  "line": 2,
  "heading": "",
  "excerpt": "Short supporting excerpt.",
  "note": ""
}
```

`claim_type` is `observed`, `inferred`, `researched`, or `unknown`.

For researched evidence, add:

```json
{
  "url": "https://example.com/official-page",
  "source_label": "Official documentation",
  "retrieved_at": "2026-07-28"
}
```

## Validation requirements

- All top-level keys in the minimal shape are required.
- `meta.title`, `meta.skill_name`, and `summary.one_liner` must be non-empty.
- `usage_environment`, `first_use`, `workflow_preview`, and `structure` must be objects.
- Direct compatibility must cite explicit current-host support.
- Author installation instructions must be present whenever `install_documented` is true.
- Workflow preview steps must align one-to-one with workflow steps.
- A non-executed preview must not claim a step was executed.
- Every referenced evidence ID must exist.
- Structure node IDs, parent relationships, paths, and direct child counts must be valid.
- Strings are plain text. Do not place raw HTML in JSON fields.
- URLs are allowed only for citations. The final document must not load them as runtime resources.
- Keep the generated HTML below 3 MB unless the user approves a larger artifact.

Run `scripts/validate_report_data.py` before rendering. Read
`content-design.md` for the expected depth, item counts, non-trigger examples,
dependency fallbacks, and evidence coverage.
