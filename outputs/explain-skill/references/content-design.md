# Report Content Design

Use this guide after inspecting the target and before writing `report.json`.

## Contents

- [Content order](#content-order)
- [First-use contract](#first-use-contract)
- [Section contracts](#section-contracts)
- [Plain-language limits](#plain-language-limits)
- [Final self-check](#final-self-check)

The report has one complete reading path. Lead with plain conclusions, then keep exact dependencies, uncertainty, alternatives, coverage, and evidence available in the same document.

The report should help a reader answer four questions:

1. What does this Skill help me finish?
2. How do I start using it, and what setup is still missing?
3. What would happen in a representative task, even if I do not install it?
4. Should I use it, learn from it, or choose something else?

## Content order

Write conclusions before implementation detail:

1. outcome and audience
2. one reliable invocation phrase for the current application
3. first-use readiness and actions
4. problem and boundary
5. trigger examples
6. execution journey
7. files and dependencies
8. strengths, limitations, and lessons
9. alternatives and verdict
10. evidence and coverage

## Invocation contract

- Lead with one short phrase the user can actually send.
- Prefer an author-provided default prompt or example over a derived phrase.
- Label every phrase as author-provided or derived from trigger evidence.
- Keep the invocation status identical to the current-host compatibility status.
- When compatibility is unknown, explain the gap instead of inventing a phrase.
- Keep alternatives to three or fewer and do not repeat trigger-table examples mechanically.
- Treat another Skill as a subskill only when an explicit call, recommendation, configuration, or documented nested package proves the relationship.
- Give a direct subskill its own phrase only when evidence supports direct use.
- For an automatic subskill, say when the main Skill calls it and that the user does not need to invoke it separately.
- For an uncertain relationship, state that direct use cannot be confirmed and omit the phrase.
- Never put installation commands, absolute local paths, credentials, or secrets in an invocation phrase.

## First-use contract

- Lead with the user's current application and one compatibility conclusion.
- Separate “files can be read” from “the Skill can run as written”.
- Prefer explicit platform support evidence over structural inference.
- State whether the Skill is ready, needs setup, is incomplete, or cannot be confirmed.
- Turn installation, input, authorization, and trigger evidence into one to five ordered actions.
- Show only actions the reader really needs.
- Mark every action required or optional.
- Cite every factual action.
- Provide one natural first request when evidence supports it.
- Put missing commands, versions, paths, permissions, and data-handling rules in `unknowns`.
- Never invent an installation command.
- Preserve every useful installation method the author actually provides.
- If installation instructions target another application, say so next to the instruction.
- Keep the complete dependency explanation in the dependencies chapter.

## Section contracts

### Summary

- Write one natural sentence that names the tool type and the recurring problem it solves.
- Keep the audience, first input, and final output visible directly below it.
- Name a concrete audience, not `everyone`.
- Describe the repeated problem without marketing language.
- Write a balanced verdict in one or two sentences.
- Include two or three `best_for` and `not_for` items.

### Invocation

- Provide one primary phrase unless current-host compatibility is unknown.
- Keep the phrase natural, task-focused, and short enough to scan.
- Cite every phrase and every subskill relationship.
- Show the current-host compatibility next to the phrase.
- Hide the subskill region completely when no subskills were found.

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
- Pair every abstract action with one concrete example step.
- Prefer bundled or declared examples. Label report-generated scenarios.
- Mark static previews as not executed.
- Stop the example at unavailable authorization, network, runtime, or external tools.
- Do not produce an unverifiable calculation or external result to make the example look complete.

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
- Write each item as “how it works, what it improves, evidence”.
- Avoid generic praise such as `powerful`, `robust`, or `well designed`.

### Limitations

- Include two to four meaningful limitations.
- Separate missing evidence from an actual defect.
- Give a realistic mitigation.
- Write each item as “when it fails, what happens, how to improve it”.
- Never imply that static inspection proved runtime failure.

### Lessons

- Include two to four transferable patterns.
- Explain when another Skill author should copy the pattern.
- Include one caution so the lesson is not universalized.
- Write each item as “pattern, why it works, when to reuse it”.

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

### Dense sections

- Let short trigger examples form two columns when space allows.
- Keep workflow order visible and align each explanation with its concrete example.
- Collapse per-step input, output, and evidence by default.
- Group components by top-level path and collapse every group by default.
- Combine strengths, limitations, and lessons into one design review with three categories.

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
- first-use status agrees with dependency setup requirements
- first-use actions are evidence-backed and ordered
- the structure tree matches the inspected file inventory
- every referenced evidence ID exists
