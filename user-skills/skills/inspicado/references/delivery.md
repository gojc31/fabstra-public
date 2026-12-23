# Implementation and verification

## Preserve the host product

Read the relevant project guidance and existing components first. Keep the requested
platform and framework. Reference research should improve the user's product rather than
replace its identity. Use existing typography, color roles, spacing, icon family and
corner/elevation tokens; adapt control semantics to the actual platform.

Reuse a shared component when the change is shared. Keep route-specific content and
layout outside generic primitives. Do not introduce a new package merely to imitate a
reference. If a library materially improves the requested work, check its current platform
support and weigh bundle/runtime cost against a small implementation.

Data and interaction decisions are part of the result. Preserve useful content during
background refreshes, reserve media dimensions, and provide immediate feedback for an
interaction. Optimistic updates need a safe reconciliation/error path; payments and
irreversible actions must not claim success before confirmation. Respect the project's
existing data/cache architecture instead of imposing a particular state library.

## Verify what changed

Choose checks proportional to the task. For a small alignment fix, inspect the rendered
control and relevant breakpoint; do not turn it into a full platform audit. For a changed
journey, exercise the complete affected path, including cancellation and back navigation.

For web interfaces, check relevant desktop/phone widths, long content, focus/keyboard,
reduced motion and supported themes. For native interfaces, use the project's simulator
or device workflow and check relevant safe areas, text sizing, keyboard and system back
behavior. Do not claim a physical-device test from a resized browser window.

When motion changes, use the actual interaction, including interrupted/rapid input when
relevant. A recording can help inspect transitions, but measured frame rate and layout
shift require actual measurements. Do not manufacture a performance claim from a smooth
screenshot or an unmeasured development build.

Use existing focused lint/types/tests where they apply. Test behavior and meaningful
regressions; avoid implementation-mirroring tests for reversible cosmetic changes.
Fix observed issues within the authorized scope, then recheck the changed path.

## Hand off the result

Lead with what changed or what the evidence shows. Link the decisive Inspicado references
and relevant implementation files. State which states/platforms were tested and any
material gap. Distinguish local changes, commits, pushes and deployed releases. Publishing,
account actions or infrastructure changes need their own authorization; research access
does not provide it.
