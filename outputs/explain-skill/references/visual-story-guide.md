# Product Manual Visual Guide

The report is a compact product manual, not a marketing page or dashboard.

## Design read

Design for a curious nontechnical reader. The page should feel calm, precise, and inviting. Use native HTML, CSS, and small progressive-enhancement JavaScript.

Default dials:

- design variance: 4 of 10
- motion intensity: 4 of 10
- visual density: 8 of 10

## Visual language

- On desktop, use one readable content column with a sticky, collapsible left-side chapter list.
- On small screens, keep the chapter list conceptually on the left and reveal it as an off-canvas drawer.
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

Each chapter gets one dominant visual:

- summary: one or two natural sentences plus three plain-language facts for audience, input, and output
- invocation: one compact phrase card with current-host compatibility, evidence, and optional collapsed subskill relationships
- first use: a current-environment compatibility conclusion, a compact setup board, and author installation details on demand
- triggers: a semantic comparison table with one example per row
- problem: equal-height before and after contrast
- workflow: one evidence-backed everyday scene when a standard scene fits naturally; otherwise numbered rows with the explanation on the left and one concrete example on the right
- composition: file groups collapsed by default
- dependencies: required, optional, authorization, and installation states
- design review: one three-category workbench for strengths, risks, and reusable patterns
- alternatives: horizontal comparison rail or compact table
- conclusion: best fit, poor fit, next action

Do not repeat the same layout family for consecutive chapters.

## Scene explanations

Use at most one scene per report. A scene is a translation of the main working relationship, not an illustration added for decoration.

Allowed scenes:

- collaboration: a group chat
- sequential processing: a production line
- review cycles: an editorial desk
- retrieval with citations: an evidence wall
- progressive input collection: an interview
- monitoring with triggers: a control room

Do not render a condition-routing scene. If no allowed scene fits naturally, keep the existing workflow preview.

Every scene:

- starts with a provenance label
- uses real roles, actions, artifacts, sources, and boundaries from the evidence
- shows one main relationship instead of every workflow detail
- keeps the full workflow in a native disclosure below the scene
- uses plain role and action names in the visible reading path
- leaves plain role names and ordinary actions unmarked by default
- exposes an exact technical name through the accessible term component only when the actor or event explicitly opts in
- uses one muted accent color at most
- remains readable without JavaScript

Never shrink text, invent participants, or turn ordinary files and functions into people.

For `guided_interview`, render each exchange as a conversation:

- put the Skill or agent prompt in a short, left-aligned bubble
- put the collected answer or result in a wider, right-aligned bubble
- let both bubbles size to their content instead of filling the row
- keep the DOM order as prompt then result
- label the result with a plain phrase such as `This step gets`, not the abstract label `output`
- reveal prompt, result, and the matching collected record in that order when the scene first enters the viewport
- play automatically only once and provide one small replay button
- never loop, type out text, or remove static content from the HTML

## Interaction rules

- Essential content must exist in the HTML before JavaScript runs.
- Use buttons only for real state changes and links for navigation.
- Hide invocation copy buttons until JavaScript is available; keep every phrase as selectable static text.
- Announce copy success or failure without opening a dialog.
- Preserve visible keyboard focus.
- Make hit targets at least 40 by 40 CSS pixels where practical.
- Use `details` for evidence disclosure.
- Use `details` for workflow details and component groups.
- Use `IntersectionObserver`, not scroll event listeners.
- Remember the desktop navigation state when local storage is available.
- Store only navigation collapse state.
- On small screens, open the chapter list from the left over the full-width report.
- Blur and dim the report while the small-screen directory is open.
- Close the directory after chapter selection, backdrop click, close-button activation, or `Escape`.
- Keep keyboard focus inside an open directory and return focus to its launcher after closing.
- Do not turn the small-screen directory into a horizontal chip rail.
- Map legacy `u-*` hashes to the corresponding current chapter.
- Use low-shadow, one-pixel hover lift only on bounded content surfaces.
- Never add a new outer border or inset accent line on hover.
- Every explainable term uses one dashed underline, one top-level Tooltip portal, and the same neutral styling.
- The component supports both accurate-term-to-plain-explanation and plain-label-to-technical-name directions.
- Do not apply the plain-label-to-technical-name direction unless the scene data explicitly opts in.
- An explainable-term Tooltip must open on hover, keyboard focus, and touch.
- `Esc` and clicking outside close an open explainable-term Tooltip.
- Render the Tooltip at the document body level and keep it inside the viewport. Do not position it inside a clipped card or scene.
- Mark only the first useful occurrence of a glossary term in each chapter.
- Motion must communicate focus or state change.
- Respect `prefers-reduced-motion`.
- If reduced motion is requested, show every guided-interview message immediately and hide replay controls.

## Responsive rules

- At 320px, stack first-use setup cards and reflow trigger rows without page-level horizontal scrolling.
- Never require horizontal page scrolling.
- Allow comparison rails to scroll within their own region.
- Keep body lines near 65 characters.
- Use `clamp()` for type and spacing.
- At 1280 by 720, the first screen should show the title, summary facts, and the start of the invocation chapter.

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
- A scene is absent rather than forced when the evidence does not support one.
- No duplicate IDs or broken anchors.
- One chapter list matches one visible report.
- No em dash or en dash in visible copy.
- The fixed light theme uses the declared warm-gray and white tokens.
- Keyboard focus visible.
- Reduced motion supported.
- Print output remains coherent.
