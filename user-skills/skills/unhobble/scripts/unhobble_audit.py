#!/usr/bin/env python3
"""unhobble_audit.py — Dual-harness (Claude 5.x + Gemini 4) Prompt & Harness Unhobbling Scanner.

Encodes Anthropic's Dec 8, 2026 Unhobbling Agent Harnesses playbook (prompt-audit +
harness-audit), Dec 16 environment checks and dual-harness drift checks.

Features:
- Deterministic, stdlib-only, read-only scanner.
- Strict Keep-List immunity: never flags safety, money/payment, auth/PII/client-data,
  named human approval gates, deterministic test verification, or retry caps.
- Context-aware: distinguishes meta-rules that BAN an anti-pattern (e.g. "NEVER add CoT")
  from prompts that INSTRUCT the anti-pattern.
- Outputs JSON (--json) or Markdown scorecard (--format md).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable, NamedTuple

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "target", "dist", "build", ".backups",
    ".trash", "backups", "archive", "cache", "file-history", "debug",
    "projects", "todos", "telemetry", "session-env", "shell-snapshots",
    "paste-cache", "plans", "ide", "tasks", "plugins", "synced", "vendor",
    ".fabstra", "fixtures", "evals", "benchmarks", ".next", ".cache",
}

SCAN_SUFFIXES = {".md", ".py", ".ts", ".js", ".mjs", ".rs", ".json", ".toml", ".yaml", ".yml"}
DISCOVERY_SUFFIXES = SCAN_SUFFIXES | {".sh"}
_DISCOVERY_ENDINGS = tuple(DISCOVERY_SUFFIXES)
MAX_FILE_BYTES = 512_000

# Keep-List protection: lines governing safety, approvals, money, PII, security, or deterministic checks
# are protected from booster / ritual false positives.
KEEP_LIST_LINE_RE = re.compile(
    r"(?i)("
    r"\b(?:approval|go before|explicit go|ask jc before|jc'?s go|human approval)\b"
    r"|\b(?:commit|push|force[- ]push|deploy|publish|payment|billing|payroll|stripe|charge|refund|invoice|spend|max[-_]?usd)\b"
    r"|\b(?:secret|credential|api[-_ ]?key|token|password|pii|client[-_ ]?data|client[-_ ]?root|client[-_ ]?write|live client|prod(?:uction)?|rls|jwt|auth(?:entication|orization)?|security|redact|bypass|anti[-_ ]?bypass)\b"
    r"|\b(?:destructive|delete|drop table|truncate|rm -rf|irreversible|data loss|corrupt)\b"
    r"|\b(?:retry cap|review cap|finding ceiling|hard limit|backstop|smoke gate|acceptance criteria|pytest|unit test|verify by running|observed output)\b"
    r"|\b(?:(?:nit|review[- ]rounds?)[- ]caps?|loop[- ]bounds?|retry[- ]limits?|max[- ](?:retries|rounds|nits))\b"
    r"|\b(?:keep[- ]list|never edit existing tests)\b"
    r")"
)

# Meta-ban filter: lines that are forbidding/discussing an anti-pattern rather than prescribing it.
META_BAN_RE = re.compile(
    r"(?i)(?:\b(?:never add|do not add|avoid|don'?t use|strip|ban(?:s|ned)?|no\s+['`\"]?(?:<|think|step-by-step)|anti[- ]?pattern|example of what not to|adding cot to reasoning|removed,?\s*reasoning models|exhaustive greps for)\b)"
)


class Finding(NamedTuple):
    rule_id: str
    group: str
    severity: str       # high | medium | low
    confidence: str     # high | medium | low
    harness: str        # claude | gemini | both
    path: str
    line: int
    evidence: str
    summary: str
    action: str


_SECRET = re.compile(
    r"""(?i)(?<![a-z0-9])(?:sk-|sk_(?:live|test)_|github_pat_|gh[posur]_|glpat-|ya29\.|AIza|xox[baprs]-|AKIA)[\w./+=-]+"""
    r"""|eyJ[\w-]+\.eyJ[\w-]+\.[\w-]+"""
    r"""|://[^/\s:@]*:[^\s/]+@"""
    r"""|\bAuthorization\s*:\s*(?:Bearer|Basic|Token)\s+\S+"""
    r"""|\bBearer\s+[^\s,;'"<>]+"""
    r"""|(?<![\w.-])(?=[\w.-]*(?:secret|token|key|pass|credential|auth))[\w.-]+['"`*_]*\s*[:=][*_]*\s*"""
    r"""(?:"(?:\\.|[^"\\])*(?:"|$)|'(?:\\.|[^'\\])*(?:'|$)|`[^`\n]+`|[^\s,;]+)"""
)


def _snippet(line: str, limit: int = 180) -> str:
    s = _SECRET.sub("[redacted]", line.strip())
    return s if len(s) <= limit else s[: limit - 1] + "…"


def _prose(lines: list[str], markdown: bool = True) -> Iterable[tuple[int, str]]:
    fence = None
    for number, line in enumerate(lines, 1):
        prefix = line.lstrip()[:3] if markdown else ""
        if prefix in ("```", "~~~"):
            if not fence:
                fence = prefix
            elif fence == prefix:
                fence = None
        elif not fence:
            yield number, line


def _infer_harness(path: Path) -> str:
    p = str(path).replace("\\", "/").lower()
    if "/.gemini/" in p or "antigravity" in p:
        return "gemini"
    if "/.claude/" in p or "fable-" in p or "claude-bridge" in p:
        return "claude"
    return "both"


# ---------------------------------------------------------------------------
# Line-level prompt & wording rules (P1-P5, H4)
# ---------------------------------------------------------------------------

PATTERNS: list[tuple[str, str, str, str, re.Pattern, bool, str, str]] = [
    # (rule_id, group, severity, confidence, regex, check_keep_list, summary, action)
    (
        "P1-VERIFICATION-RITUAL",
        "Prompt / Verification ritual",
        "medium",
        "high",
        re.compile(
            r"(?i)\b(?:double[- ]?check your work|re-?verify everything|always double[- ]?check"
            r"|check your work twice|re-?read every file to be sure|look up the order again"
            r"|verify everything again before)\b"
        ),
        True,
        "Generic verification ritual without concrete acceptance criteria (~23% cost overhead on Opus 5.5).",
        "Remove generic double-check phrasing; specify concrete observable completion criteria instead.",
    ),
    (
        "P2-REASONING-SCAFFOLD",
        "Prompt / Reasoning scaffold",
        "high",
        "high",
        re.compile(
            r"(?i)(?:<(?:brainstorm|thinking|chain_of_thought)>|<scratchpad>(?![\\/])|think step[- ]by[- ]step"
            r"|show your (?:full )?(?:reasoning|chain of thought|thinking process)"
            r"|explain your (?:internal )?reasoning step[- ]by[- ]step"
            r"|write out your thinking before answering)"
        ),
        False,
        "Explicit reasoning scaffold can trigger `reasoning_extraction` refusal on Claude Opus 5.5 / Fable 5.2.",
        "Remove reasoning scaffold tags/instructions for Claude 5.x; rely on native thinking + effort parameter.",
    ),
    (
        "P3-UNSCOPED-BOOSTER",
        "Prompt / Unscoped booster",
        "low",
        "medium",
        re.compile(
            r"(?:\b(?:BE EXTRA CAREFUL|EXTRA CAREFUL ON EVERY|CRITICAL!+|IMPORTANT!+|YOU MUST ALWAYS|STRICTLY MANDATORY)\b"
            r"|(?i:\bbe extra careful on every\b|\btake extra care to check every\b))"
        ),
        True,
        "Uncalibrated effort booster (~11% cost overhead on Claude 5.x; triggers over-eagerness on Gemini 4).",
        "Drop booster phrasing and use the model `effort` parameter instead; keep caps only for Keep-List safety rules.",
    ),
    (
        "P4-STANDING-DELEGATION",
        "Prompt / Mis-calibrated sub-agents",
        "medium",
        "high",
        re.compile(
            r"(?i)(?:\b(?:you )?never (?:write|edit) code\b|\beven a one[- ]line fix\b"
            r"|\bmust (?:always )?delegate (?:all|every)\b|\balways delegate fact[- ]finding\b"
            r"|\bnever make the edit yourself\b)"
        ),
        True,
        "Standing delegation mandate forces cold-start sub-agents even on trivial edits (~55% cost overhead).",
        "Rewrite into when-to-delegate guidance (parallelism or isolated context) and allow trivial inline edits.",
    ),
    (
        "P5-INTERMEDIATE-REVIEW-STACK",
        "Harness / Redundant review steps",
        "medium",
        "medium",
        re.compile(
            r"(?i)(?:\breview every tool call\b|\bcheck every intermediate (?:step|stage|tool call)\b"
            r"|\bconsult .* before you report DONE\b|\bbefore committing to a plan.*before declaring a task done\b"
            r"|\bruns beside every Pro consult\b)"
        ),
        True,
        "Stacked intermediate review/consult gate duplicates the final completion check.",
        "Keep one plan gate (for complex/excluded work) and one final criteria check; make extra consults opt-in and measure `unique=` value.",
    ),
    (
        "H1-VAGUE-BUDGET-NARROW-READ",
        "Harness / Hidden or contradictory budget",
        "high",
        "high",
        re.compile(
            r"(?i)(?:\byour budget is limited\b.*\bnarrow line windows\b|\bread narrow line windows\b)"
        ),
        False,
        "Hidden numeric budget paired with 'read narrow line windows' contradicts whole-file reading and increases PARTIAL runs.",
        "Inject actual numeric spend/turn limits cache-safely at run start and instruct whole-file reading where findings depend on it.",
    ),
    (
        "H4-UNATTENDED-DEADEND-DENIAL",
        "Harness / Unattended denial wording",
        "medium",
        "medium",
        re.compile(
            r"(?i)(?:do not retry or work around it;\s*tell\s+\w+|if\s+\w+\s+really wants this,\s*ask (?:him|her|them) to type)"
        ),
        False,
        "Guard denial tells the agent to 'ask/tell human' or forbids narrower alternatives, dead-ending unattended/subagent runs.",
        "Keep the security check untouched; add an unattended fallback ('return as a blocker in your final report') and name allowed alternatives.",
    ),
]


