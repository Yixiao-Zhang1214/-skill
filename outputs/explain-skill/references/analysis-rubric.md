# Analysis Rubric

Use this rubric to understand a Skill, not merely summarize its files.

## 1. Purpose

Answer:

- What job does this Skill help a person complete?
- What pain, confusion, or repeated work does it reduce?
- Who is most likely to benefit?

Write one sentence that passes this test: a reader can repeat it to another person without using jargon.

## 2. Trigger

Identify:

- Explicit phrases in the description that should activate the Skill.
- User situations that imply the Skill even when its name is not mentioned.
- Nearby requests that should not activate it.

Separate declared triggers from inferred examples.

## 3. Execution journey

Reconstruct the intended journey as concrete actions:

`input -> inspect -> decide -> use tools or references -> produce artifact -> verify -> deliver`

Name branches, optional steps, stopping conditions, and degradation paths. Do not imply that code was executed.

## 4. Composition

Explain what each meaningful file contributes:

- `SKILL.md`: orchestration and policy.
- `scripts/`: deterministic operations.
- `references/`: knowledge loaded when needed.
- `assets/`: material copied or rendered into outputs.
- `agents/`: product-facing metadata.

Group low-value boilerplate. Do not create one paragraph per trivial file.

## 5. Dependencies and permissions

Classify every dependency:

- `required`: the core output cannot be produced without it.
- `optional`: improves quality or coverage.
- `target-owned`: belongs to the analyzed Skill, not to this explainer.
- `environmental`: runtime, network, browser, operating system, or credentials.

For each dependency, say what it enables, what data it can access, and what happens when it is missing.

## 6. Strengths

Give credit only for observable design choices. Good evidence includes:

- precise trigger language
- safe defaults
- clear decomposition
- progressive disclosure
- deterministic scripts
- graceful degradation
- verification steps
- reusable assets

Connect every strength to its user benefit.

## 7. Limitations and risks

Distinguish:

- design limitation
- missing evidence
- runtime uncertainty
- privacy or permission risk
- maintainability risk
- portability risk

Do not turn every shell command into a vulnerability. Explain context and likelihood.

## 8. Reusable lessons

Extract patterns another author could apply. Write each lesson as:

`Pattern -> why it works -> when to copy it -> caution`

## 9. Alternatives

Compare by user job, not by feature count. Include:

- direct competitors
- substitute workflows
- adjacent tools
- the option of doing nothing or using a general-purpose agent

Never invent market position, pricing, adoption, or capabilities.

## 10. Verdict

End with:

- best fit
- poor fit
- confidence level
- one sensible next action

Keep the verdict balanced. Avoid a single numeric score unless the user explicitly asks for scoring.
