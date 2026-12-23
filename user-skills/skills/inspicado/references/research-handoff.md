# Durable research handoffs

Use a handoff when the user needs a reusable brief, comparison or implementation record.
For a tiny change, concise cited notes in the response are sufficient. Keep artifacts in
the user's requested workspace, not inside the installed skill, a global memory directory
or a private account destination that was never authorized.

## Minimum useful brief

Capture the user task and fixed constraints, meaningful search scopes, selected references,
observations, proposed adaptations and open questions. Retain `resourceId`, native ID,
kind, edition context when present and canonical URL. Record why each reference belongs.
Keep raw OCR/transcripts out unless needed, and never persist hidden personal information.

Record the evidence level for each reference:

- `image`: the selected prepared image was actually inspected.
- `playback`: the relevant video segment was actually played/inspected.
- `text`: available OCR, transcript or script was read; visuals remain unverified.
- `metadata`: discovery fields only; neither source media nor substantive text was inspected.

These labels are the researcher's attestations, not proof supplied by a formatter. Give
limitations such as unread flow pages, a missing transcript or a media-viewing limitation.
Do not upgrade evidence from metadata to image merely because the response contains a URL.

For each implementation decision, connect the source IDs to the proposed change and a
concrete verification step. Keep uncertainty visible so a later agent does not treat a
hypothesis as a product requirement. Revisit stale capture context when freshness matters.

## Optional Markdown formatter

The bundled helper validates a small JSON handoff and renders a Markdown brief without
network calls. It does not discover references, verify media or write to Inspicado accounts.
It refuses to overwrite an existing output. Requires Node.js 22 or newer.

```sh
node /path/to/inspicado/scripts/research-pack.mjs brief.json brief.md
```

Example shape (replace IDs and the canonical URL with actual returned values):

```json
{
  "task": "Clarify the first onboarding decision",
  "constraints": ["Keep the existing typography and components"],
  "references": [
    {
      "resourceId": "<returned resourceId>",
      "id": "<returned native id>",
      "kind": "screen",
      "name": "Selected onboarding screen",
      "url": "https://inspicado.com/reference/<appId>/<screenId>",
      "edition": "<recorded edition if present>",
      "evidence": "text",
      "observations": ["Available OCR contains one primary action label"],
      "adaptation": "Propose one clear next step using our existing button",
      "limitations": ["Prepared image not inspected yet"]
    }
  ],
  "decisions": [
    {
      "decision": "Make the next step explicit",
      "referenceIds": ["<returned resourceId>"],
      "verify": ["Inspect the image before finalizing layout", "Test Back and error recovery"]
    }
  ],
  "unresolved": ["Does the flow retain the user's earlier choice?"]
}
```

The helper rejects unresolved angle-bracket placeholders. Use a supplied record's exact
IDs and canonical Inspicado URL, not a fabricated example, when producing a real brief.
Optional `queries` entries preserve a search trail: each has `tool` (unprefixed tool name),
`arguments` (the actual argument object) and `outcome` (a brief result or recovery note).
They document calls already made; the helper does not execute or schema-check those calls.
Keep private user/project content out of public search terms and research artifacts.

Keep the original JSON beside the output when a machine-readable handoff is useful.