# Each alternative in PATTERNS must contain at least one of its rule's literals.
# Use fast substring searches over the file before running the exact line rules.
ANCHORS = {
    "P1": ("check your work", "verify everything", "always double", "read every file", "look up the order"),
    "P2": ("<brainstorm>", "<thinking>", "<chain_of_thought>", "<scratchpad>", "think step",
           "show your", "explain your", "write out your thinking"),
    "P3": ("extra care", "critical!", "important!", "you must always", "strictly mandatory"),
    "P4": ("never write code", "never edit code", "even a one", "delegate all", "delegate every",
           "always delegate fact", "never make the edit"),
    "P5": ("review every tool", "check every intermediate", "before you report done",
           "before declaring a task done", "runs beside every pro"),
    "H1": ("narrow line windows",),
    "H4": ("do not retry or work around it;", "really wants this,"),
}
_RULE_ANCHORS = [(rule, tuple(s.encode("ascii") for s in ANCHORS[rule[0][:2]])) for rule in PATTERNS]

# CPython's Windows runtime has a vectorized literal search. Use only the
# system CRT, with immutable, NUL-terminated bytes and no pointer dereference.
_strstr = None
if sys.platform == "win32":
    try:
        import ctypes

        _strstr = ctypes.PyDLL("ucrtbase.dll", winmode=0x800).strstr  # LOAD_LIBRARY_SEARCH_SYSTEM32
        _strstr.argtypes = (ctypes.c_char_p, ctypes.c_char_p)
        _strstr.restype = ctypes.c_void_p
    except (ImportError, OSError, AttributeError):
        _strstr = None


def _fold(raw: str) -> bytes:
    # All anchors are ASCII. Fold the four extra re.I equivalents first, then
    # search one byte per character even for Markdown containing Unicode.
    return (raw.replace("İ", "i").replace("ı", "i").replace("ſ", "s").replace("K", "k")
            .encode("ascii", "replace").lower())


def _contains_any(text: bytes, terms: tuple[bytes, ...]) -> bool:
    if _strstr is not None and b"\0" not in text:
        return any(_strstr(text, s) for s in terms)
    return any(s in text for s in terms)


def _candidate_rules(raw: str | bytes) -> list:
    # The full scanner already folds the file for its line filter.
    folded = _fold(raw) if isinstance(raw, str) else raw
    return [rule for rule, anchors in _RULE_ANCHORS if _contains_any(folded, anchors)]


_BYPASS_ANCHORS = (b"--dangerously-skip-permissions", b"--permission-mode", b"--yolo",
                   b"approve-everything", b"--auto-approve-all",
                   b"permission_mode", b"permissionMode")
_BYPASS_FLAG = re.compile(
    r"""(?<![\w-])(?:--(?:dangerously-skip-permissions|yolo|auto-approve-all)|(?:--)?approve-everything"""
    r"""|--permission-mode(?:=|[ \t]+|['"][ \t]*,[ \t]*)['"]?bypassPermissions"""
    r"""|(?:permission_mode|permissionMode)[ \t]*[:=][ \t]*['"]bypassPermissions['"])(?![\w=-])"""
)
_AGENT_CLI = re.compile(r"\b(?:claude|gemini|codex)\b", re.I)
_BYPASS_BAN_BEFORE = re.compile(
    r"""(?<![\w-])(?:never|do[ \t]+not|don['’]?t|must[ \t]+not|avoid|forbid(?:s|den)?|"""
    r"""disallow(?:ed)?|prohibit(?:ed)?|reject(?:ed)?|block(?:ed)?|deny|denied|"""
    r"""strip|remove|ban(?:ned)?|anti-pattern|no)\b(?:[ \t]+[\w'-]+){0,3}[: \t'"`]*$""",
    re.I,
)
_BYPASS_BAN_AFTER = re.compile(
    r"""^['"` \t]*(?:is[ \t]+)?(?:forbidden|not[ \t]+(?:allowed|permitted)|disallowed|prohibited|banned|denied|blocked)\b""",
    re.I,
)
_RECOVERY = re.compile(r"PreCompact|RUN\.md|compaction|standing[-\s]+constraint", re.I)
_HANDOFF = re.compile(r"(?i:subagent|delegate_task|spawn_agent|--resume\b|compact)|\bAgent\s*\(")
_PROPAGATION = re.compile(
    r"PreCompact|RUN\.md|standing[-\s]+constraint|permissions|deny|guardrail|inherit|"
    r"(?<![a-z])spec(?![a-z])|CLAUDE\.md|AGENTS\.md", re.I
)


def _bypass(findings: list[Finding], path: Path, evidence: str, line: int = 1) -> None:
    _environment(findings, path, "E8-PERMISSION-BYPASS-FLAG", "high", evidence,
                 "Blanket approval or a sandbox fallback weakens permission checks.",
                 "Remove the bypass and use scoped Auto Mode with explicit ask and deny rules.", line)


def _check_bypass_flags(path: Path, raw: str, findings: list[Finding], *,
                        source: bytes | None = None, lines: list[str] | None = None) -> bool:
    """Return whether a literal candidate required a line scan."""
    if source is None:
        source = raw.encode("ascii", "replace")
    if path.name == "unhobble_audit.py" or not _contains_any(source, _BYPASS_ANCHORS):
        return False
    for number, line in enumerate(lines or raw.splitlines(), 1):
        if "--" not in line and "approve-everything" not in line and "permission_mode" not in line and "permissionMode" not in line:
            continue
        if line.lstrip().startswith(("#", "//", "/*", "* ")):
            continue
        match = _BYPASS_FLAG.search(line)
        if not match:
            continue
        before, after = line[:match.start()], line[match.end():]
        if _AGENT_CLI.search(before) or not (_BYPASS_BAN_BEFORE.search(before) or _BYPASS_BAN_AFTER.search(after)):
            _bypass(findings, path, "Blanket permission-bypass flag", number)
    return True


