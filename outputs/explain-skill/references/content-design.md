# Report Content Design

Use this guide after inspecting the target and before writing `report.json`.

## Contents

- [Content order](#content-order)
- [Understand mode contracts](#understand-mode-contracts)
- [Professional mode contracts](#professional-mode-contracts)
- [Plain-language limits](#plain-language-limits)
- [Final self-check](#final-self-check)

The report has two reading modes that use the same analysis.

- `understand`: the default, short explanation for a reader who does not know how Skills are built.
- `professional`: the complete analysis, including dependencies, uncertainty, alternatives, coverage, and evidence.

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

## Understand mode contracts

The default mode has six chapters.

### Meet it

- Open with one sentence that names the tool type and the problem it solves.
- Answer input, action, and output in one glance.
- Use ordinary words before file or tool names.
- Do not show global confidence in the opening.

### When it steps in

- Reuse the professional trigger examples.
- Include one clear match, one non-trigger, and one request that needs more context.
- Explain the decision and the signal that led to it.

### One concrete task

- Use one representative user request.
- Merge the professional workflow into two to five meaningful stages.
- Name stages by the work itself, not by generic numbers.
- Each stage needs a plain explanation and a visible result.

### What it contains

- Show the actual inspected file tree.
- Explain every visible node with a plain name and role.
- Select `SKILL.md` by default when it exists.
- Only show folders and files that exist.
- Label incomplete inspection next to the tree.

### What is worth learning

- Show at most three lessons.
- Assign each lesson one transfer label: `direct`, `adapt`, or `caution`.
- Use the professional lesson text and evidence. Do not invent a second lesson.
- In understand mode, name the action in everyday language before naming the pattern.
- Prefer `ask one question at a time` over `progressive input collection`, and explain technical names only in professional mode.

### Before using it

- Show at most three high-priority limitations.
- Show the impact and the action first.
- Put the supporting reason in a native disclosure labelled `Why this conclusion`.
- Keep unverified runtime behavior explicitly unverified.

## Section contracts

### Summary

- Write one natural sentence that names the tool type and the recurring problem it solves.
- Leave input, transformation, and output to the three-part flow directly below it.
- Name a concrete audience, not `everyone`.
- Describe the repeated problem without marketing language.
- Write a balanced verdict in one or two sentences.
- Include two or three `best_for` and `not_for` items.

### Triggers

- Provide three to six natural user requests.
- Include at least one declared or strongly supported trigger.
- Include at least one nearby request that should not trigger the Skill.
- Include one request that cannot be decided without more context.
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

### Structure

- Include every visible top-level node from the inspected Skill.
- Group large folders using real directory nodes.
- Give core files a specific plain name and role.
- Describe relations only when both paths are present.
- Do not imply full coverage when inspection was sampled or partial.
- Do not invent missing `scripts`, `references`, `assets`, or `agents` directories.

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
- Link a named direct competitor to an official HTTPS page or repository.
- Generic substitutes and adjacent categories do not need a link.
- If external research was not performed, leave source fields empty and label the research status.

### Dependencies

- Give every dependency explicit `authorization` and `installation` booleans.
- When either is required, state what the user must do before use.
- Render setup needs as text labels so meaning does not depend on color.

### Dense professional sections

- Let short trigger examples form two columns when space allows.
- Keep workflow order visible, but collapse per-step input, output, and evidence by default.
- Group components by top-level path and collapse every group by default.

### Evidence and coverage

- Cite every material workflow, component, dependency, strength, and limitation claim.
- Keep excerpts short and specific.
- Write each evidence `note` as a concise answer to “what does this prove?”.
- Use relative paths for local evidence.
- Group evidence by root file or top-level source directory and collapse every source group by default.
- Show the evidence note, claim type, exact path, and line before the original excerpt.
- Use a compact two-column index when space allows and one column on narrow screens.
- Record skipped files, binaries, symlinks, limits, and runtime uncertainty.
- Uncertainty belongs next to the affected claim, not only in the final disclaimer.
- Report static validation, browser inspection, and target runtime verification as three separate states.
- Never turn a passed HTML check into a claim that the target Skill ran successfully.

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
- authorization and installation needs are explicit
- strengths are supported by evidence
- limitations do not overclaim execution
- lessons are transferable
- alternatives state the research boundary
- named competitors have a source link
- understand mode is shorter than the professional report
- the structure tree matches the inspected file inventory
- every referenced evidence ID exists
