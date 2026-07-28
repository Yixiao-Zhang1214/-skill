# Report Content Design

Use this guide after inspecting the target and before writing `report.json`.

The report should help a reader answer three questions:

1. What does this Skill help me finish?
2. What actually happens when it runs?
3. Should I use it, learn from it, or choose something else?

## Content order

Write conclusions before implementation detail:

1. outcome and audience
2. problem and boundary
3. trigger examples
4. execution journey
5. files and dependencies
6. strengths, limitations, and lessons
7. alternatives and verdict
8. evidence and coverage

## Section contracts

### Summary

- Write one or two natural sentences that name the input, transformation, and useful output when possible.
- Prefer an explicit sentence boundary over relying on automatic line wrapping.
- Name a concrete audience, not `everyone`.
- Describe the repeated problem without marketing language.
- Write a balanced verdict in one or two sentences.
- Include two or three `best_for` and `not_for` items.

### Triggers

- Provide three to five natural user requests.
- Include at least one declared or strongly supported trigger.
- Include at least one nearby request that should not trigger the Skill.
- Explain why each example matches or does not match.
- Do not copy the Skill description verbatim as every example.

### Workflow

- Use three to eight actions.
- Start each action with a concrete verb.
- Give every action an input and output.
- Mark optional actions explicitly.
- Include verification and delivery when the Skill defines them.
- Keep branches in the purpose or detail instead of creating a large graph.

### Components

- Include only files that change behavior, knowledge, output, or presentation.
- Group trivial files by role.
- Explain what each component contributes, not merely its file type.
- Prefer four to ten component entries for a normal Skill.

### Dependencies

- Separate required input from optional tools and environmental requirements.
- State what data each dependency can access.
- State what still works when it is missing.
- Name permission or privacy risks next to the dependency.
- Do not describe a command mentioned in documentation as an installed dependency without supporting evidence.

### Strengths

- Include two to four observable design choices.
- Connect each design choice to a user benefit.
- Avoid generic praise such as `powerful`, `robust`, or `well designed`.

### Limitations

- Include two to four meaningful limitations.
- Separate missing evidence from an actual defect.
- Give a realistic mitigation.
- Never imply that static inspection proved runtime failure.

### Lessons

- Include two to four transferable patterns.
- Explain when another Skill author should copy the pattern.
- Include one caution so the lesson is not universalized.

### Alternatives

- Compare two to five choices by user job.
- Include direct competitors only when public evidence supports the category.
- Include substitutes such as manual reading or a general-purpose agent when useful.
- Do not invent pricing, adoption, or market position.
- If external research was not performed, leave source fields empty and label the research status.

### Evidence and coverage

- Cite every material workflow, component, dependency, strength, and limitation claim.
- Keep excerpts short and specific.
- Use relative paths for local evidence.
- Record skipped files, binaries, symlinks, limits, and runtime uncertainty.
- Uncertainty belongs next to the affected claim, not only in the final disclaimer.

## Plain-language limits

- Use one idea per sentence.
- Keep titles under 20 Chinese characters or 80 Latin characters.
- Keep a normal explanation under 90 Chinese characters or 220 Latin characters.
- Explain a technical name the first time it matters.
- Use exact filenames and tool names only when they help verification.
- Do not use em dash or en dash characters.
- Do not use raw HTML in report JSON.

## Final self-check

Before rendering, confirm:

- a reader can repeat the one-line purpose
- trigger examples include a non-trigger
- workflow has a clear start and final artifact
- required and optional dependencies are distinguishable
- strengths are supported by evidence
- limitations do not overclaim execution
- lessons are transferable
- alternatives state the research boundary
- every referenced evidence ID exists