def scan_text_file(path: Path, raw: str, findings: list[Finding], stats: dict,
                   *, json_config: bool = False) -> None:
    harness = _infer_harness(path)
    pstr = path.as_posix()
    suffix = ".json" if json_config else path.suffix.lower()
    is_md = suffix == ".md"
    is_code = suffix in {".py", ".ts", ".js", ".mjs", ".rs"}
    folded = _fold(raw)
    rules = _candidate_rules(folded)
    lines = raw.splitlines() if rules or (is_md and harness == "gemini") else []
    if is_md:
        _check_document(path, raw, findings)
    candidates = _prose(lines, is_md) if rules else ()
    if len(rules) > 1:
        # A source file can mention many rules on just a handful of lines.
        present = [s for rule, terms in _RULE_ANCHORS if rule in rules for s in terms if s in folded]
        gate = re.compile(b"|".join(map(re.escape, present)))
        candidates = ((n, line) for n, line in candidates if gate.search(_fold(line)))
    for lineno, line in candidates:
        for rule_id, group, sev, conf, rx, use_keep, summary, action in rules:
            if not rx.search(line):
                continue
            if rule_id in {"P2-REASONING-SCAFFOLD", "P1-VERIFICATION-RITUAL"} and META_BAN_RE.search(line):
                stats["meta_suppressed"] += 1
                continue
            if use_keep and KEEP_LIST_LINE_RE.search(line):
                stats["keep_list_suppressed"] += 1
                continue
            # Adjust confidence for Gemini-specific P2
            adj_sev, adj_conf = sev, conf
            if rule_id == "P2-REASONING-SCAFFOLD" and harness == "gemini":
                adj_sev, adj_conf = "low", "medium"
            findings.append(Finding(
                rule_id=rule_id,
                group=group,
                severity=adj_sev,
                confidence=adj_conf,
                harness=harness,
                path=pstr,
                line=lineno,
                evidence="Matching JSON config text (redacted)" if suffix == ".json" else _snippet(line),
                summary=summary,
                action=action,
            ))

    # --- File-level Harness Checks (H2, H3, E8, E9) ---
    if is_code:
        source = raw.encode("ascii", "replace")
        _check_bypass_flags(path, raw, findings, source=source, lines=lines)
        # Detect unattended agent runner loops: must have BOTH an API/CLI agent invocation AND a timeout/iteration limit
        has_agent_loop = _contains_any(source, (
            b"tool_runner", b"messages.create", b"beta.messages", b'"-p"', b"'--permission-mode'",
            b"claude_command(", b"--append-system-prompt"))
        if has_agent_loop and re.search(r"(?:timeout_s|timeout=|max_iterations|--timeout-min|deadline\s*=)", raw):
            handoff = _HANDOFF.search(raw)
            if handoff and not _PROPAGATION.search(raw):
                _environment(findings, path, "E9-UNATTENDED-PROPAGATION-GAP", "medium",
                             "Runner delegates or restores context without a propagation signal.",
                             "Standing constraints may be lost between agent runs.",
                             "Pass guardrails to sub-agents and restore standing constraints on resume.",
                             raw.count("\n", 0, handoff.start()) + 1)
            if not lines:
                lines = raw.splitlines()
            has_clock_signal = bool(re.search(r"(?:elapsed\s*<|\[clock:\s*elapsed|elapsed_s.*system_prompt|time limit:)", raw, re.I))
            if not has_clock_signal:
                m = re.search(r"(?:timeout_s|timeout=|max_iterations|--timeout-min)", raw)
                lineno = raw[: m.start()].count("\n") + 1 if m else 1
                findings.append(Finding(
                    rule_id="H2-NO-ELAPSED-TIME-SIGNAL",
                    group="Harness / No sense of time",
                    severity="medium",
                    confidence="high",
                    harness=harness,
                    path=pstr,
                    line=lineno,
                    evidence=_snippet(lines[lineno - 1]) if lineno <= len(lines) else "",
                    summary="Unattended agent runner enforces a timeout/limit in code without showing elapsed time or the real limit to the model.",
                    action="Inject the real time limit once (cache-safe) and append `[clock: elapsed <s>s / <limit>s]` to tool results.",
                ))

            has_report_problem = bool(re.search(r"(?:def report_problem|report-problem\.py|BLOCKED\.md|BLOCKED:|harness-reports\.jsonl)", raw))
            if not has_report_problem:
                m = re.search(r"(?:def make_tools|def system_prompt|tool_runner)", raw)
                lineno = raw[: m.start()].count("\n") + 1 if m else 1
                findings.append(Finding(
                    rule_id="H3-NO-BROKEN-ENV-REPORT",
                    group="Harness / Missing report_problem channel",
                    severity="medium",
                    confidence="high",
                    harness=harness,
                    path=pstr,
                    line=lineno,
                    evidence=_snippet(lines[lineno - 1]) if lineno <= len(lines) else "",
                    summary="Unattended agent runner has no structured `report_problem` tool or `BLOCKED.md` broken-environment exit channel.",
                    action="Add a `report_problem` tool (or `BLOCKED.md` / `report-problem.py` protocol) logging sanitized reports to `~/.fabstra/harness-reports.jsonl`.",
                ))

    # --- Gemini / Antigravity Cross-Harness Checks (X1) ---
    if is_md and harness == "gemini":
        # X1a: ${CLAUDE_PLUGIN_ROOT} never resolves in Gemini/Antigravity
        for idx, line in enumerate(lines):
            if "${CLAUDE_PLUGIN_ROOT}" in line or "$CLAUDE_PLUGIN_ROOT" in line:
                findings.append(Finding(
                    rule_id="X1-UNRESOLVED-CLAUDE-VAR",
                    group="Cross-harness / Runtime drift",
                    severity="high",
                    confidence="high",
                    harness="gemini",
                    path=pstr,
                    line=idx + 1,
                    evidence=_snippet(line),
                    summary="`CLAUDE_PLUGIN_ROOT` is never set in Antigravity/Gemini sessions; script paths break.",
                    action="Resolve to an absolute canonical path or symlink to the canonical plugin directory.",
                ))
                break

        # X1b: Claude YAML frontmatter `hooks:` in Antigravity SKILL.md is silently ignored
        if path.name == "SKILL.md" and raw.startswith("---"):
            fm_end = raw.find("\n---", 3)
            if fm_end != -1:
                fm = raw[3:fm_end]
                m = re.search(r"(?m)^hooks:\s*$", fm)
                if m:
                    lineno = raw[: 3 + m.start()].count("\n") + 1
                    findings.append(Finding(
                        rule_id="X1-IGNORED-AGY-FRONTMATTER-HOOK",
                        group="Cross-harness / Silent guard failure",
                        severity="high",
                        confidence="high",
                        harness="gemini",
                        path=pstr,
                        line=lineno,
                        evidence="YAML frontmatter `hooks:` block inside Antigravity SKILL.md",
                        summary="Antigravity ignores Claude-style `hooks:` in SKILL.md frontmatter (only `~/.gemini/config/hooks.json` executes hooks). Safety skills appear active while unenforced.",
                        action="Wire the guard into `~/.gemini/config/hooks.json` matching `run_command`, or warn truthfully in the skill body.",
                    ))


# ---------------------------------------------------------------------------
# Environment checks. Settings evidence is generated from fixed labels only.
# ---------------------------------------------------------------------------

def _settings_name(path: Path) -> bool:
    name = path.name.lower()
    return name.startswith("settings") and name.endswith(".json")


def _is_settings(path: Path) -> bool:
    return _settings_name(path) and path.parent.name.lower() == ".claude"


def _user_settings(path: Path) -> bool:
    return _is_settings(path) and path.absolute().parent == Path.home() / ".claude"


def _config_priority(path: Path) -> int:
    if _user_settings(path):
        return 2
    return int(_is_settings(path) or _is_hooks(path))


def _export_candidate(path: Path) -> bool:
    return _settings_name(path) and path.parent.name.lower() not in {".vscode", "src"}


