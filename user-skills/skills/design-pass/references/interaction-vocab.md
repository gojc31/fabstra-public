# Interaction Craft Vocabulary (On-Demand Reference)

Load **only** for interactive `SCREEN` / `COMPONENT` passes (menus, drag/resize/sliders, optimistic mutations, streaming lists, or AI/agentic UIs). Pick only the 2–4 concepts that directly improve the surface and state them as concrete requirements in the blueprint—never force all of them onto simple forms or static pages. Visual craft, typography, and base motion curves stay in [gates.md](gates.md).

## 1. Interaction Feel & Pointer Precision
- **Hover intent & coyote time:** Delay or use a safe-triangle corridor on hover-triggered submenus/popovers so moving diagonally to a child item never flickers or closes the menu; give edge-sensitive drags, dismisses, and hover bridges a brief (~100–250 ms) forgiving grace window (*coyote time*) so slightly imprecise input still succeeds.
- **Touch slop & hysteresis:** Require a small movement threshold (~4–8 px) before a press turns into a drag; use separate enter/exit thresholds at sticky or snap boundaries so elements never jitter.
- **Pointer capture & pointer cancel:** Capture pointers (`setPointerCapture`) during drags/sliders so controls keep tracking outside element bounds, and handle `pointercancel` cleanly (revert or commit safely—never leave stuck drag state).
- **Interruptible animations & velocity continuity:** Allow users to click, close, or reverse mid-transition; preserve gesture release velocity when handing off to a momentum spring (within gate 31).
- **Scroll snap:** Apply `scroll-snap-type` only where discrete snapping improves reading (carousels, horizontal step strips)—never trap normal vertical reading.

## 2. Perceived Speed & Continuity
- **Optimistic UI (with rollback):** Reflect low-risk mutations (toggles, likes, inline edits, reorders) immediately in local state and roll back cleanly with a clear inline error if the server rejects.
- **Progressive rendering:** Render shell + primary content first and stream secondary panes/rows incrementally instead of blocking the entire screen on one spinner.
- **Scroll anchoring & restoration:** Pin viewport scroll position when new items prepend above the fold (chat/feeds/logs), and restore scroll position when returning from a detail view.
- **Focus management:** Trap focus inside open modals/drawers, move focus into the dialog on open, and return focus to the exact trigger element on close.
- **Object constancy:** Keep spatial identity across filter, sort, or expand transitions so the user can track where an item moved instead of watching the screen teleport.
- **Graceful degradation:** When a secondary API, live feed, or asset fails or stalls, degrade that widget cleanly (honest stale timestamp, cached snapshot, or scoped retry) while keeping the rest of the screen usable.

## 3. Cognitive & Information Architecture Craft
- **Progressive disclosure:** Show the common 80% path by default and reveal advanced filters, JSON/raw views, or secondary settings on demand.
- **Information scent:** Give tabs, links, and nav items concrete cues (counts, status, specific nouns) so users know what is behind a click before committing.
- **Direct manipulation:** Let users act directly on the item (inline rename, drag-reorder, direct resize) where faster than opening a modal form.
- **Prevent mode errors & premature commitment:** Make active modes unmistakable (edit vs view, dry-run vs live) and prefer undoable/reversible actions (10s+ undo or draft state) over irreversible surprises.
- **Fitts's law & steering law:** Size high-frequency targets generously and keep nested menu travel paths short and forgiving.

## 4. AI & Agentic UI
- **Mixed-initiative interaction:** Let users pause, steer, or edit inputs mid-run rather than locking the UI until a multi-step agent finishes.
- **Adjustable autonomy:** Expose explicit control tiers where appropriate (preview/draft, approve-each-step, or auto-run) matching risk level.
- **Trust calibration:** Distinguish verified outputs/sources from estimates or assumptions; show exact scope, cost, or side effects before destructive or external writes.
