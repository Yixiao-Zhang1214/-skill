# Report Schema

`build_report.py` accepts one UTF-8 JSON object.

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
    "one_liner": "One sentence.",
    "audience": "Who benefits.",
    "problem": "What repeated problem it removes.",
    "verdict": "A balanced short verdict.",
    "best_for": ["Use case"],
    "not_for": ["Boundary"]
  },
  "triggers": [],
  "workflow": [],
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

`kind` is `declared`, `inferred`, or `non_trigger`.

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
  "evidence_ids": ["ev-4"]
}
```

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

`category` is `direct`, `substitute`, or `adjacent`.

## Coverage

```json
{
  "files_discovered": 12,
  "files_read": 9,
  "files_skipped": 3,
  "bytes_read": 48000,
  "limits": ["Large binary assets were listed but not read."],
  "blind_spots": ["Runtime behavior was not executed."]
}
```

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
- Every referenced evidence ID must exist.
- Strings are plain text. Do not place raw HTML in JSON fields.
- URLs are allowed only for citations. The final document must not load them as runtime resources.
- Keep the generated HTML below 3 MB unless the user approves a larger artifact.

Run `scripts/validate_report_data.py` before rendering. Read
`content-design.md` for the expected depth, item counts, non-trigger examples,
dependency fallbacks, and evidence coverage.