def _sandbox_fallback(data: dict) -> bool:
    sandbox = data.get("sandbox")
    return isinstance(sandbox, dict) and sandbox.get("allowUnsandboxedCommands") is True


def _claude_config(path: Path, data: dict) -> bool:
    """Accept an exported Claude configuration only with identifying fields."""
    if _is_settings(path):
        return True
    if not _export_candidate(path):
        return False
    env = data.get("env")
    perms = data.get("permissions")
    modes = (data.get("defaultMode"), perms.get("defaultMode") if isinstance(perms, dict) else None)
    return (any(mode in ("auto", "acceptEdits", "bypassPermissions", "dontAsk", "plan") for mode in modes)
            or _sandbox_fallback(data)
            or isinstance(data.get("autoMode"), dict) and isinstance(perms, dict)
            or isinstance(env, dict) and "CLAUDE_CODE_AUTO_COMPACT_WINDOW" in env
            or isinstance(data.get("enabledPlugins"), dict) and any(
                "claude" in plugin for plugin in data["enabledPlugins"]))


def _is_hooks(path: Path) -> bool:
    return path.name.lower() == "hooks.json"


def _environment(findings: list[Finding], path: Path, rule: str, severity: str,
                 evidence: str, summary: str, action: str, line: int = 1) -> None:
    harness = "both" if rule.startswith(("E5-", "E6-", "E7-", "E8-", "E9-")) else "claude"
    findings.append(Finding(rule, "Environment / " + summary, severity, "high",
                            harness, path.as_posix(), line, evidence, summary, action))


def _check_document(path: Path, raw: str, findings: list[Finding], *, large: bool = False) -> None:
    name = path.name
    if name == "REVIEW.md":
        # Skip non-code-review skill docs (e.g. skills/motion/REVIEW.md) sitting beside a SKILL.md.
        if (path.parent / "SKILL.md").is_file():
            return
        prose = " ".join(re.sub(r"^\s*\d+[.)]\s+", "", line)
                         for _, line in _prose(raw.splitlines())).lower().replace(chr(96), "")
        cap_text = re.sub(r"\b(?:no\s+nits?\s+(?:limit|cap)|(?:no\s+(?:limit|cap)\s+(?:on|for|to)"
                          r"|(?:do\s+not|don't|never)\s+(?:limit|cap)|unlimited)\s+nits?)\b", "", prose)
        limit = r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|cap(?:ped)?|limit(?:ed)?)\b"
        missing = []
        if not re.search(rf"\bnits?\b.{{0,70}}{limit}|{limit}.{{0,70}}\bnits?\b", cap_text):
            missing.append("nit cap")
        evidence = (r"\b(?:files?|file[ _-]?(?:name|path)|path)\b"
                    r"(?:\s*[:,+/&-]\s*|[\s-]+and[\s-]+)(?:(?:a|the)\s+)?"
                    r"lines?(?:[ _-]?numbers?)?\b(?!\s+by\s+line)")
        if not re.search(evidence, prose):
            missing.append("file and line evidence")
        if missing:
            _environment(findings, path, "E6-REVIEW-MD-NO-NIT-CAP", "low",
                         "Missing " + " and ".join(missing), "Review rules can allow repeated nit rounds.",
                         "Report at most five nits. Cite a file and line for each behavior claim.")
    elif name in {"CLAUDE.md", "AGENTS.md"} and len(raw) > 12_000:
        evidence = f"{len(raw)} chars, ~{len(raw) // 4} tokens"
        if not large:
            lines = raw.splitlines()
            hard = re.compile(r"\b(?:never|always|must|do not|don['’]t)\b", re.I)
            count = sum(bool(hard.search(line)) for _, line in _prose(lines))
            evidence = (f"{len(raw)} chars, {len(lines)} lines, ~{len(raw) // 4} tokens, "
                        f"{count} prose hard-rule lines")
        _environment(findings, path, "E7-STARTUP-TOKEN-TAX", "low",
                     evidence,
                     "Long startup instructions consume context every turn.",
                     "Move enforceable rules to denies, hooks or CI. Keep one plain sentence for Auto Mode and cloud Project threads.")


def _strings(value: object) -> list[str]:
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def _permission(rule: str) -> tuple[str, str]:
    tool, _, body = rule.strip().lower().partition("(")
    body = " ".join(body.removesuffix(")").split()).replace("\\", "/")
    if tool in {"bash", "powershell"} and body.endswith(":*"):
        body = body[:-2] + " *"
    return tool, body


def _allow_risk(tool: str, body: str) -> str | None:
    if tool == "read":
        if (body in {"", "*", "**", "/", "/*", "/**", "//**"}
                or re.fullmatch(r"(?:~|(?://(?:home|users)|(?://[a-z]|[a-z]:)/users)(?:/[^/]+)?)"
                                r"(?:/|/\*{1,2}(?:/\*)?|/\.\.\.)?", body)
                or re.fullmatch(r"(?://[a-z]|[a-z]:|/)?/\*{1,2}(?:/\*)?", body)):
            return "broad home or root read"
    if tool not in {"bash", "powershell"}:
        return None
    if body in {"", "*", "**"}:
        return "unrestricted shell"
    body = re.sub(r"^git (?:(?:-c \S+|--no-pager|--paginate) )+", "git ", body)
    if re.match(r"^(?:git|gh) ?\*(?:push\*?)?(?: |$)", body):
        return "unrestricted git or gh"
    for command in ("gh pr", "gh api", "git push", "git add", "gh pr merge"):
        if body in {command, command + "*"} or body.startswith(command + " *"):
            return command
    if body.startswith(("git push ", "git add ", "gh pr merge ")) and "*" in body:
        return "Git write or PR merge"
    if re.match(r"^(?:py(?:thon(?:3(?:\.\d+)?)?)?|node|(?:ba|z|pw)?sh|powershell)(?:\.exe)?"
                r"(?:$|\*| (?:-\S+ )*(?:\*|(?:-[a-z]*c|-e|--eval|--print|-pe?|-)(?:[ *=]|$)))", body):
        return "inline interpreter or shell"
    if re.match(r"^(?:curl|wget)(?:\.exe)?(?:$|\*| (?:-\S+ |"
                r"(?:-x|--request) [a-z]+ )*(?:-\S*|https?://)?\*)", body):
        return "broad HTTP command"
    return None


def _check_allow(path: Path, permissions: dict, findings: list[Finding]) -> None:
    allows = _strings(permissions.get("allow"))
    rule = "E1-ALLOW-BYPASSES-AUTOMODE"
    action = "Prune stale rules with /permissions. For shell rules consider autoMode.classifyAllShell: true."
    for i, entry in enumerate(allows):
        risk = _allow_risk(*_permission(entry))
        if risk:
            _environment(findings, path, rule, "high", f"permissions.allow[{i}] grants {risk}",
                         "An allow rule bypasses Auto Mode classification.", action)
    if len(allows) >= 15:
        _environment(findings, path, rule, "medium", f"{len(allows)} permissions.allow entries",
                     "A long allow list can keep stale exceptions active.", action)


def _guards(commands: set[str], command: str) -> bool:
    if commands.intersection({"", "*", "**"}):
        return True
    parts = command.split()
    for i in range(1, len(parts) + 1):
        prefix = " ".join(parts[:i])
        if prefix + " *" in commands or prefix + "*" in commands:
            return True
    return False


def _check_auto(path: Path, data: dict, permissions: dict,
                deny: list[tuple[str, str]], findings: list[Finding]) -> None:
    if permissions.get("defaultMode", data.get("defaultMode")) == "auto":
        gaps = []
        if not data.get("autoMode"):
            gaps.append("autoMode configuration")
        ask = [_permission(r) for r in _strings(permissions.get("ask"))]
        if not _guards({body for tool, body in deny + ask if tool == "bash"}, "git push"):
            gaps.append("git push ask/deny guard")
        if gaps:
            _environment(findings, path, "E2-AUTOMODE-UNCONFIGURED-PUSH", "medium",
                         "Missing " + " and ".join(gaps), "Auto Mode can allow a default-branch push.",
                         "Run /auto-mode-setup and claude auto-mode critique. Guard git push in permissions.ask for Bash and PowerShell.")


