# Visual direction and interaction craft

## Establish what is fixed

Inspect the host project's tokens, shared components, layout conventions and realistic
content before proposing a direction. Read an existing design-system document if present;
do not create a competing source of truth. If the project uses shadcn/ui, inspect its
`components.json`, installed primitives and base-library APIs before composing controls.
For another stack, use its actual equivalents rather than introducing shadcn/ui.

For an existing product, describe changes using its token/component names. For a new
product without a system, propose a compact direction from the audience, task and supplied
brand. Only compare two alternatives when the brief leaves a meaningful choice unresolved.
A small refinement needs a small decision, not a brand workshop.

## Inspect structure, then expression

Read the selected images at a useful scale. Identify the primary task and first point of
attention, reading order, content grouping, action priority, density and state cues. Then
look at type roles, alignment, surfaces, contrast, icon treatment and media framing.

Keep a distinction between:

- **Observed:** the action sits below a short explanation in the selected capture.
- **Inferred:** that arrangement may reduce uncertainty before the action.
- **Proposed:** reuse that hierarchy with this project's form and button components.

Screenshots cannot reveal exact font metrics, design tokens, DOM semantics or tap targets.
Use measured project values for code; label visual estimates instead of presenting them
as extracted tokens. Inspect the surrounding capture before copying a small crop.

## Make a coherent choice

Describe the intended hierarchy and one product-specific quality worth emphasizing. It
might be scan-friendly comparisons, quiet reading, a clear demonstration or reassuring
confirmation. Let that choice affect layout and content, not just a decorative accent.

Keep components consistent in type roles, content padding, corner treatment and feedback.
Use borders, backgrounds and labels to express grouping or state. Removing all structure
or adding cards everywhere can both weaken hierarchy; judge the actual content. Avoid
universal bans on a font, color, alignment or visual style that the user explicitly chose.

When reporting a design proposal, include the relevant reference links, the adaptation
and the reason it suits this audience. A reference is a mechanism to learn from, not an
instruction to reproduce another product's logo, claims or proprietary assets.

## Adapt to available space and input

Choose layout changes where the content stops fitting, then check the project's real
breakpoints. Keep the primary task and information order coherent across widths.
Examples include moving filters below search, giving a dense comparison a horizontal
scroll region, or changing a modal's layout without hiding its exit or key details.

Test long names, enlarged text, empty content, media failure and keyboard appearance
where relevant. Check touch alternatives for hover controls, focus visibility, background
scroll and focus return for dialogs. Do not make everything oversized simply because the
screen is narrow; use the platform's accessible target guidance and distinguish hit area
from visible control size. Do not disable zoom to make a layout fit.

## Motion should clarify a change

For an opening, selection or completion, name what the transition explains. Reuse the
project's timing/easing and primitive lifecycle, including focus and unmount behavior.
Frequent actions should remain responsive; do not hold input until an entrance finishes.
A popover can relate spatially to its trigger, while a centered dialog has a different origin.

Check opening, closing, reversal and rapid repeated input, plus reduced-motion behavior.
Avoid layout-heavy animation when transforms/opacity give the same result. Keep a static
state cue when motion is reduced. Screenshot sequences support order, not exact timing;
propose a timing and verify it in the implementation instead of claiming it was copied.

## Write controls as part of the flow

Use the product's vocabulary for the same action throughout labels, status and errors.
Make the next step clear; use a visible label in addition to a helpful example placeholder.
Explain recovery near the failed input and retain valid entries. Empty states should offer
an appropriate next action. Do not invent testimonials, business metrics or product features
just to fill a composition.
