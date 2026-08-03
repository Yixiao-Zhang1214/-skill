# Explain Skill GitHub README Design

**Date:** 2026-08-03

## Goal

Create a repository-root `README.md` that helps a first-time visitor understand Explain Skill within 30 seconds, then gives interested users enough detail to install, invoke, evaluate, and contribute to the project.

The README is a project introduction, not a replacement for the Skill's internal technical references.

## Audience

- Nontechnical users who want to understand an unfamiliar Agent Skill.
- Skill authors who want a readable, evidence-backed review of their work.
- Developers evaluating the implementation, safety boundary, or report pipeline.

## Language

Use Chinese for the full README and place a short English summary near the top. Keep technical names in English only where they are required for installation, invocation, file references, or verification.

## Information Architecture

The README follows a product-introduction structure:

1. Project name, one-line Chinese value proposition, and short English summary.
2. The problem it solves.
3. What readers can learn from one report.
4. A compact explanation of the analysis-to-HTML process.
5. Installation guidance for Explain Skill.
6. Invocation examples for Codex, Claude Code, and other compatible Agent Skill hosts, without claiming unsupported compatibility.
7. Accepted inputs and the standalone HTML output.
8. Core capabilities and safety boundaries.
9. Repository structure and local validation commands.
10. Current status and a restrained roadmap.

## Writing Principles

- Lead with user outcomes before implementation details.
- Prefer short paragraphs, concrete examples, and scannable tables or lists.
- Explain unfamiliar terms in the sentence where they first appear.
- Clearly separate static inspection from proven runtime behavior.
- Do not claim that every Agent host can install or run the Skill unchanged.
- Do not invent installation commands, published packages, screenshots, badges, licenses, or roadmap commitments.
- Do not link to local generated reports because they are intentionally excluded from GitHub.
- Keep the existing untracked `site/` starter and local analysis artifacts out of the README commit.

## Usage Guidance

The README should offer a simple first attempt: give the Skill repository or directory to the current Agent application and ask it to install or use Explain Skill to analyze the target. It must also tell readers to follow host-specific Skill installation rules when direct installation is unavailable.

Invocation examples should include the explicit Skill name so automatic routing is not assumed:

> Use Explain Skill to analyze this Skill and create a plain-language, evidence-backed HTML guide.

The Chinese example should express the same intent naturally.

## Technical Detail Level

Show the pipeline at a high level:

`Skill directory / SKILL.md / ZIP` → safe static inventory → evidence-backed analysis → validation → offline HTML report

List the main scripts and reference directories, but defer field-level schema details to files under `outputs/explain-skill/references/`.

## Acceptance Criteria

- A new visitor can identify what the project does, who it is for, and what it outputs without opening another file.
- Installation and invocation guidance distinguishes verified project behavior from host-dependent steps.
- Inputs, dependencies, validation commands, and safety boundaries match the current source.
- The document uses Chinese as the main language and includes a concise English summary.
- No generated HTML, report JSON, target repository, local absolute path, or untracked site artifact is added to Git.
- All Markdown links resolve to tracked repository files or public HTTPS pages.