def _check_global(path: Path, deny: list[tuple[str, str]], findings: list[Finding]) -> None:
    commands = {body for tool, body in deny if tool in {"bash", "powershell"}}
    missing = []
    home = r"(?:~|(?://[a-z]|[a-z]:)/users/[^/]+|//(?:home|users)/[^/]+)"
    for folder in (".ssh", ".aws", ".cli-proxy-api"):
        for tool in ("read", "edit"):
            if not any(t == tool and (p in {"", "*", "**", "~/**", "//**"}
                       or re.fullmatch(rf"{home}/{re.escape(folder)}/\*{{1,2}}", p))
                       for t, p in deny):
                missing.append(f"{tool.title()}(~/{folder}/**)")
    rule = "E3-MISSING-IRREVERSIBLE-DENY"
    if missing:
        _environment(findings, path, rule, "high", "Missing " + ", ".join(missing),
                     "Home secrets lack read or edit protection.",
                     "Add the missing home-path guards to permissions.deny.")
    gaps = [cmd for cmd in ("git reset --hard", "git clean", "git checkout --", "git stash drop", "gh pr merge")
            if not _guards(commands, cmd)]
    if "git reset --hard" in gaps and _guards(commands, "git * --hard"):
        gaps.remove("git reset --hard")
    if gaps:
        _environment(findings, path, rule, "high", "Missing " + ", ".join(gaps),
                     "Destructive Git or PR commands lack deny rules.",
                     "Deny the listed commands in Bash and PowerShell.")


def _check_permissions(path: Path, data: dict, findings: list[Finding]) -> None:
    permissions = data.get("permissions")
    perms = permissions if isinstance(permissions, dict) else {}
    _check_allow(path, perms, findings)
    if any(scope.get("defaultMode") == "bypassPermissions" for scope in (data, perms)):
        _bypass(findings, path, "Unsafe defaultMode")
    if _sandbox_fallback(data):
        _bypass(findings, path, "Sandbox allows unsandboxed commands")
    if path.name.lower() != "settings.json":
        return
    deny = [_permission(r) for r in _strings(perms.get("deny"))]
    repo = path.parent.parent
    _check_auto(path, data, perms, deny, findings)
    home = _user_settings(path)
    if home or path.parent.name.lower() != ".claude":
        if home or "defaultMode" in perms or "defaultMode" in data:
            _check_global(path, deny, findings)
        return
    hooks = data.get("hooks")
    repo_checks = isinstance(hooks, dict) and "Stop" in hooks
    if repo_checks and bool(hooks["Stop"]) and isinstance(hooks["Stop"], (list, dict)) and "PreCompact" not in hooks and not any(
            _RECOVERY.search(_read(repo / name) or "") for name in ("CLAUDE.md", "AGENTS.md")):
        _environment(findings, path, "E9-UNATTENDED-PROPAGATION-GAP", "medium",
                     "Stop hook without PreCompact or documented recovery.",
                     "Standing constraints may be lost after compaction.",
                     "Add a PreCompact hook or document recovery in CLAUDE.md or AGENTS.md.")
    for marker in ((repo / "scripts/check.sh").is_file, (repo / "tests/acceptance").is_dir):
        try:
            repo_checks = repo_checks or marker()
        except OSError:
            continue
    if not repo_checks:
        return
    edits = {p.removeprefix("./").lstrip("/") for t, p in deny if t == "edit"}
    if {".claude/settings.json", ".claude/settings.local.json"} <= edits:
        edits.add(".claude/settings*.json")
    required = (".claude/hooks/**", ".claude/settings*.json", "scripts/check.sh", "tests/acceptance/**")
    missing = [p for p in required if not edits.intersection({"", "*", "**", p, p.split("/")[0] + "/**"})]
    if missing:
        _environment(findings, path, "E3-MISSING-IRREVERSIBLE-DENY", "medium",
                     "Missing Edit protection for " + ", ".join(missing),
                     "The agent can change its own verification checks.",
                     "Add Edit denies for the listed repository paths.")


def _commands(node: object) -> Iterable[str]:
    if isinstance(node, list):
        for item in node:
            yield from _commands(item)
    elif isinstance(node, dict):
        command = node.get("command")
        if isinstance(command, str):
            args = _strings(node.get("args"))
            yield " ".join([command, *args]) if args else command
        yield from _commands(node.get("hooks"))


_NODE_INLINE = re.compile(
    r"""\bnode(?:\.exe)?['"]?\s+(?:(?:-r|--require)\s+[^-\s]\S*\s+|-{1,2}\w[\w-]*(?:=\S+)?\s+)*?"""
    r"""(?:-pe?|-e|--eval|--print)(?=\s|=|$)""", re.I)
_PROCESS_CALL = re.compile(
    r"\b(?:child_process|(?:spawn|execFile)(?:Sync)?)\b|(?<!\.)\bexec(?:Sync)?\s*\("
    r"|\b(?:child_process|cp)\s*\.\s*exec(?:Sync)?\s*\(")
_SCRIPT = re.compile(r"""(?:^|[\s;&|])(?:"([^"]+\.sh)"|'([^']+\.sh)'|([^\s;&|'"]+\.sh))(?=$|[\s;&|])""", re.I)
_ROOT_QUOTE = re.compile(r'"(\$(?:CLAUDE_PROJECT_DIR|HOME|\{(?:CLAUDE_PROJECT_DIR|HOME)\}))"(?=/)')
_HOME_HOOK = re.compile(r"^(?:~|\$HOME|\$\{HOME\})/\.claude/hooks/")


def _check_hooks(path: Path, data: dict, findings: list[Finding]) -> set[tuple[Path, Path]]:
    hooks = data.get("hooks")
    references = set()
    if hooks is None and _is_hooks(path):
        hooks = data
    if not isinstance(hooks, dict):
        return references
    for event, entries in hooks.items():
        for command in _commands(entries):
            if _NODE_INLINE.search(command) and _PROCESS_CALL.search(command):
                _environment(findings, path, "E5-INLINE-NODE-CHILD-PROCESS-HOOK", "high",
                             "Inline Node hook uses process creation.",
                             "Inline child processes can trigger Defender SuspExec.SE and console popups.",
                             "Run a .mjs file directly. Set windowsHide: true on each child process.")
            if event == "Stop":
                repo = path.parent.parent if path.parent.name.lower() == ".claude" else path.parent
                command = _ROOT_QUOTE.sub(r"\1", command.replace("\\", "/"))
                for match in _SCRIPT.finditer(command):
                    # Expand only known prefixes. Bound home references to the hooks directory.
                    script = next(group for group in match.groups() if group)
                    home = _HOME_HOOK.match(script)
                    base = Path.home() / ".claude/hooks" if home else repo
                    script = script[home.end():] if home else re.sub(
                        r"^\$(?:CLAUDE_PROJECT_DIR|\{CLAUDE_PROJECT_DIR\})/", "", script)
                    relative = Path(script)
                    if ".." in relative.parts or "$" in script or not relative.parts:
                        continue
                    if relative.anchor:
                        if not relative.is_relative_to(base):
                            continue
                        relative = relative.relative_to(base)
                    references.add((base, relative))
                    if not home and relative.parts[:1] == ("hooks",) and path.parent.name.lower() == ".claude":
                        references.add((repo, Path(".claude") / relative))
    return references


