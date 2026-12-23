# specs.md history

Moved word for word out of specs.md on 2026-12-04. Nothing here changes what a run does.

## Sources of the GPT-6.2 prompting rules

Sources, read 2026-11-18: "Prompting GPT-6.2 in Codex"
(https://learn.chatgpt.com/guides/prompting-gpt-6-2-astra; its techniques
apply to the whole GPT-6.2 family, Sol included) and "Using GPT-6.2"
(https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.2-astra).
These rules bind every spec this file sends to a GPT-6.2 seat (Sol, Astra):
Codex-side builds and the design-review and review templates; Lane B
briefs take rules a and g from here. Each rule is the guide's; the
"Applied" part is FabStra's.

## What was not adopted

The GPT-6 page's prompts (anti-slop phrase lists, approval-flow text) are not confirmed for GPT-6.2 and are not folded here.

## When to include the discovery blocks: the measurement

**When to include the `<context>`, `<review_scope>` and `<turn_budget>`
blocks:** when the build spans more than about two files, or the reviewer
would otherwise have to hunt for the callers itself. For a single-file
review with no callers, drop all three and send the plain spec - measured
2026-09-04 on the bench fixture (one 35-line module), the three blocks cost
1-6 extra tool calls and 114-205 s with nothing to discover, because
`review_scope` sends the reviewer looking for callers that do not exist.
The blocks pay for themselves only when there is discovery to skip.
