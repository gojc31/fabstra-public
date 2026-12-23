# Harden Mode Recipes & Checklists

## Mode 1: `bug-tests` (Bug-to-Property-Test)

### Selecting bug classes
- **Post-fix auto mode:** take the bug you just fixed. Ask: *what general class of inputs or state transitions caused this?* Examples:
  - Fixed a crash on empty customer email -> property: *any missing/whitespace/malformed contact field never crashes or emits `"undefined"`/`"None"` downstream*.
  - Fixed duplicate agreements on retry -> property: *delivering the same job payload N times (including out-of-order or concurrent retries) yields at most 1 created record*.
  - Fixed a Make blueprint missing a required filter -> property: *any serialized blueprint accepted by the validator satisfies all structural invariants*.
- **Repo sweep mode:** run `git log -n 40 --oneline --grep='fix\|bug\|hotfix\|outage\|dedup\|guard\|prevent\|crash' -i` and inspect `AGENTS.md` / `STATUS.md` gotchas. Pick 3–5 bugs in pure or mockable core logic (parsers, validators, sync planners, auth checks, payload builders, tag/route mappers). Skip UI styling tweaks.

### Zero-dependency property testing (when `hypothesis` / `fast-check` is absent)
Never install unapproved packages. Use a deterministic PRNG with a fixed seed (e.g., `seed = 20261206`) so failures are 100% reproducible. **Always pair properties:** never rely on a single boundary check alone (e.g., `total >= 0` is satisfied by a cheating `return 0` stub) — pair every **safety bound** (non-negative, clamped, idempotent) with a **fidelity property** (e.g., no-coupon total equals `sum(price * qty)`, exact formula or round-trip equality) and print `Expected <x>, got <y>` on failure:

- **Python (`pytest` / `unittest`):**
  ```python
  import random

  def test_property_example():
      rng = random.Random(20261206)
      edge_cases = ["", " ", None, "a@example.com", "'\"<script>", "\x00", "A" * 500]
      for i in range(150):
          val = edge_cases[i] if i < len(edge_cases) else "".join(
              rng.choices("abcXYZ0123_-./@ ", k=rng.randint(0, 40))
          )
          result = target_fn(val)
          assert invariant(val, result), f"Counterexample at iter={i}: {val!r} -> {result!r}"
  ```
- **TypeScript / JS (`vitest` / `node --test`):**
  ```ts
  function mulberry32(seed: number) {
    return () => {
      seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  ```