_QUOTED = r"""'(?:[^']*)'|"(?:\\.|[^"\\])*"|\\."""
_SHELL_PART = re.compile(_QUOTED + r"|(?<!\S)#.*|;;?|&&|\|\|")
_HEREDOC = re.compile(r"""\bcat\s+<<(-?)\s*['"]?([\w.-]+)['"]?""")
_COUNTER = re.compile(r"(?:\b|_)(?:tries|attempts?|retries|retry|count|stop_hook_active)(?:\b|_)", re.I)
_CONDITION = re.compile(r"^(?:(?:el)?if|\[{1,2})\s|-(?:ge|gt|lt|le|eq)\b|>=|<=|==|^\(\(.*[<>]")
_ACTIVE_TEST = re.compile(
    r"(?:^|\|\s*)(?:jq\s+-(?:\w*e\w*|-exit-status)\s+|grep\s+-(?:\w*q\w*|-quiet)\s+)"
    r".*\bstop_hook_active\b"
)
_FUNCTION = re.compile(r"^(?:function\s+([a-zA-Z_][\w-]*)(?:\s*\(\s*\))?|([a-zA-Z_][\w-]*)\s*\(\s*\))\s*\{\s*")
_FUNCTION_HEAD = re.compile(r"^(?:function\s+([a-zA-Z_][\w-]*)(?:\s*\(\s*\))?|([a-zA-Z_][\w-]*)\s*\(\s*\))\s*$")
_GROUP_CLOSE = re.compile(r"^\}(?:\s|$|[<>0-9&])")


def _shell_commands(raw: str) -> Iterable[tuple[int, str, str, bool]]:
    """Split shell control operators outside quotes and consume literal heredoc bodies."""
    lines = enumerate(raw.splitlines(), 1)
    carry_op = ""
    for number, line in lines:
        start = 0
        op_before = carry_op
        carry_op = ""
        for token in _SHELL_PART.finditer(line):
            op = token[0]
            if op.startswith("#"):
                line = line[:token.start()]
                break
            if op not in {";", ";;", "&&", "||"}:
                continue
            command = line[start:token.start()].strip()
            if command:
                yield number, command, op_before, False
            op_before = op
            start = token.end()
        command = line[start:].strip()
        if not command:
            if op_before in {"&&", "||"}:
                carry_op = op_before
            continue
        nonempty = False
        match = _HEREDOC.match(re.sub(r"^(?:then|else)\s+", "", command))
        if match:
            for _, text in lines:
                if (text.lstrip("\t") if match[1] else text) == match[2]:
                    break
                nonempty |= bool(text.strip())
        yield number, command, op_before, nonempty


def _has_stdout(command: str, heredoc: bool = False) -> bool:
    syntax = re.sub(_QUOTED, lambda m: " " * len(m[0]), command)
    if re.search(r"(?<!2)>|\|(?!\s*tee\b)", syntax):
        return False
    if heredoc:
        return True
    redirect = re.search(r"\||\b2>", syntax)
    if redirect:
        command = command[:redirect.start()]
    match = re.match(r"(?:echo|printf)\s+(.+)", command)
    if not match:
        return False
    message = re.sub(r"^-[neE]+(?:\s+|$)", "", match[1].strip())
    # A bare variable or format string can still leave stdout empty.
    message = re.sub(r"\$\w+|\$\{\w+\}|%[sd]|\\[nr]|['\"\s]", "", message)
    return bool(message)


# A function may only print if its caller supplies a non-empty first argument.
# Keep the weakest guarantee at a join. None denotes an unreachable path.
_SILENT, _NEEDS_ARG, _PRINTED = range(3)


class _Branch:
    def __init__(self, kind: str, entry: int | None):
        self.kind = kind
        self.entry = entry
        self.ends: list[int] = []
        self.exhaustive = False
        self.group_exits: list[int] = []

    def finish_arm(self, printed: int | None) -> None:
        if printed is not None:
            self.ends.append(printed)


class _StopFlow:
    def __init__(self):
        self.has_exit = False
        self.silent: int | None = None
        self.needs_arg: int | None = None
        self.cap = False
        self.printed: int | None = _SILENT

    def record_exit(self, line: int, output: int) -> None:
        self.has_exit = True
        if output == _SILENT and self.silent is None:
            self.silent = line
        elif output == _NEEDS_ARG and self.needs_arg is None:
            self.needs_arg = line


def _stop_flow(raw: str) -> _StopFlow:
    flow = _StopFlow()
    stack: list[_Branch] = []
    functions: dict[str, _StopFlow] = {}
    definitions = []
    pending_fn: str | None = None
    chain_printed = _SILENT
    for number, command, op_before, heredoc in _shell_commands(raw):
        conditional = op_before in {"&&", "||"}
        if op_before != "&&":
            chain_printed = _SILENT
        # Handle multi-line function definitions: `name()\n{\n ... \n}`.
        if pending_fn is not None:
            fn_name, pending_fn = pending_fn, None
            if command == "{" or command.startswith("{ "):
                definitions.append((fn_name, flow, stack))
                flow, stack = _StopFlow(), []
                command = command[1:].lstrip()
                if not command:
                    continue
        if fn_head := _FUNCTION_HEAD.match(command):
            pending_fn = fn_head[1] or fn_head[2]
            continue
        # Summarize each definition in isolation. Its effects apply only at a call.
        if definition := _FUNCTION.match(command):
            definitions.append((definition[1] or definition[2], flow, stack))
            flow, stack = _StopFlow(), []
            command = command[definition.end():]
        if _GROUP_CLOSE.match(command) and definitions and not stack:
            name, outer, stack = definitions.pop()
            functions[name], flow = flow, outer
            continue
        if stack and (command in {"fi", "esac", "done"} or _GROUP_CLOSE.match(command)):
            branch = stack.pop()
            if branch.kind == "group" and _GROUP_CLOSE.match(command):
                tail = re.sub(_QUOTED, lambda m: " " * len(m[0]), command[1:])
                if re.search(r"(?<!2)>", tail):
                    if branch.entry is not None:
                        for exit_line in branch.group_exits:
                            flow.record_exit(exit_line, branch.entry)
                    if flow.printed is not None:
                        flow.printed = branch.entry
            branch.finish_arm(flow.printed)
            if not branch.exhaustive:
                branch.finish_arm(branch.entry)
            flow.printed = min(branch.ends, default=None)
            continue
        if case := re.match(r"case\s+.+?\s+in\b\s*", command):
            stack.append(_Branch("case", flow.printed))
            flow.printed = None  # Wait for the first arm.
            command = command[case.end():]
        if stack and stack[-1].kind == "case" and (arm := re.match(r"\(?([^\s()]+)\)\s*", command)):
            branch = stack[-1]
            branch.finish_arm(flow.printed)
            branch.exhaustive |= arm[1] == "*"
            flow.printed = branch.entry
            command = command[arm.end():]
        elif stack and re.match(r"(?:else|elif)\b", command):
            branch = stack[-1]
            branch.finish_arm(flow.printed)
            branch.exhaustive = command.startswith("else")
            flow.printed = branch.entry
        command = re.sub(r"^(?:then|else|do)\s+", "", command)
        if re.match(r"^(?:for|while|until)\b", command):
            stack.append(_Branch("loop", flow.printed))
        if command == "{" or command.startswith("{ "):
            group = _Branch("group", flow.printed)
            group.exhaustive = not conditional
            stack.append(group)
            command = command[1:].lstrip()
            conditional = False
        if command.startswith("if "):
            stack.append(_Branch("if", flow.printed))
        if flow.printed is None or not command:
            continue
        if (_ACTIVE_TEST.search(command)
                or (not re.match(r"(?:echo|printf)\b", command) and _COUNTER.search(command) and _CONDITION.search(command))):
            flow.cap = True
        effective_printed = max(flow.printed, chain_printed) if op_before == "&&" else flow.printed
        if re.match(r"exit\b", command):
            if re.match(r"""exit\s+['"]?2['"]?(?:\s|$)""", command):
                flow.record_exit(number, effective_printed)
                for b in stack:
                    if b.kind == "group":
                        b.group_exits.append(number)
            if not conditional:
                flow.printed = None
        elif called := functions.get(command.split(None, 1)[0]):
            flow.cap |= called.cap
            flow.has_exit |= called.has_exit
            arg = re.match(r"""\S+\s+("[^"]*"|'[^']*'|[^\s;&|<>]+)""", command)
            supplied = _PRINTED if arg and _has_stdout("echo " + arg[1]) else _SILENT
            if called.silent:
                flow.record_exit(called.silent, effective_printed)
            if called.needs_arg:
                flow.record_exit(called.needs_arg, max(effective_printed, supplied))
            if called.has_exit:
                for b in stack:
                    if b.kind == "group":
                        b.group_exits.append(number)
            if not conditional:
                if called.printed is None:
                    flow.printed = None
                else:
                    output = supplied if called.printed == _NEEDS_ARG else called.printed
                    flow.printed = max(flow.printed, output)
            elif op_before == "&&" and called.printed is not None:
                output = supplied if called.printed == _NEEDS_ARG else called.printed
                chain_printed = max(chain_printed, output)
        elif _has_stdout(command, heredoc):
            if not conditional:
                flow.printed = _PRINTED
            elif op_before == "&&":
                chain_printed = _PRINTED
        elif definitions and not conditional and re.search(r"\$(?:1\b|\{1\})", command):
            if _has_stdout(re.sub(r"\$(?:1\b|\{1\})", "argument", command)):
                flow.printed = max(flow.printed, _NEEDS_ARG)
    return flow


