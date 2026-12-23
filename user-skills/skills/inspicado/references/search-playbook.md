# Search and reference selection

## Translate intent into indexed evidence

Write the question as a user task: "choose a subscription after a trial", not just
"premium UI". Split it into the content kind, platform, product context and observable
pattern. A visual mood can guide selection after inspection; it is not an OCR keyword.

| Question | Start with | Inspect next |
| --- | --- | --- |
| What should this screen prioritize? | `search_screens` with a discovered pattern and relevant app/category | `get_screen` |
| Where does this journey add friction? | `search_flows` scoped to the task and platform | `get_flow`, then relevant screens |
| How should a landing page be structured? | `search_sites`, then `search_pages` | `get_site`, `get_resource` |
| How do sites present this section? | `search_sections` with discovered section/style labels | Section plus neighboring page context |
| How do creators demonstrate this feature? | `search_brands`, then `search_ugc` / `top_hooks` | `get_video` and supported playback |

For an explicit product or link, resolve that reference first. For an open brief, start
with the same task and platform; widen to adjacent industries only when the interaction
transfers. A high-revenue app is not automatically the best layout reference.

## Recover from empty or poor matches

Distinguish no records, irrelevant records, missing evidence and tool failure:

1. Check the tool schema, native IDs, edition and discovered labels. An invalid filter
   is not evidence that the library lacks the pattern.
2. For zero results, shorten the lexical query or remove the least important filter.
   Change one constraint at a time so the effect is explainable. Keep essential scope
   such as a requested platform, brand or language unless clearly labeling an alternative.
3. For noisy results, narrow to a product, category, element or pattern. Search a short
   phrase from the UI instead of a long natural-language brief. Use `textMode` deliberately.
4. When captures exist but media cannot be inspected, retain useful metadata and state
   the visual gap. More text-only calls do not resolve a visual evidence problem.
5. After two purposeful reformulations without useful evidence, explain the gap and
   continue with a labeled local-design recommendation when useful. Do not keep paging
   unrelated references or turn off essential constraints silently.

A transport/tool error follows the retry rules in the main skill. It is not an empty
search. Never replace unavailable capabilities with invented endpoints or private data.

## Build a small, contrasting shortlist

Choose references for their contribution: one may clarify hierarchy, another progression,
and another recovery from error. Record why each was included. Comparing nearly identical
captures from one product rarely adds evidence; comparisons across editions are the exception.

Prefer a useful counterexample when it changes the decision. Explain the tradeoff rather
than counting how many products use a pattern. Similarity, popularity and effectiveness
are separate questions. An absent pattern in a small sample does not prove nobody uses it.

Retain the query, scope and canonical IDs for a durable handoff. Reuse already inspected
results during the same task; detail calls and repeated capability discovery have a cost.
Use summaries for discovery and full/inline media only for shortlisted references. Follow
pagination only while it answers an unresolved question; report partial coverage honestly.

## Compare at the same level

Keep task, edition, platform, date context and evidence level comparable. For flows, compare
what each step requires and preserves. For sections, compare the same content purpose.
For ads, separate a recorded opening from an actually watched demonstration.

A useful comparison ends with a decision: what to adopt, what to adapt, what to avoid in
this product, and what still needs testing. Counts and business estimates provide context;
they do not replace that reasoning.
