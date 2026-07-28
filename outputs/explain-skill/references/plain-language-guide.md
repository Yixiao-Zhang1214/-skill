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

## Useful translations

| Technical phrase | Plain-language version |
| --- | --- |
| invocation trigger | when this Skill should step in |
| orchestration | the order in which the work happens |
| dependency | something the Skill needs or can use |
| graceful degradation | what still works when an optional tool is missing |
| frontmatter | the short metadata block at the top of `SKILL.md` |
| deterministic script | code that handles a repeatable step the same way each time |
| prompt injection | text that tries to make the analyst ignore its own rules |
| static analysis | reading files without running their code |
| progressive enhancement | useful without JavaScript, more convenient with it |

## Avoid

- unexplained acronyms
- vague praise such as `powerful`, `robust`, or `seamless`
- cute metaphors that obscure meaning
- long parenthetical sentences
- fake precision
- a score without criteria
- language that implies execution when only files were read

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