def _check_stop(path: Path, raw: str, findings: list[Finding]) -> None:
    _check_bypass_flags(path, raw, findings)
    flow = _stop_flow(raw)
    gaps = []
    if not flow.has_exit:
        gaps.append("exit 2 (exit 1 lets Claude stop)")
    elif flow.silent:
        gaps.append("non-empty stdout fallback before exit 2")
    if not flow.cap:
        gaps.append("retry cap")
    if gaps:
        _environment(findings, path, "E4-STOP-HOOK-EXIT-BUG", "high", "Missing " + ", ".join(gaps),
                     "A Stop hook can fail open or loop indefinitely.",
                     'Print a fallback such as echo "Checks failed" to stdout before exit 2. Cap retries at three.',
                     flow.silent or 1)


class Inventory:
    def __init__(self):
        self.roots: list[Path] = []
        self.directories: set[Path] = set()
        self.files: dict[Path, tuple[Path, int]] = {}
        self.shells: dict[Path, Path] = {}
        self.backups: dict[Path, int] = {}
        self.configs: dict[Path, dict] = {}
        self.fabstra: set[Path] = set()

    def add(self, path: Path, canonical: Path, size: int) -> None:
        if canonical.name == "SKILL.md" and canonical.parent.name == "fabstra":
            self.fabstra.add(canonical)
        if _stop_name(path):
            if path != canonical and not canonical.is_relative_to(path.parents[2].resolve()):
                return
        elif path.suffix.lower() == ".sh" and size <= MAX_FILE_BYTES:
            self.shells[canonical] = path
            return
        elif path.suffix.lower() not in SCAN_SUFFIXES and not (_is_settings(canonical) or _is_hooks(canonical)):
            return
        # Keep the config alias if a generic target was inventoried first.
        if canonical in self.files and _config_priority(self.files[canonical][0]) >= _config_priority(path):
            return
        self.files[canonical] = (path, size)


def _stop_name(path: Path) -> bool:
    return (path.suffix.lower() == ".sh" and "stop" in path.name.lower()
            and path.parent.name == "hooks" and path.parent.parent.name == ".claude")


def _inventory(roots: list[Path]) -> Inventory:
    result = Inventory()
    for root in roots:
        try:
            resolved = root.resolve()
        except (OSError, RuntimeError):
            continue
        result.roots.append(root.absolute() if _is_settings(root) else resolved)
        if root.is_file():
            try:
                result.add(root, resolved, root.stat().st_size)
            except OSError:
                continue
            continue
        result.directories.add(resolved)
        pending = [(root, resolved)]
        visited = set()
        while pending:
            directory, canonical = pending.pop()
            if canonical in visited:
                continue  # Junction cycles can point back to an ancestor.
            visited.add(canonical)
            children = []
            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        try:
                            name = entry.name
                            if entry.is_dir(follow_symlinks=False):
                                # Prune before descent, retaining cached DirEntry metadata for files.
                                if name.lower() in SKIP_DIRS:
                                    continue
                                child = directory / name
                                if hasattr(entry, "is_junction") and entry.is_junction():
                                    target = child.resolve()
                                    if target.name.lower() in SKIP_DIRS:
                                        continue
                                else:
                                    target = child if directory == canonical else canonical / name
                                children.append((child, target))
                            elif ".bak" in name or name.endswith(".proposed"):
                                result.backups[canonical] = result.backups.get(canonical, 0) + 1
                            elif name.lower().endswith(_DISCOVERY_ENDINGS):
                                path = directory / name
                                if entry.is_symlink():
                                    if not entry.is_file():
                                        continue
                                    key = path.resolve()
                                else:
                                    key = path if directory == canonical else canonical / name
                                result.add(path, key, entry.stat().st_size)
                        except (OSError, RuntimeError):
                            continue  # A file may disappear or be inaccessible.
            except OSError:
                continue
            pending.extend(reversed(children))
    return result


def _json_object(raw: str) -> dict | None:
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError):
        return None  # Invalid JSON, oversized integers or excessive nesting.
    return value if isinstance(value, dict) else None


