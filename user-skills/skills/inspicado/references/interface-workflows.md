# Interface workflows

## Build a new interface

Start from the requested user task, target platform and framework. A habit tracker,
finance dashboard and education app may share a control without sharing a product flow.
If the brief lacks a critical requirement, ask for it while doing independent work.

Use `search_apps` for relevant products and `get_app` for their context. For a website,
use the website workflow below. Pick a small set of references that solve the same task;
expand only if they disagree in a way that changes the decision. Read stored periods and
editions before describing something as current or comparing business estimates.

Use `get_search_filters` to identify the applicable screen patterns or UI-element labels,
then `search_screens` with those filters and the app/platform scope. Search text is lexical:
short concrete labels such as "Continue" can help, but a common word across the full OCR
corpus is an expensive and noisy starting point.

Inspect selected images with `get_screen`. When the design depends on sequencing,
inspect the corresponding flow as well. Make a concise working specification: what the
user sees first, the main action, supporting content, state transitions and any unresolved
choice. Then implement in the existing codebase using the delivery loop.

A small table is often enough to retain evidence:

| Reference | Observed decision | Use in this product |
| --- | --- | --- |
| App/site name, edition, resource ID and canonical URL | A concrete visible detail | Proposed adaptation using the project's components |

Do not create a large research folder or download a reference library by default. Keep
source notes when the task needs a durable handoff; retain IDs and links alongside them.

## Improve an existing screen

Inspect the current UI, code and design tokens before searching. Name the actual friction:
for example, a primary action loses emphasis, a modal hides its exit, or loading shifts
content. If a screenshot alone is supplied, separate what it demonstrates from behavior
that still needs to be exercised.

Target research at that problem. Inspect alternatives from more than one product when
it helps resolve a choice. Keep the incumbent brand, framework and unrelated behavior.
Apply the smallest coherent change through the existing shared component when the
problem recurs. Test the actual arrival, interaction and exit path, not just a cropped
successful state. A request to improve a button is not permission for a page redesign.

## Flows and components

For journeys, use `search_flows` or the app's recorded flow references. Fetch `get_flow`
with the returned IDs. Follow detail pagination, preserve step order and keep editions
separate. Inspect the actual screens for the transitions being discussed. Read all relevant
steps when comparing whole journeys, including alternative/error branches if recorded.
If only a part is available, label the comparison partial.

Compare what each step asks, what it gives back, which choices are reversible and where
context carries forward. Recorded hotspots can support an action description. Still
captures do not establish transition timing, backend success or gesture behavior.

For components, discover the `element` vocabulary, then combine it with a pattern or app
scope in `search_screens`. Compare labels, placement, selected/focus/error states and
content density. Use the target project's measured tokens for implementation; any numeric
estimate derived from an image remains approximate.

Use `compare_resources` for 2–8 explicit reference IDs when a structured comparison helps.
Do not substitute comparison metadata for looking at the selected images.

## Websites

Use `search_sites` for product/domain context, `search_pages` for complete-page composition,
and `search_sections` for a focused section such as a hero, pricing table or footer.
Discover `style`, `section` and category labels instead of guessing unsupported taxonomies.

Read the chosen `get_site` results and inspect the selected capture via `get_resource`.
Use full-page context when discussing a section's relationship to neighboring content.
A capture is recorded evidence, not a live website or proof of mobile behavior. Do not
claim an interaction works until you test it in the target implementation.

Translate observations into the target project's content hierarchy, responsive layout,
components and assets. Keep the original brief's content, claims and brand. Verify at the
actual breakpoints, including a narrow phone width, with realistic content lengths.