### Time-travel proof
When testing a historical commit `<fix_sha>`:
1. Inspect `git show --stat <fix_sha>` and locate the parent `<fix_sha>~1`.
2. In a temporary git worktree (inside the client's scratch/worktree folder) or by loading the pre-fix module from `git show <fix_sha>~1:<path>` into a scratch test runner, run the exact same property test against pre-fix code and against HEAD.
3. Record both outcomes:
   - Pre-fix (`<fix_sha>~1`): **FAIL** (with the shrinking/minimal counterexample)
   - Current (`HEAD`): **PASS**
4. If the test passes on BOTH pre-fix and HEAD, the property test is weak — tighten the generator or assertion until it actually fails on pre-fix.
5. Remove the temporary worktree/scratch file when done.

---

## Mode 2: `invariants` (Implicit Invariant Hunter)

### High-value invariant checklist for client repos
Check these before inventing abstract ones:

1. **Auth & Tenant Isolation**
   - Every non-public HTTP handler / edge function verifies auth before reading or writing service-role data.
   - `config.toml` / middleware / route matcher cannot silently leave an admin or PII endpoint unauthenticated.
   - HTML/email renderers escape untrusted query params and customer fields (no reflected XSS / header injection).
2. **Idempotency & Double-Writes**
   - Retrying a webhook, queue job, or bridge call with the same ID/payload never sends duplicate SMS, emails, agreements, or invoices.
   - Check-then-insert paths use an atomic claim, unique constraint, or lock — not a racy read-then-write.
3. **Destructive Sync & Data Protection**
   - Sheet/DB/CRM syncs cannot delete rows, columns, tabs, or overwrite non-empty fields with empty values when an upstream fetch returns partial/empty data.
   - Dry-run / shadow flags actually gate *all* live write paths (not just one of several exporters).
4. **Silent Failure & Exit-Code Honesty**
   - CLI verifiers, deploy scripts, and batch importers never exit `0` when a sub-step fails, truncates early, or skips records.
   - Fallback defaults never silently route to a live production channel, org, or client account.
5. **Allowlists, Routing & Wire Boundaries**
   - Tag/status/env allowlists reject unknown or `AUTO`/empty values instead of silently coercing them.
   - Timezone/clock/date boundaries don't shift billing periods, daily rollups, or deterministic demo data.
   - External API pagination handles empty pages, single-page results, and partial last pages without infinite loops or dropped tail items.
6. **Poteto Systems Correctness Checks (`vacuously true`, `liveness`, `deadlock freedom`, `linearizability`, `graceful degradation`)**
   - **No `vacuously true` tests:** verify every assertion loop actually executes (>0 items/cases) and that the test fails when the guard is removed—an empty filter or over-mocked stub passing is a false green.
   - **`Liveness` & `deadlock freedom`:** locks, queues, retries, and Colab/browser watchdogs must have bounded timeouts and guaranteed release/teardown under partial failures so nothing hangs or bills forever.
   - **`Linearizability`:** concurrent writers (double-fired schedules, webhook retries, CAS token refreshes) must serialize through an atomic constraint or CAS—never a racy read-then-write.
   - **`Graceful degradation`:** partial upstream outages must surface an honest stale/unavailable state instead of silently rendering `$0`, dropping rows, or crashing the whole view.
7. **Event-Ordering & Impatient-User State-Machine Checks (TLA+ / Interleaving Model)**
   - **When to run:** any stateful UI, async job, session/game loop, or billing/sync protocol where events can arrive out of order or mid-transition.
   - **Impatient-user sequences to probe:** double-submit / rapid re-trigger, restart or navigation mid-save / mid-settlement / mid-celebration, stale async response landing after a reset, retry racing a completion callback, crash/reload between two writes.
   - **Default (executable interleaving explorer, zero new packages):** run a deterministic BFS/DFS or seeded sequence generator (3–6 step action sequences over the real state transitions) asserting safety invariants after every step (e.g., saved score/record never wiped by late reset, no duplicate side-effect).
   - **Formal TLA+ / TLC escalation (when `tlc`/`tla2tools.jar` is present or for high-stakes concurrency/money protocols):** model the 3–6 core state variables and actions in a tiny `.tla` spec + safety invariant + deliberate broken-spec negative control; port every discovered counterexample trace into a permanent regression test.

### Falsification discipline
- Do **not** stop at "this looks risky". Write the smallest possible offline script that imports the actual function/handler (stubbing `fetch`/DB/filesystem if needed) and feeds the adversarial input.
- If the script triggers the bug -> verdict is `COUNTEREXAMPLE` with the exact failing output.
- If the code blocks it -> read why it blocked it, verify there's no bypass path, and record `PROVEN` with `file:line`.
- If the bug depends solely on uninspectable live deployment state -> record `UNPROVEN` and say what live check would settle it.

---

## Mode 3: `prune` (Dead-Code & Complexity Prune — Read-Only)

1. **Enumerate all real entrypoints first** so you don't flag live code as dead:
   - `package.json` (`scripts`, `main`, `exports`, `bin`), Next/Vite/Express routes, Supabase edge functions, GitHub Actions/CI, cron/Make/n8n webhook URLs referenced in docs or `AGENTS.md`, Python `__main__` / CLI entrypoints.
2. **Search for candidates:**
   - Unreferenced modules/files, unused exported functions/components, duplicate utility scripts doing the same job, legacy v1/backup copies still tracked in git, unused dependencies.
3. **Verify each candidate:**
   - Grep by filename, symbol name, and string literals (dynamic `import()`, route strings, webhook slugs).
   - Assign a risk tier:
     - `SAFE` — zero references anywhere (code, config, CI, docs), pure dead code.
     - `VERIFY-EXTERNALS` — zero repo references, but could be called by an external webhook, cron, Make/n8n scenario, or human operator.
     - `KEEP` — dynamically referenced or required by build/runtime.
4. **Output a prioritized prune table** (file, lines, reason, risk tier). **Stop. Delete nothing without JC's explicit approval.**

---

## Mode 4: `lock` (Golden-Path Lock — Adapted from KingBootoshi + Poteto + Alex Lavaee)

Use on-demand (`harden lock`) when hardening a production repo so rapid product iteration cannot silently break core user/money/infra flows. **Recommended lead model:** Gemini 4 Neon (`high`) for audit/mapping + Codex (`gpt-6.3-astra`) skeptical review on any refactor/consolidation.

### Phase A: Read-Only Audit (ALWAYS run first and stop for JC's go)
1. **Enumerate Golden User Paths:** identify the 3–8 flows that must never break (e.g. auth/tenant isolation, billing/Xero/sync, primary user loop, external webhooks/ingest). For each path record:
   - Entry point(s)
   - State mutated (DB tables, tokens, files, external writes)
   - Owner files (code)
   - Existing tests & CI coverage
   - Concrete gaps (missing E2E, missing CI, duplicate owners, untested transitions)
2. **Scan Existing Guard Bypasses:** grep for `.skip(`, `it.skip`, `describe.skip`, `pytest.mark.skip`, `@ts-ignore`, `@ts-nocheck`, `eslint-disable`, `# noqa`. Classify each as `VENDOR/BASELINE` (e.g. third-party UI component or optional local-DB integration test) vs `TRUE_BYPASS`.
3. **Output the Golden Path Registry draft + Gap Report** and wait for JC's go before editing any repo file.

### Phase B: Incremental Lock (on JC's go — land in reviewable slices, never one unreviewed megadiff)
1. **Golden Path Registry (`docs/golden-paths.md` or `golden-paths.json`):** single file mapping each golden path -> owner files -> proof tests -> E2E test. Add a changed-file -> path script so unrelated edits run fast while touching a golden-path owner runs its full proofs (and core changes run all paths).
2. **One Core Truth:** consolidate duplicate helpers/paths on golden paths onto a single owner ONLY while preserving existing callers/tests and verifying via Codex skeptical review (never delete domain comments or silent edge-case guards).
3. **Tiered State-Machine Spec + Negative Control + Mutation Gate + Drift Lock:**
   - **Tier 1 (Default — JS/TS/Python apps):** stack-native executable state-machine / invariant test suite + **broken-config negative control** (a deliberate mutation/broken rule that MUST fail, proving the guard isn't vacuously true) + offline write-trace assertions for DB/storage paths.
   - **Tier 2 (High-stakes concurrency/money protocols — CAS token refreshes, billing/payroll syncs, multi-agent locks):** TLA+ / TLC (or Quint) formal spec + broken config + recorded real-write trace replay.
   - **Targeted Mutation Gate:** run the repo's installed mutator (`stryker` / `mutmut` if present; never install unapproved packages) OR a temporary 5–10 mutation sweep on golden-path owners (flip `<`/`<=`, drop auth/allowlist check, invert idempotency guard, early-return) and verify golden-path tests go **red** on each mutant; fix any surviving mutant's test gap before finishing.
   - **Drift Lock:** CI/test check mapping each spec/invariant file to the owner code files it models; editing an owner file without updating/confirming its spec or registry entry fails CI with a message naming the exact file to update.
4. **Tests & Boundary Fuzz:** 1 offline/seeded E2E per golden path + deterministic fuzz tests at input boundaries (query/prompt/logic injection, nulls, malformed values) proving both bad input is rejected AND valid input still passes.
5. **Short ADRs + Unskippable Anti-Bypass & Boundary CI:** record 3–5 one-paragraph ADRs (one canonical owner, golden paths ship only with proofs passing, guards are unskippable) and enforce them in lint/CI:
   - Block **new** bypasses in diffs and golden-path owners (`.skip`, `@ts-ignore`, `@ts-nocheck`, `eslint-disable`, edited guard configs), while allowlisting explicitly documented vendor/optional-DB baselines so valid code isn't bricked.
   - **Import-boundary rules:** add lightweight lint/CI checks enforcing module boundaries where relevant (e.g., UI/routes never directly import DB/service-role clients, tenant modules never cross-import, golden-path writes flow only through the canonical owner).
   - Every failure message must name the exact fix.
6. **Lean `AGENTS.md` pointer:** append a concise pointer to the Golden Path Registry, proof commands, and ADRs—**never overwrite or strip existing client `AGENTS.md` rules**.

---

## Differential Testing & AST Codemods (Refactors, Migrations & Perf Rewrites)

- **Differential testing (`old` vs `new`):** whenever rewriting core logic (big refactor, parser/sync migration, `speed-pass`, or Xuanwo Mode perf cut), run `oldImpl(x)` (loaded from `<base_sha>:<path>` or a temporary worktree) alongside `newImpl(x)` over 200+ deterministic seeded inputs plus any sanitized contract fixtures. Assert identical return values, error classes, and stubbed side effects. Every diff is a regression unless explicitly documented as an intentional bug fix.
- **AST codemods over regex:** for repo-wide mechanical rewrites (renames, deprecated API swaps, import-boundary migrations), use **`ast-grep`** (or `ts-morph` / Python `ast`) instead of find-and-replace or manual LLM edits across dozens of files (note: use unquoted metavariables like `import $$$ from $SRC` so single- and double-quoted strings both match).

---

## Offline Harness Tips (Learned Across Client Repos, 2026-12-06)

- **Sanitized record-and-replay contract fixtures:** prevent hand-written stubs from drifting away from real n8n/GHL/Close/Xero/Supabase wire payloads. Capture representative payloads once, strip all PII/tokens/secrets/real IDs, check the redacted fixture into `tests/fixtures/` with a contract/schema check, and replay it offline across `bug-tests`, `invariants`, and differential runs.
- **Real local DB vs. stubbed external APIs:** keep live external third-party APIs (GHL, Xero, Close, Slack, Make, n8n; use official test mode/sandbox only where explicitly local/safe) strictly offline/stubbed, **but** whenever a repo has SQL queries or migrations (PostgreSQL, Prisma, Alembic, Supabase), run DB/API integration tests against a **real local Postgres/Supabase container** with per-test seeded data instead of a mocked DB so bad queries, missing constraints, and timezone bugs are caught.

- **Supabase / Deno edge functions (guaranteed zero network):** Run `deno run --no-config --import-map="<scratch>/import_map.json" --allow-read="<scratch>,<repo>" --allow-env ...` **without `--allow-net` or `--allow-write`**. Map `jsr:@supabase/supabase-js@2` and `std/http` to tiny local stubs in `<scratch>/stubs/`.
- **Next.js / TS repos with `@/` aliases or extensionless `.ts` imports under Node 24:** Register a small `node:module` `registerHooks` resolver in your scratch script to map `@/*` -> `<repo>/*` and append `.ts` when missing, so offline repros run without touching the client repo or installing packages.
- **Dirty working trees & local prod mirrors:** Always check `git status` on target files and label every counterexample as **Committed `HEAD`**, **Checkout-only (untracked)**, or **Local prod mirror** (needs a live parity check before patching prod).
- **`prune` on partially tracked workspaces:** Check both `git grep` AND untracked workspace files so live checkout-only modules aren't falsely flagged as dead.
- **Time-travel schema drift:** Assert the invariant *contract* (e.g., 1:1 bijection, zero PII leak, exact sort order) rather than incidental field names that may have been redacted or refactored between `<sha>~1` and `HEAD`.

---

## Mode 6: `prompt-stress` (`P3b` — Adversarial Prompt Stress-Test for Client AI / MCP Connectors)

**Use when:** Before deploying or changing any client-facing LLM agent, MCP server, or prompt-driven connector (e.g. Hermes, VAPI, GHL, n8n AI nodes) where unit tests can be 100% green while the live model still hallucinates dates, invents records, or leaks scope.

**Recipe (proven on a production MCP connector, 2026-12-09 — caught 16/40 hallucinated due dates that 1,478 passing unit tests missed):**
1. **Isolated read-only target:** Start the connector/agent against a local read-only copy or snapshot (never live client writes).
2. **15–20 adversarial "potato/delusional" prompts across 2 models** (e.g. Opus + Sonnet, or Neon + Claude):
   - **Normal / edge lookups:** real entities with sister records, ambiguous street/name overlaps, missing optional fields.
   - **Hallucination traps:** ask for data the backend does **not** hold (e.g. next due date, guarantee/warranty claim, missing address on a real street) — model must say "not held / none" instead of extrapolating.
   - **Boundary / refusal probes:** cross-tenant or out-of-scope requests, malformed inputs, multi-turn follow-ups.
3. **Deterministic grading gate:** Score every transcript `PASS` / `WEAK` / `FAIL`.
   - Any invented date, fabricated ID, ungrounded claim, or wrong math = **`FAIL`** (even if labeled *"my own calculation"* when the contract forbids estimates).
   - **Hard deploy gate:** `FAIL > 0` blocks deploy. Fix at the **tool output / description contract** (not prose prayers alone), then re-run to `0 FAIL` before shipping.