def _read(path: Path) -> str | None:
    try:
        return path.read_bytes().decode(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None


def _cross_fields(path: Path, data: dict) -> dict:
    """Retain only the three H1 signals, never the full settings or env."""
    if path.name == "context-watch.json":
        return {"warn_tokens": data.get("warn_tokens")}
    plugins = data.get("enabledPlugins")
    missing_api = isinstance(plugins, dict) and not any(
        "claude-api" in k and v is True for k, v in plugins.items())
    env = data.get("env")
    window = env.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW") if isinstance(env, dict) else None
    try:
        threshold = int(window) if window is not None else None
    except (TypeError, ValueError, OverflowError):
        threshold = None
    return {"missing_api": missing_api, "threshold": threshold}


def scan_cross_config_checks(index: Inventory, findings: list[Finding]) -> None:
    # Preserve the original root-relative lookup scope, order and multiplicity.
    roots = index.roots
    settings_files = []
    cw_files = []

    def config_exists(path: Path) -> bool:
        # A directory symlink is deliberately not walked. H1 still checks its
        # explicit root-relative config path, just as the old scanner did.
        if path.name == "settings.json" and not _export_candidate(path):
            return False
        if path not in index.configs and path.is_file():
            raw = _read(path)
            if raw is not None:
                data = _json_object(raw) or {}
                if path.name == "settings.json" and not _claude_config(path, data):
                    return False
                index.configs[path] = _cross_fields(path, data)
        return path in index.configs

    for root in roots:
        if root not in index.directories:
            if root.name == "settings.json" and config_exists(root):
                settings_files.append(root)
            elif root.name == "context-watch.json" and config_exists(root):
                cw_files.append(root)
            continue
        for path in (root / "settings.json", root / ".claude/settings.json"):
            if config_exists(path):
                settings_files.append(path)
        for path in (root / "assets/context-watch.json",
                     root / "model-router/assets/context-watch.json", root / "context-watch.json"):
            if config_exists(path):
                cw_files.append(path)

    compact_window = None
    for sf in settings_files:
        data = index.configs[sf]
        if data["threshold"] is not None:
            compact_window = data["threshold"]
        if data["missing_api"]:
            findings.append(Finding(
                rule_id="H1-CLAUDE-API-PLUGIN-DISABLED",
                group="Harness / Missing official audit commands",
                severity="medium",
                confidence="high",
                harness="claude",
                path=sf.as_posix(),
                line=1,
                evidence="enabledPlugins has no enabled `claude-api` entry",
                summary="Anthropic's `claude-api` skill (`prompt-audit` / `harness-audit`) is not enabled in settings.json.",
                action="Enable `claude-api@anthropic-agent-skills` in `~/.claude/settings.json`.",
            ))

    if compact_window is not None:
        for cw in cw_files:
            warn = index.configs[cw].get("warn_tokens")
            if isinstance(warn, (int, float)) and warn > compact_window:
                findings.append(Finding(
                    rule_id="H1-DEAD-CONTEXT-WATCH-THRESHOLD",
                    group="Harness / Hidden or dead threshold",
                    severity="high",
                    confidence="high",
                    harness="claude",
                    path=cw.as_posix(),
                    line=2,
                    evidence="warn_tokens exceeds CLAUDE_CODE_AUTO_COMPACT_WINDOW (settings.json)",
                    summary="context-watch `warn_tokens` sits above `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, so the hook runs every prompt and never fires.",
                    action="Retire context-watch or set warn_tokens below the compact window with remaining-room wording.",
                ))

    # 2. Cross-harness fabstra SKILL.md drift check
    def find_file(candidates: list[Path]) -> Path | None:
        return next((p for p in candidates if p in index.fabstra or p.is_file()), None)

    roots = [r for r in roots if r in index.directories]
    gemini_fab = find_file([r / "config/skills/fabstra/SKILL.md" for r in roots]
                           + [r / "skills/fabstra/SKILL.md" for r in roots if ".gemini" in str(r).lower()])
    live_fab = find_file([r / "skills/fabstra/SKILL.md" for r in roots if "model-router" in str(r).lower()]
                         + [r / "model-router/skills/fabstra/SKILL.md" for r in roots])
    if gemini_fab and live_fab and gemini_fab.resolve() != live_fab.resolve():
        import hashlib

        try:
            h_gem = hashlib.sha256(gemini_fab.read_bytes()).hexdigest()[:12]
            h_live = hashlib.sha256(live_fab.read_bytes()).hexdigest()[:12]
        except OSError:
            h_gem = h_live = None
        if h_gem != h_live:
            findings.append(Finding(
                rule_id="X1-STALE-FORK-DRIFT",
                group="Cross-harness / Stale forked skill",
                severity="high",
                confidence="high",
                harness="gemini",
                path=gemini_fab.as_posix(),
                line=1,
                evidence=f"sha256 {h_gem} != canonical {live_fab.as_posix()} ({h_live})",
                summary="Gemini's copy of `fabstra/SKILL.md` has drifted from canonical `model-router/skills/fabstra/SKILL.md`.",
                action="Replace the copied folder with a directory symlink/junction to `model-router/skills/fabstra` (single source of truth).",
            ))

    # 3. Backup / fossil files inside skill or config roots
    for p, count in sorted(index.backups.items()):
        if count >= 2:
            findings.append(Finding(
                rule_id="X1-FOSSIL-BACKUP-CLUTTER",
                group="Cross-harness / Fossil clutter",
                severity="low",
                confidence="high",
                harness=_infer_harness(p),
                path=p.as_posix(),
                line=1,
                evidence=f"{count} `.bak*` / `.proposed` files sitting in active search path",
                summary="Backup/proposed fossils pollute agent grep/Glob searches and risk being read as authoritative.",
                action="Move `.bak*` and `.proposed` files into a dedicated `backups/` folder outside active skill paths.",
            ))


def run_audit(roots: list[Path]) -> dict:
    findings: list[Finding] = []
    index = _inventory(roots)
    stats = {"files_scanned": len(index.files), "keep_list_suppressed": 0, "meta_suppressed": 0}
    references = set()
    for key, (path, size) in index.files.items():
        settings = path.absolute() if _is_settings(path) else key if _is_settings(key) else None
        exported = not settings and _export_candidate(key)
        cross_config = key.name == "context-watch.json"
        hooks = key if _is_hooks(key) else path.absolute() if _is_hooks(path) else None
        startup = path.name in {"CLAUDE.md", "AGENTS.md"}
        if key.name == "unhobble_audit.py" or (size > MAX_FILE_BYTES and not (
                cross_config or settings or startup)):
            continue
        raw = _read(path)
        if raw is None:
            continue
        if cross_config or settings or hooks or exported:
            data = _json_object(raw)
            if exported and data and _claude_config(key, data):
                settings = key
            if cross_config:
                index.configs[key] = _cross_fields(key, data or {})
            if settings and settings.name == "settings.json":
                index.configs[settings] = _cross_fields(settings, data or {})
            if settings and data is None:
                _environment(findings, settings, "E3-MISSING-IRREVERSIBLE-DENY", "high",
                             "Unparseable settings JSON", "Settings must contain a JSON object.",
                             "Repair the settings file and recheck permissions.")
            if data is not None:
                if settings:
                    _check_permissions(settings, data, findings)
                if settings or hooks:
                    references.update(_check_hooks(settings or hooks, data, findings))
        if size > MAX_FILE_BYTES:
            if startup:
                _check_document(path, raw, findings, large=True)
            continue
        if path.suffix.lower() == ".sh" and not (settings or hooks):
            _check_stop(path, raw, findings)
        else:
            scan_text_file(path, raw, findings, stats, json_config=key.suffix.lower() == ".json")

    for repo_root, relative in sorted(references):
        path = repo_root / relative
        try:
            key = path.resolve()
            if not key.is_relative_to(repo_root.resolve()):
                continue
            if key in index.files or not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
                continue
        except (OSError, RuntimeError):
            continue
        raw = _read(key)
        if raw is not None:
            index.files[key] = (path, len(raw))
            stats["files_scanned"] += 1
            _check_stop(path, raw, findings)
    # Stop hooks were scanned above. Other shell files only enter the audit
    # when they contain an E8 anchor, and never receive Stop-hook checks.
    for key, path in index.shells.items():
        if key in index.files:
            continue
        raw = _read(path)
        if raw is not None and _check_bypass_flags(path, raw, findings):
            stats["files_scanned"] += 1
    scan_cross_config_checks(index, findings)

    sev_rank = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda x: (sev_rank.get(x.severity, 9), x.rule_id, x.path, x.line))

    by_rule: dict[str, int] = {}
    by_sev: dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    for f in findings:
        by_rule[f.rule_id] = by_rule.get(f.rule_id, 0) + 1
        by_sev[f.severity] = by_sev.get(f.severity, 0) + 1

    return {
        "stats": stats,
        "summary": {"total_findings": len(findings), "by_severity": by_sev, "by_rule": by_rule},
        "findings": [f._asdict() for f in findings],
    }


def render_markdown(report: dict) -> str:
    s = report["summary"]
    st = report["stats"]
    lines = [
        "# Dual-Harness Unhobbling Audit Scorecard",
        "",
        f"- **Files scanned:** {st['files_scanned']}",
        f"- **Findings:** {s['total_findings']} (high: {s['by_severity']['high']}, medium: {s['by_severity']['medium']}, low: {s['by_severity']['low']})",
        f"- **Keep-List protected lines (never flagged):** {st['keep_list_suppressed']}",
        f"- **Meta-ban lines ignored (docs forbidding anti-patterns):** {st['meta_suppressed']}",
        "",
        "## Findings by Rule",
        "",
        "| Rule ID | Count |",
        "|---|---|",
    ]
    for rid, cnt in sorted(s["by_rule"].items()):
        lines.append(f"| `{rid}` | {cnt} |")
    lines += [
        "",
        "## Detailed Findings",
        "",
        "| Sev | Rule | Harness | Location | Evidence | Action |",
        "|---|---|---|---|---|---|",
    ]
    for f in report["findings"]:
        loc = f"`{Path(f['path']).name}:{f['line']}`"
        ev = f["evidence"].replace("|", "\\|")
        act = f["action"].replace("|", "\\|")
        lines.append(f"| **{f['severity']}** | `{f['rule_id']}` | {f['harness']} | {loc} | {ev} | {act} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Dual-harness (Claude 5.x + Gemini 4) Unhobbling Auditor")
    ap.add_argument("paths", nargs="+", help="Files or directories to scan")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--json", action="store_true", help="Alias for --format json")
    ap.add_argument("--out", help="Write report to file path")
    a = ap.parse_args(argv)

    roots = [Path(p) for p in a.paths]
    missing = [str(r) for r in roots if not r.exists()]
    if missing:
        print(f"error: path(s) not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    report = run_audit(roots)
    fmt = "json" if a.json else a.format
    out_text = json.dumps(report, indent=2) if fmt == "json" else render_markdown(report)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(out_text, encoding="utf-8")
    else:
        buf = getattr(sys.stdout, "buffer", None)
        if buf is not None:
            buf.write(out_text.encode("utf-8"))
            buf.flush()
        else:
            sys.stdout.write(out_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
