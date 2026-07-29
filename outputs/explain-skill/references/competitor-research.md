# Competitor Research

Competitor research explains available choices. It is not a feature-count contest.

## When to research

Research when:

- the user asks for competitors or alternatives
- the standard report needs a market context section
- the Skill belongs to a recognizable public category

Skip external research when:

- the Skill is private and cannot be described safely
- the category is too vague
- browsing or the research Skill is unavailable
- the user asks for local-only analysis

## Preferred workflow

1. Create a sanitized brief containing only the user job, public category, and generic capabilities.
2. Use `competitive-research-snapshot` when available.
3. Use browser user-state capability for read-only access to public or user-visible pages when necessary.
4. Prefer official documentation and repositories.
5. Record source labels, direct URLs, and retrieval dates.
6. Compare at most five meaningful alternatives.
7. Give every named direct competitor a safe HTTPS official page or repository link.

## Privacy boundary

Never send:

- private source code
- internal filenames that reveal confidential projects
- credentials or environment values
- proprietary prompts
- personal data

Convert private implementation details into a generic capability statement before research.

## Comparison dimensions

Choose only dimensions that affect the reader's decision:

- intended audience
- input and output
- evidence traceability
- visual explanation
- offline use
- customization
- required tools or accounts
- privacy boundary
- maintenance burden

## Degradation

If external research cannot be performed:

- label the section `No external research performed`
- include only obvious substitutes supported by local reasoning
- leave URLs blank
- state that public capabilities may have changed

Do not invent a dedicated competitor to make the section look complete.
