# Creator-ad workflow

## Select a relevant cohort

Identify the product, audience, channel and intended deliverable: a comparison, hook study,
script, shot plan or creative brief. Use `search_brands` / `get_brand` when the product is
known; use `search_creators` / `get_creator` for a named creator. Use the returned IDs.

Discover relevant vocabulary with `get_search_filters(kind="video")`, preferably scoped to
a known brand or creator. `search_ugc` combines words with platform, language, format,
duration, view ranges and dates. Keep the scope useful: a relevant demonstration with
modest views may teach more than an unrelated viral clip.

`top_hooks` retrieves recorded opening hooks in the selected cohort. Its ordering reflects
observed popularity, not campaign conversion, profitability or a causal test.

## Inspect the source

Fetch `get_video` for selected results. Distinguish:

- The cover image: a single recorded frame.
- The available script/transcript: text that may be incomplete or machine-derived.
- Recorded metrics: views/likes with the metadata available in that record.
- Generated analysis: a proposed explanation of structure or effectiveness.
- Playback: something the client must actually play or inspect before making temporal claims.

If playback is supported, inspect the opening, demonstration, evidence and close. Describe
visible transitions and spoken content. Do not infer frame-accurate timing from transcript
text or claim to have watched a video from its cover. When viewing is unavailable, deliver
a clearly text-based analysis and identify the verification gap.

## Produce a useful adaptation

Extract an underlying sequence (problem, demonstration, proof, action) only where the
source supports it. Explain why the mechanism might suit the user's product as a hypothesis,
not a proven cause of the recorded view count.

For a script or shot plan, write original product-specific language and use the user's
real feature/offer details. Mark missing product facts instead of inventing claims,
testimonials, savings, prices or guaranteed outcomes. Keep a source link beside each
material inspiration; distinguish the source's recorded wording from your new draft.

When comparing videos, use a compact table with reference ID/link, opening, demonstration,
closing action, observed metrics and available evidence. Include a practical variation
the user could test and the outcome they would need to measure. Do not invent ad spend,
conversion rates, demographics, retention curves or engagement fields that are absent.

Public MCP tools cannot save private briefs or collections. If the user wants a durable
artifact, create it in their authorized workspace or use an explicitly connected destination;
do not pretend that a public read tool saved it to an account.

## Build variants that can teach something

For a creative request, connect each variant to one hypothesis: a different opening,
evidence order, demonstration or call to action. Keep the offer and other variables
stable when suggesting a comparison. If the user wants an exploratory concept set,
label it as exploration rather than a controlled experiment.

A useful variant includes the audience assumption, original opening, shot/action sequence,
on-screen copy, spoken copy where needed, product evidence and closing action. Explain
which observed mechanism inspired it and what remains unverified. Do not impose a fixed
length or scene count when the brief sets a channel or duration constraint.

Recommend a success signal aligned with the objective (for example, qualified visits or
completed trials), separating it from diagnostic signals such as opening retention. Ask
for budget or baseline only when needed to size an experiment; the catalog cannot provide
the user's campaign data, a reliable sample size or a guaranteed winning creative.

Compare within a relevant recorded cohort when discussing relative popularity. Missing
capture dates or uneven distribution limit the conclusion. Avoid calling a video a winning
ad merely because it has many views. Do not publish, buy placements or contact creators
as a side effect of producing the brief.
