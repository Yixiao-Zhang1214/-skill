# Product Manual Visual Guide

The report is a compact product manual, not a marketing page or dashboard.

## Design read

Design for a curious nontechnical reader. The page should feel calm, precise, and inviting. Use native HTML, CSS, and small progressive-enhancement JavaScript.

Default dials:

- design variance: 4 of 10
- motion intensity: 2 of 10
- visual density: 8 of 10

## Visual language

- On desktop, use one readable content column with a sticky, collapsible left-side chapter list.
- On small screens, move the chapter list above the content and make it horizontally scrollable.
- Use a warm light-gray canvas with pure white content surfaces.
- Use near-black and warm gray for links, active navigation, step lines, borders, and selected states.
- Render matching trigger examples with a soft warm-gray fill and a stronger neutral outline. Keep non-trigger examples white.
- Prefer PingFang SC and PingFang TC for Chinese, with native system fallbacks.
- Keep the report title at 30px or below and chapter titles at 22px or below.
- Use one restrained radius system.
- Prefer whitespace, typography, and hairlines over containers.
- Use system fonts only.
- Use one fixed light theme so the report has the same appearance on every device.
- Avoid gradients, glass effects, decorative status dots, fake screenshots, and generic three-card rows.
- Do not use em dash or en dash characters in visible copy.

## Chapter rhythm

The default understand mode uses six compact chapters:

- meet it: three independent input, action, and output surfaces connected in order
- when it steps in: selectable trigger examples
- one concrete task: selectable grouped stages
- what it contains: the real file tree and one explanation panel
- what is worth learning: up to three plain-language transfer lessons
- before using it: up to three boundaries, with impact and action visible and reasoning disclosed on demand

The professional mode preserves the complete report:

Each chapter gets one dominant visual:

- summary: one or two natural sentences plus three plain-language facts for audience, input, and output
- problem: equal-height before and after contrast
- triggers: adaptive one or two-column user utterances with reasons
- workflow: numbered vertical journey with per-step details collapsed
- composition: file groups collapsed by default
- dependencies: required, optional, authorization, and installation states
- strengths: annotated design choices
- limitations: risk and uncertainty map
- lessons: copyable patterns
- alternatives: horizontal comparison rail or compact table
- conclusion: best fit, poor fit, next action

The mode switch sits in the header. Without a mode hash, open understand mode. Each mode has its own chapter anchors and directory items.

Do not repeat the same layout family for consecutive chapters.

## Interaction rules

- Essential content must exist in the HTML before JavaScript runs.
- Use buttons only for real state changes and links for navigation.
- Preserve visible keyboard focus.
- Make hit targets at least 40 by 40 CSS pixels where practical.
- Use `details` for evidence disclosure.
- Use `details` for professional workflow details and component groups.
- Use `IntersectionObserver`, not scroll event listeners.
- Trigger examples may be selectable when the selection reveals the decision and reason.
- The task story and file tree may be selectable when they reveal one focused explanation.
- Remember the desktop navigation state when local storage is available.
- Store only navigation collapse state. Express report mode in the URL hash.
- Use low-shadow, one-pixel hover lift only on bounded content surfaces.
- Never add a new outer border or inset accent line on hover.
- Motion must communicate focus or state change.
- Respect `prefers-reduced-motion`.

## Responsive rules

- At 320px, collapse diagrams into readable vertical sequences.
- At 320px, render the structure as inline native disclosures instead of a two-column tree.
- At 768px, reduce the tree width and keep the explanation panel readable.
- At 1024px and wider, use a tree plus explanation panel.
- Never require horizontal page scrolling.
- Allow comparison rails to scroll within their own region.
- Keep body lines near 65 characters.
- Use `clamp()` for type and spacing.
- At 1280 by 720, the first screen should show the title, summary facts, and the start of the next chapter.

## Copy rules

- Use short chapter titles in the report language.
- Start with the conclusion.
- Keep body paragraphs short.
- Explain technical names next to the first use.
- Label inference and missing evidence where the claim appears.
- Do not repeat the same conclusion in multiple chapters.

## Preflight

- One neutral black-gray accent across the page.
- No external runtime resources.
- No hidden essential content.
- No duplicate IDs or broken anchors.
- Understand and professional anchors use separate prefixes.
- No em dash or en dash in visible copy.
- The fixed light theme uses the declared warm-gray and white tokens.
- Keyboard focus visible.
- Reduced motion supported.
- Print output remains coherent.
