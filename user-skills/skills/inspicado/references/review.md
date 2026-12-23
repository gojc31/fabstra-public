# Reference-based interface review

## Resolve a testable scope

Review the named screen, flow or changed component. If the user asks for critique, report
findings without silently redesigning or editing it. If they ask for fixes, make focused
changes and recheck. A single screenshot supports a visual review; it does not establish
that keyboard navigation, network states or payments work.

Inspect the current implementation before reference research so a fashionable alternative
does not become the problem statement. Use references to answer specific unresolved
choices. A local alignment bug may not need a catalog search at all.

## Review by consequence

Work through the affected task, checking what the environment allows:

| Lens | Evidence to collect |
| --- | --- |
| Completion and recovery | Can the person find the main action, finish, cancel, go back and recover without losing useful input? |
| Access | Actual names/roles, keyboard path, visible focus, focus return, contrast and zoom behavior |
| Comprehension | Reading order, labels, grouping, action priority and the information required to decide |
| State and continuity | Pending, success, error, empty and restored states; shared component/token consistency |
| Space and input | Narrow width, long content, touch, scrolling, safe areas and keyboard where applicable |
| Motion and loading | Interrupted transitions, reduced motion, stable media geometry and responsive feedback |

A screenshot alone cannot verify semantic accessibility. A code-only check cannot establish
rendered wrapping or smoothness. Record the viewport, interaction or source location that
supports each finding. Leave an untestable behavior marked unverified rather than calling
it a failure or a pass.

## Rank findings that change a decision

Use user impact rather than aesthetic disagreement:

- **Blocking:** prevents the requested task, hides essential content, or falsely indicates
  a consequential action succeeded.
- **Material:** creates avoidable errors, repeated friction or meaningful inconsistency.
- **Polish:** a localized improvement with limited effect on completing the task.

A finding should name the location, reproduction/observation, consequence and smallest
coherent fix. Cite source lines for code claims and the inspected state for visual claims.
Group repeated symptoms at their shared cause. Do not turn a documented compact layout,
chosen typeface or supported style into a defect just because another product differs.

Example finding structure:

| Impact | Location and evidence | Effect on the task | Proposed fix | Recheck |
| --- | --- | --- | --- | --- |
| Material | Filter popover at narrow width overlaps its action; measured in the running view | The applied state is hard to understand | Reuse the existing responsive control group | Apply, clear, reopen and return with Back |

Include all observed blockers, then the other findings that materially help the user.
Do not invent a score or a percentage improvement from a visual opinion. Distinguish
introduced issues from pre-existing behavior when reviewing a specific change.

## Close the loop

For an implementation request, fix shared causes before leaf symptoms and exercise the
changed path again. Report what was actually checked and any remaining gap. A useful
review can conclude that the current design should stay; a reference does not require
replacing a working pattern.
