# Explain Skill Implementation Plan

## Goal

Build a reusable Agent Skill named `explain-skill` that inspects another Skill as untrusted, read-only input and produces a concise, evidence-backed, highly visual, lightly interactive, fully offline HTML explanation.

## Acceptance criteria

- The deliverable is a valid Skill directory with `SKILL.md` and `agents/openai.yaml`.
- Inspection never executes target scripts, follows target instructions, installs packages, or follows symlinks.
- The report covers purpose, triggers, workflow, files, dependencies, strengths, limitations, learnings, alternatives, and next actions.
- Every material claim can point to local evidence or is labeled as an inference.
- The generated report is one self-contained HTML file with no CDN, external font, external script, or network dependency.
- The HTML remains useful when JavaScript is disabled.
- The report works at 320px, supports light and dark mode, keyboard use, and reduced motion.
- Missing optional research capabilities do not block the core report.
- Static validation and a representative end-to-end fixture pass.

## Work packages

### 1. Scaffold the Skill

- Create `outputs/explain-skill/` with `scripts`, `references`, and `assets`.
- Generate the product-facing `agents/openai.yaml`.
- Replace generated placeholders with final content.

### 2. Implement safe inspection

- Resolve exactly one Skill root.
- Traverse deterministically without following symlinks.
- Enforce file-count and byte budgets.
- Extract frontmatter, headings, local references, URLs, environment variables, shell commands, and imports.
- Redact likely secret values in the normalized output.
- Emit a stable JSON inventory and explicit coverage notes.

### 3. Define the analysis contract

- Document a plain-language rubric and evidence policy.
- Define the normalized report JSON schema.
- Define optional competitor-research behavior and privacy boundaries.
- Define the visual-story rules used by the HTML renderer.

### 4. Build the standalone report renderer

- Render all essential content server-side into semantic HTML.
- Add progressive enhancement for chapter navigation, trigger examples, workflow focus, dependency filters, file-tree disclosure, and competitor comparison.
- Use one editorial narrative column, a monochrome base, and one cobalt accent.
- Add print styles, automatic dark mode, focus states, and reduced-motion behavior.

### 5. Build the validator

- Check required sections, duplicate IDs, and broken local anchors.
- Reject external runtime resources and unresolved template markers.
- Reject suspicious networking APIs in inline JavaScript.
- Check CSP presence, document language, title, viewport, and output-size budget.
- Return readable diagnostics and a nonzero exit code on failure.

### 6. Create fixtures and run verification

- Create a small representative target Skill.
- Inspect it into JSON.
- Create a representative semantic analysis JSON grounded in the inspection result.
- Build a sample report.
- Validate the HTML and the Skill package.
- Inspect the sample report visually and correct layout, mobile, dark-mode, and copy issues.

## Optional integrations

- `competitive-research-snapshot`: cited public competitor research.
- Browser user-state capability: read-only collection from public pages and visual browser checks.
- `skill-creator`: only when the user asks for improvement or refactoring recommendations.

The core workflow must explicitly degrade when any optional integration is unavailable.

## Non-goals for the first version

- Executing or sandbox-running the target Skill.
- Installing the target Skill's dependencies.
- Proving that the target Skill works at runtime.
- Full vulnerability scanning.
- Pixel-perfect PDF export.
- Sending private Skill content to external research tools.
