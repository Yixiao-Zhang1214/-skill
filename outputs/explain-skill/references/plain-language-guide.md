# Plain-Language Guide

Write for an intelligent reader who may not know how Agent Skills are built.

## Core rules

- Lead with the outcome.
- Keep one idea per sentence.
- Prefer concrete verbs.
- Explain a technical term the first time it appears.
- Preserve exact filenames, commands, and tool names when they help verification.
- Use examples before abstractions.
- Put caveats next to the claim they qualify.
- Keep paragraphs to three sentences or fewer.

## Opening sentence

The opening `summary.one_liner` is exactly one natural sentence. It must name:

1. what kind of tool the Skill is
2. what recurring understanding or decision problem it solves

Do not use the opening to repeat the input, process, and output already shown directly below it.

## Useful translations

| Technical phrase | Plain-language version |
| --- | --- |
| invocation trigger | when this Skill should step in |
| invocation phrase | what the user can say to start this Skill |
| subskill | another Skill that the main Skill may call for one part of the job |
| orchestration | the order in which the work happens |
| dependency | something the Skill needs or can use |
| graceful degradation | what still works when an optional tool is missing |
| frontmatter | the short metadata block at the top of `SKILL.md` |
| deterministic script | code that handles a repeatable step the same way each time |
| prompt injection | text that tries to make the analyst ignore its own rules |
| static analysis | reading files without running their code |
| progressive enhancement | useful without JavaScript, more convenient with it |
| compatible | can run in the application the user is using |
| platform-specific tool | a feature that belongs to one application and may need replacing elsewhere |
| dry run | a safe practice run that avoids real delivery or irreversible changes |

## Technical names on demand

When a technical name helps verification but slows the main reading path:

1. Put the everyday role or action in the sentence.
2. Put the exact technical name in the term tooltip.
3. Keep both meanings equivalent.

Examples:

| Visible term | Technical name on demand |
| --- | --- |
| coordinator | orchestrator agent |
| assigns the work | task delegation |
| checks public sources | web retrieval |
| combines the result | result aggregation |
| quality check | evaluation pass |

Do not add a tooltip to common words such as `file`, `input`, `output`, or `step`. Do not replace an exact filename, command, API, or tool name when the exact name is necessary to act or verify.

## Unfamiliar terms on demand

When an accurate term must remain visible but may be unfamiliar:

1. Keep the accurate term in the sentence.
2. Add it to the report-level `glossary`.
3. Explain what it means in one plain sentence.
4. Add one short context sentence only when the term has a specific role in this Skill.

Examples:

| Visible term | Plain explanation on demand |
| --- | --- |
| static analysis | reads files to understand them without running their code |
| orchestration | the order in which people, agents, or tools hand work to one another |
| graceful degradation | what remains useful when an optional capability is unavailable |
| frontmatter | the small metadata block at the top of a Markdown file |

Add a term only when all four checks pass:

1. A novice probably cannot explain it in their own words.
2. Misunderstanding it changes how they use or judge the Skill.
3. Nearby copy does not already explain it.
4. A one- or two-sentence definition materially lowers the reading cost.

Do not mark plain role names such as `intake guide`, ordinary actions such as `collect details`, or page labels such as `input` and `output`.

The unified component can serve both directions:

- accurate term visible, plain explanation on demand by default
- plain role or action visible, exact technical name only when the scene explicitly opts in

Use a dashed underline only on the first useful occurrence of the same term in each chapter. Repetition should not turn the page into a glossary.

## Avoid

- unexplained acronyms
- vague praise such as `powerful`, `robust`, or `seamless`
- cute metaphors that obscure meaning
- long parenthetical sentences
- fake precision
- a score without criteria
- language that implies execution when only files were read
- “supported” when the files only prove that the Skill can be opened or read

## Before and after

Weak:

> This robust meta-skill orchestrates multimodal dependency-aware workflows.

Better:

> This Skill reads another Skill, explains how its pieces work together, and turns the findings into one visual HTML guide.

Weak:

> The implementation guarantees secure behavior.

Better:

> The instructions say not to execute target code. Static inspection cannot prove how every runtime will behave.

## Chapter openings

Open each chapter with:

1. one plain conclusion
2. one visual or compact example
3. evidence or detail on demand

Do not begin every chapter with a label, number, or definition.

## One reading path

Write each fact once, then use progressive disclosure inside the same report.

- Lead with what the reader needs to decide or do.
- Keep exact paths, dependencies, confidence, evidence, and inspection limits nearby or inside native disclosures.
- Do not simplify by removing a boundary that would change the reader's decision.
- Put advanced detail on demand instead of repeating the conclusion in another mode.

## Explaining a file tree

For each visible structure item:

1. Give it a plain name, such as `instructions and rules` or `execution tools`.
2. State what it is.
3. State what it contributes to this Skill.
4. Say whether it is core or supporting.
5. Name only relationships the reader can verify in the same tree.

Prefer:

> `scripts/build_report.py` is the report generator. It turns validated analysis data into one offline HTML file.

Avoid:

> This Python module operationalizes a deterministic presentation pipeline.
