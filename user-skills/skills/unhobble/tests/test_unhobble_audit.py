"""Offline scanner contracts. Set UNHOBBLE_ORIG_PATH for a full-report differential."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "unhobble_audit.py"


def load_scanner(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses resolves string annotations via sys.modules
    spec.loader.exec_module(module)
    return module


audit = load_scanner("unhobble_under_test", SCRIPT)
ORIGINAL = os.environ.get("UNHOBBLE_ORIG_PATH")

# Build actual prompts at runtime so scanning this source does not report examples
# as instructions. Keep the expected rule, severity and confidence independent.
CASES = {
    "P1-VERIFICATION-RITUAL": ("medium", "high", [
        "double-check your " "work", "reverify " "everything", "always double" "check",
        "check your work " "twice", "re-read every file " "to be sure",
        "look up the order " "again", "verify everything " "again before",
    ]),
    "P2-REASONING-SCAFFOLD": ("high", "high", [
        "<" + tag + ">" for tag in ("brainstorm", "thinking", "chain_of_thought", "scratchpad")
    ] + ["think step-" "by-step", "show your full " "reasoning", "show your chain " "of thought",
         "show your thinking " "process", "explain your internal " "reasoning step by step",
         "write out your " "thinking before answering"]),
    "P3-UNSCOPED-BOOSTER": ("low", "medium", [
        "BE EXTRA " "CAREFUL", "EXTRA CAREFUL ON " "EVERY", "CRITICAL" "!!x",
        "IMPORTANT" "!x", "YOU MUST " "ALWAYS", "STRICTLY " "MANDATORY",
        "be extra careful on " "every", "take extra care " "to check every",
    ]),
    "P4-STANDING-DELEGATION": ("medium", "high", [
        "you never write " "code", "never edit " "code", "even a one-line " "fix",
        "must always delegate " "all", "must delegate " "every",
        "always delegate fact-" "finding", "never make the " "edit yourself",
    ]),
    "P5-INTERMEDIATE-REVIEW-STACK": ("medium", "medium", [
        "review every tool " "call", "check every intermediate " "tool call",
        "consult a peer before you " "report DONE",
        "before committing to a plan and before declaring " "a task done", "runs beside " "every Pro consult",
    ]),
    "H1-VAGUE-BUDGET-NARROW-READ": ("high", "high", [
        "your budget is limited, use narrow line " "windows", "read narrow " "line windows",
    ]),
    "H4-UNATTENDED-DEADEND-DENIAL": ("medium", "medium", [
        "do not retry or work around it;" "\ttell JC",
        "if\tJC\treally wants this," " ask them to type",
    ]),
}
KEEP = {"P1", "P3", "P4", "P5"}
META = {"P1", "P2"}
E1 = "E1-ALLOW-BYPASSES-AUTOMODE"
E2 = "E2-AUTOMODE-UNCONFIGURED-PUSH"
E3 = "E3-MISSING-IRREVERSIBLE-DENY"
E4 = "E4-STOP-HOOK-EXIT-BUG"
E5 = "E5-INLINE-NODE-CHILD-PROCESS-HOOK"
E6 = "E6-REVIEW-MD-NO-NIT-CAP"
E7 = "E7-STARTUP-TOKEN-TAX"


def cases():
    for seed in range(256):
        rng = random.Random(20261216 + seed)
        directory = rng.choice([".gemini", "antigravity", ".claude", "common"])
        suffix = rng.choice([".md", ".md", ".py", ".ts", ".yml", ".toml", ".json", ".rs", ".mjs", ".js"])
        path = Path(directory) / ("sample" + suffix)
        harness = {".claude": "claude", "common": "both"}.get(directory, "gemini")
        lines, expected = [], []
        kept = meta = 0
        fenced = False
        for i in range(1, rng.randint(9, 23)):
            if rng.randrange(6) == 0:
                lines.append(" \t" + chr(96) * 3 + "python")
                fenced = not fenced
                continue
            rules = rng.sample(list(CASES), rng.randint(1, 3))
            prefix = rng.choice(["", "avoid ", "payment ", "never add approval ", "z " * 100])
            phrases = []
            for rule in rules:
                phrase = rng.choice(CASES[rule][2])
                if not rule.startswith("P3"):
                    phrase = rng.choice([phrase, phrase.upper(), phrase.swapcase(),
                                         phrase.replace("s", "ſ").replace("i", "İ").replace("k", "K"),
                                         phrase.replace("i", "ı")])
                phrases.append(phrase)
            line = prefix + " / ".join(phrases + [phrases[0]])
            lines.append(line)
            if fenced and suffix == ".md":
                continue
            for rule in rules:
                severity, confidence, _ = CASES[rule]
                if rule[:2] in META and prefix in {"avoid ", "never add approval "}:
                    meta += 1
                elif rule[:2] in KEEP and prefix in {"payment ", "never add approval "}:
                    kept += 1
                else:
                    if harness == "gemini" and rule.startswith("P2"):
                        severity, confidence = "low", "medium"
                    evidence = line if len(line) <= 180 else line[:179] + "…"
                    if suffix == ".json":
                        evidence = "Matching JSON config text (redacted)"
                    expected.append((rule, i, severity, confidence, harness, evidence))
        yield seed, path, rng.choice(["\n", "\r", "\r\n", "\u2028", "\x85"]).join(lines), expected, kept, meta


class Scratch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(value, str):
            value = json.dumps(value)
        path.write_bytes(value.encode("utf-8"))
        return path

    def findings(self, path, rule):
        return [f for f in audit.run_audit([path])["findings"] if f["rule_id"] == rule]

    def settings(self, data, name="settings.json"):
        return self.write(".claude/" + name, data)


class Legacy(Scratch):
    def test_seeded_contract(self):
        for seed, path, raw, expected, kept, meta in cases():
            with self.subTest(seed=seed):
                target = self.write(path, raw)
                report = audit.run_audit([target])
                self.assertEqual(report["stats"], dict(files_scanned=1, keep_list_suppressed=kept,
                                                       meta_suppressed=meta))
                self.assertCountEqual([(f["rule_id"], f["line"], f["severity"], f["confidence"],
                                        f["harness"], f["evidence"]) for f in report["findings"]], expected)
                self.assertTrue(all(f["path"] == target.as_posix() for f in report["findings"]))
                self.assertEqual(report["summary"]["total_findings"], len(expected))

    def compare_original(self, original):
        def compare(roots):
            expected = original.run_audit(roots)
            # Only JSON line evidence intentionally differs. Check the legacy snippet
            # independently, then require the exact replacement in the full report.
            for finding in expected["findings"]:
                path = Path(finding["path"])
                if path.suffix == ".json" and finding["rule_id"] in CASES:
                    line = path.read_text(encoding="utf-8").splitlines()[finding["line"] - 1]
                    self.assertEqual(audit._snippet(line), finding["evidence"])
                    finding["evidence"] = "Matching JSON config text (redacted)"
            self.assertEqual(audit.run_audit(roots), expected)

        for seed, path, raw, *_ in cases():
            with self.subTest(seed=seed):
                roots = [self.write(path, raw)]
                compare(roots)
        self.legacy_tree()
        for roots in [[self.root], [self.root, self.root / ".claude"], [self.root, self.root]]:
            compare(roots)

    @unittest.skipUnless(ORIGINAL, "set UNHOBBLE_ORIG_PATH to compare with the original scanner")
    def test_optional_differential(self):
        self.compare_original(load_scanner("unhobble_original", ORIGINAL))

    def legacy_tree(self):
        self.settings({"enabledPlugins": {}})
        self.write("worker.py", "def make_tools():\n    tool_" "runner()\n    timeout" "=42")
        self.write("ok.ts", "messages." "create()\nmax_" "iterations\n[clock: elapsed 3s]\nBLOCKED.md")
        self.write(".gemini/SKILL.md", "---\nhooks:\n---\n" + chr(96) * 3 + "\n$CLAUDE_PLUGIN_ROOT")
        self.write("config/skills/fabstra/SKILL.md", "stale")
        self.write("model-router/skills/fabstra/SKILL.md", "live")
        for name in ["a.bak.txt", "b.proposed", "archive/x.bak", "archive/y.bak"]:
            self.write(name, "ignored")

    def test_harness_and_cross_checks(self):
        self.legacy_tree()
        report = audit.run_audit([self.root])
        self.assertEqual(report["stats"]["files_scanned"], 6)
        self.assertEqual({f["rule_id"]: f["line"] for f in report["findings"]}, {
            "H1-CLAUDE-API-PLUGIN-DISABLED": 1, "H2-NO-ELAPSED-TIME-SIGNAL": 3,
            "H3-NO-BROKEN-ENV-REPORT": 1, "X1-UNRESOLVED-CLAUDE-VAR": 5,
            "X1-IGNORED-AGY-FRONTMATTER-HOOK": 2, "X1-STALE-FORK-DRIFT": 1,
            "X1-FOSSIL-BACKUP-CLUTTER": 1,
        })

    def test_one_walk_and_dedup(self):
        for i in range(40):
            self.write(f"src/{i}.md", "ordinary prose")
        self.write("src/ignore.md", "x" * audit.MAX_FILE_BYTES + CASES[next(iter(CASES))][2][0])
        self.write("node_modules/skip.md", "ignored")
        with patch.object(os, "scandir", wraps=os.scandir) as walk, \
                patch.object(audit, "_prose", wraps=audit._prose) as prose:
            report = audit.run_audit([self.root, self.root / "src/0.md"])
        self.assertEqual(walk.call_count, 2)
        self.assertEqual(prose.call_count, 0)
        self.assertEqual(report["stats"]["files_scanned"], 41)
        self.assertFalse(report["findings"])

    def test_boundary_and_negative_examples(self):
        first = CASES[next(iter(CASES))][2][0]
        path = self.write("a.md", "x" + first + "\n<" + "scratchpad>/path\nIMPORTANT!\nthink step\nby step")
        self.assertFalse(audit.run_audit([path])["findings"])
        self.write("a.md", first + " " * (audit.MAX_FILE_BYTES - len(first)))
        self.assertEqual(len(audit.run_audit([path])["findings"]), 1)

    def test_threshold_order_scope_and_malformed_values(self):
        def setting(value):
            return {"env": {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": value}}

        self.write("settings.json", setting("100"))
        self.settings(setting("bad"))
        self.write("unrelated/settings.json", setting("800"))
        for subdir, warn in [("assets", 101), ("model-router/assets", 100), ("unrelated", 200)]:
            self.write(subdir + "/context-watch.json", {"warn_tokens": warn})
        rule = "H1-DEAD-CONTEXT-WATCH-THRESHOLD"
        found = self.findings(self.root, rule)
        self.assertEqual([(f["line"], f["path"]) for f in found],
                         [(2, (self.root / "assets/context-watch.json").as_posix())])
        self.settings(setting(101))
        self.assertFalse(self.findings(self.root, rule))

    def test_all_anchor_alternatives_in_isolation(self):
        for expected, (_, _, phrases) in CASES.items():
            for phrase in phrases:
                with self.subTest(rule=expected, phrase=phrase):
                    self.assertIn(expected, [rule[0] for rule in audit._candidate_rules(phrase)])
                    self.assertTrue(next(r[4] for r in audit.PATTERNS if r[0] == expected).search(phrase))


class Permissions(Scratch):
    def test_allow_and_sprawl(self):
        risks = ["Bash(gh pr *)", "Bash(gh api *)", "Bash(git push *)", "PowerShell(git push *)",
                 "Bash(git add *)", "Bash(python -c *)", "Bash(python -)", "Bash(node -e *)",
                 "Bash(bash *)", "Bash(sh *)", "Bash(curl * https://example.invalid)",
                 "Bash(wget -q *)", "Read(//c/Users/name/**)", "Read(C:/Users/name/**)",
                 "Read(~/**)", "Read(/**)", "Bash(git push:*)", "PowerShell(*)"]
        for name in ("settings.json", "settings.local.json"):
            path = self.settings({"permissions": {"allow": risks}}, name)
            result = self.findings(path, E1)
            self.assertEqual([f["severity"] for f in result], ["high"] * len(risks) + ["medium"])
            self.assertTrue(all(f["harness"] == "claude" for f in result))

    def test_allow_boundary_and_narrow_rules(self):
        safe = ["Read(~/project/**)", "Read(C:/Users/user/project/**)", "Bash(git status *)",
                "Bash(gh pr view *)", "Bash(curl https://example.invalid/*)", "Bash(node file.mjs)",
                "Bash(python -m unittest)"]
        self.assertFalse(self.findings(self.settings({"permissions": {"allow": safe * 2}}), E1))
        self.assertEqual([f["severity"] for f in self.findings(
            self.settings({"permissions": {"allow": safe * 2 + ["Read(src/**)"]}}), E1)], ["medium"])

    def test_auto_and_push_independent(self):
        for configured in (True, False):
            for key in ("ask", "deny", "allow"):
                with self.subTest(configured=configured, key=key):
                    data = {"permissions": {"defaultMode": "auto", key: ["Bash(git push *)"]},
                            "autoMode": {"enabled": True} if configured else {}}
                    result = self.findings(self.settings(data), E2)
                    self.assertEqual(len(result), int(not configured or key == "allow"))
                    if result:
                        self.assertEqual(result[0]["severity"], "medium")
                        self.assertEqual("autoMode" in result[0]["evidence"], not configured)
                        self.assertEqual("git push" in result[0]["evidence"], key == "allow")
                    self.assertFalse(self.findings(self.settings(data, "settings.local.json"), E2))

    def test_global_denies_are_grouped_and_complete(self):
        home = [f"{t}(~/{folder}/**)" for folder in (".ssh", ".aws", ".cli-proxy-api")
                for t in ("Read", "Edit")]
        git = [f"Bash({cmd} *)" for cmd in ("git reset --hard", "git clean", "git checkout --",
                                           "git stash drop", "gh pr merge")]
        def check(deny):
            with patch.object(Path, "home", return_value=self.root):
                return self.findings(self.settings({"permissions": {"deny": deny}, "model": "example"}), E3)
        self.assertEqual([f["severity"] for f in check([])], ["high", "high"])
        self.assertFalse(check(home + git))
        self.assertFalse(check(home + ["Bash(git * --hard*)"] + git[1:]))
        for removed in home + git:
            self.assertEqual(len(check([r for r in home + git if r != removed])), 1, removed)
        self.assertFalse(self.findings(self.settings({"permissions": {}}), E3))

    def test_repo_denies(self):
        deny = [f"Edit(/{item})" for item in (".claude/hooks/**", ".claude/settings*.json",
                                              "scripts/check.sh", "tests/acceptance/**")]
        path = self.settings({"hooks": {"Stop": []}})
        self.assertEqual([f["severity"] for f in self.findings(path, E3)], ["medium"])
        self.write("scripts/check.sh", "true")
        for i in range(4):
            path = self.settings({"permissions": {"deny": deny[:i] + deny[i+1:]}})
            self.assertIn(deny[i][6:-1], self.findings(path, E3)[0]["evidence"])
        self.assertFalse(self.findings(self.settings({"permissions": {"deny": deny}}), E3))
        self.write("other/tests/acceptance/a", "")
        self.assertEqual(len(self.findings(self.write("other/.claude/settings.json", {}), E3)), 1)

    def test_no_settings_values_in_reports(self):
        secrets = ["sk-secret-test-DO-NOT-LEAK", "ghp_fakeSecretToken12345"]
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        data = {"env": {"API_KEY": secrets[0], "OTHER": secrets[1],
                        "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "134879"},
                "permissions": {"allow": ["Bash(curl * " + secrets[0] + ")"]},
                "hooks": {"Stop": [{"command": "node -e 'spawn()' " + secrets[1]}]},
                "description": probe}
        self.settings(data)
        self.settings(data, "settings.local.json")
        self.write("settings.other.json", '{"description":"' + probe + " " + secrets[0])
        self.write("context-watch.json", {"warn_tokens": 150000})
        result = audit.run_audit([self.root])
        self.assertEqual(result["summary"]["by_rule"]["H1-DEAD-CONTEXT-WATCH-THRESHOLD"], 1)
        self.assertEqual(result["summary"]["by_rule"]["P2-REASONING-SCAFFOLD"], 3)
        for output in [json.dumps(result), audit.render_markdown(result)]:
            for value in secrets + ["134879"]:
                self.assertNotIn(value, output)

    def test_bad_settings_are_safe(self):
        for data in ["{", "null", "[]", {"env": None, "permissions": 3, "hooks": "oops"},
                     {"permissions": {"allow": [None, [], 17], "deny": 42}, "hooks": {"Stop": [3]}}]:
            self.assertIsInstance(audit.run_audit([self.settings(data)])["findings"], list)


class Environment(Scratch):
    def test_stop_missing_exit_stdout_and_retry(self):
        for body, missing in [
            ("# exit 2\nexit 1", "exit 2"), ("tries=3\necho 'failure' >&2\nexit 2", "stdout"),
            ("tries=3\nexit 2\necho 'late'", "stdout"), ("tries=3\necho ''\nexit 2", "stdout"),
            ('tries=3\nprintf "%s" "$error"; exit 2', "stdout"),
            ("echo 'failed'; exit 2 # tries", "retry cap"),
            ("echo 'tries'; exit 2", "retry cap"),
            ("tries=3\necho 'ok'; exit 0\nexit 2", "exit 2 (exit 1"),
            ("tries=3\nif ok; then echo 'failed'; exit 2; fi\nexit 2", "stdout"),
        ]:
            path = self.write(".claude/hooks/pre-stop-check.sh", body)
            result = self.findings(path, E4)
            self.assertEqual(result[0]["severity"], "high")
            self.assertIn(missing, result[0]["evidence"])
        for good in ["max_tries=3\n[ $tries -ge $max_tries ] && exit 0\necho 'Checks failed'\nexit 2",
                     'if [ "$attempt" -lt 3 ]; then printf "Oops\\n"; exit 2; fi']:
            self.assertFalse(self.findings(self.write(".claude/hooks/stop.sh", good), E4))

    def test_stop_reference_order_scope_and_dedup(self):
        self.write(".claude/hooks/verify.sh", "exit 1")
        self.write(".claude/hooks/other.sh", "exit 1")
        self.write("outside/stop.sh", "exit 1")
        path = self.settings({"hooks": {"Stop": [{"hooks": [
            {"command": 'bash "$CLAUDE_PROJECT_DIR/.claude/hooks/verify.sh"'},
            {"command": "bash .claude/hooks/../outside.sh"}]}],
            "Start": [{"command": "bash .claude/hooks/other.sh"}]}})
        for target in (path, self.root):
            self.assertEqual([Path(f["path"]).name for f in self.findings(target, E4)], ["verify.sh"])
        self.assertEqual(audit.run_audit([self.root])["stats"]["files_scanned"], 2)
        args_hook = self.settings({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "bash", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/verify.sh"]}
        ]}]}})
        self.assertEqual([Path(f["path"]).name for f in self.findings(args_hook, E4)], ["verify.sh"])

    def test_inline_node_only_in_hook_commands(self):
        commands = ["node -e \"require('child_process')\"", "node -e 'spawnSync()'",
                    "node.exe --eval 'execFile()'", "node -e 'console.log(1)'", "node hook.mjs"]
        path = self.settings({"hooks": {"Start": [{"hooks": [
            *[{"command": c} for c in commands],
            {"command": "node", "args": ["-e", "require('child_process').spawnSync('x')"]},
        ]}]}, "other": commands[0]}, "settings.local.json")
        result = self.findings(path, E5)
        self.assertEqual([(f["severity"], f["harness"]) for f in result], [("high", "both")] * 4)

    def test_quoted_inline_interpreter_allow_caught(self):
        risky = ["Bash(python -c ' *)", 'Bash(python3 -c " *)', "Bash(node -e ' *)", "Bash(bash -c *)"]
        safe = ["Bash(python script.py)", "Bash(bash scripts/check.sh)"]
        result = self.findings(self.settings({"permissions": {"allow": risky + safe}}), E1)
        self.assertEqual(len(result), len(risky))

    def test_review_both_requirements(self):
        for good in ["At most 5 nits. Cite file:line.", "Nit cap of five. Require file and line evidence.",
                     "Cap nits. Require file-and-line evidence.",
                     "Naming issues are a Nit. Report five of those at most. Cite a file and a line."]:
            self.assertFalse(self.findings(self.write("REVIEW.md", good), E6), good)
        for bad in ["Limit nits to 5.", "Cite file:line.", "Review all files. Remove empty lines.",
                    chr(96) * 3 + "\n5 nits. file:line\n" + chr(96) * 3]:
            self.assertEqual(len(self.findings(self.write("REVIEW.md", bad), E6)), 1)

    def test_token_boundary_and_fences(self):
        for name in ["CLAUDE.md", "AGENTS.md"]:
            self.assertFalse(self.findings(self.write(name, "é" * 12000), E7))
            raw = "x" * 12001 + "\nNever MUST\nDo not\nDon't\nalways\n  " + chr(96)*3 + "\nMust\n"
            result = self.findings(self.write(name, raw), E7)
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["harness"], "both")
            self.assertEqual(result[0]["evidence"],
                             f"{len(raw)} chars, 7 lines, ~{len(raw)//4} tokens, 4 prose hard-rule lines")

    def test_real_cli_formats_out_and_missing_path(self):
        path = self.write("REVIEW.md", "Review carefully.")
        expected = audit.run_audit([path])
        for args in [["--format", "json"], ["--json"]]:
            proc = subprocess.run([sys.executable, str(SCRIPT), str(path), *args],
                                  capture_output=True, text=True, check=True, timeout=15,
                                  creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
            self.assertEqual(json.loads(proc.stdout), expected)
        output = self.root / "nested/report.md"
        self.assertEqual(audit.main([str(path), "--out", str(output)]), 0)
        self.assertEqual(output.read_text(encoding="utf-8"), audit.render_markdown(expected))
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(audit.main([str(self.root / "absent")]), 2)
        self.assertIn("not found", errors.getvalue())


class ReviewRegressions(Scratch):
    def test_snippets_mask_before_truncation(self):
        rng = random.Random(20261217)
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        self.assertEqual(audit._snippet("task-specific instructions"), "task-specific instructions")
        for prefix in ["sk-", "ghp_", "gho_", "AIza", "AKIA", "Bearer ",
                       *["xox" + c + "-" for c in "baprs"], "api_key=", "TOKEN = ",
                       "secret=", 'password="two words ', "MY_API_KEY=", "access_token="]:
            for length in [12, 200]:
                marker = "z" + str(rng.getrandbits(32))
                line = probe + " " + prefix + marker + "x" * length
                snippet = audit._snippet(line)
                self.assertTrue(probe in snippet and marker not in snippet)
                report = audit.run_audit([self.write("sample.md", line)])
                self.assertTrue(report["findings"])
                self.assertTrue(marker not in audit.render_markdown(report) + json.dumps(report))

    def test_fixed_json_evidence_even_for_unstructured_values(self):
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        for name in (".mcp.json", "managed-settings.json", "settings.json", "other.JSON"):
            for data in ({"env": {"CUSTOM": probe + " arbitrary"}}, probe + " arbitrary"):
                result = self.findings(self.write(name, data), "P2-REASONING-SCAFFOLD")
                self.assertEqual([f["evidence"] for f in result], ["Matching JSON config text (redacted)"])

    def test_broad_allow_vs_fixed_script(self):
        commands = ["git*", "gh*", "git -C * push *", "curl*", "wget*", "curl -s*",
                    "curl https://*", "bash*", "sh*", "python *", "python:*", "node *",
                    "python -c*", "node -e*", "python - *", "python.exe -c *", "py -c *"]
        reads = ["~/**/*", "//c/Users/me/**/*", "//home/me/**", "//Users/me/**"]
        risky = [f"Bash({cmd})" for cmd in commands] + [f"Read({p})" for p in reads]
        safe = ["Bash(bash scripts/check.sh *)", "Bash(python script.py)", "Bash(python -m unittest)"]
        for rule in risky + safe:
            with self.subTest(rule=rule):
                self.assertEqual(bool(self.findings(self.settings({"permissions": {"allow": [rule]}}), E1)),
                                 rule in risky)

    def test_home_scope_and_missing_permissions(self):
        with patch.object(Path, "home", return_value=self.root):
            self.assertEqual(len(self.findings(self.settings({}), E3)), 2)
            for path in (self.settings({"defaultMode": "auto"}),
                         self.write("global/settings.json", {"defaultMode": "auto"})):
                self.assertEqual(len(self.findings(path, E3)), 2)
                self.assertEqual(len(self.findings(path, E2)), 1)

    def test_repo_scope_and_split_settings_guards(self):
        data = {"model": "example", "env": {}, "enabledPlugins": {}, "permissions": {"defaultMode": "auto"}}
        self.assertFalse(self.findings(self.settings(data), E3))
        for marker in ("Stop", "scripts/check.sh", "tests/acceptance/example"):
            if marker == "Stop":
                data["hooks"] = {"Stop": []}
            else:
                data.pop("hooks", None)
                self.write(marker + "/" + marker, "")
            result = self.findings(self.write(marker + "/.claude/settings.json", data), E3)
            self.assertEqual([f["severity"] for f in result], ["medium"])
            self.assertIn("scripts/check.sh", result[0]["evidence"])
        deny = ["Edit(/.claude/hooks/**)", "Edit(/scripts/check.sh)", "Edit(/tests/acceptance/**)",
                "Edit(/.claude/settings.json)", "Edit(/.claude/settings.local.json)"]
        data["hooks"] = {"Stop": []}
        data["permissions"]["deny"] = deny
        self.assertFalse(self.findings(self.settings(data), E3))
        deny.pop()
        self.assertIn("settings*.json", self.findings(self.settings(data), E3)[0]["evidence"])

    def test_inaccessible_repo_markers(self):
        for method in ("is_file", "is_dir"):
            findings = []
            with patch.object(Path, method, side_effect=OSError):
                audit._check_permissions(self.root / ".claude/settings.json", {}, findings)
            self.assertFalse(findings)

    def test_bom_and_bad_settings(self):
        path = self.settings("\ufeff" + json.dumps({"permissions": {"allow": ["Bash(*)"]}}))
        self.assertEqual(len(self.findings(path, E1)), 1)
        self.assertFalse(self.findings(path, E3))
        for raw in ("{", "[]", "null", "42", '"string"'):
            result = self.findings(self.settings(raw, "settings.local.json"), E3)
            self.assertEqual([(f["severity"], f["evidence"]) for f in result],
                             [("high", "Unparseable settings JSON")])

    def test_guard_coverage(self):
        data = {"permissions": {"defaultMode": "auto"}, "autoMode": {"enabled": True}}
        path = "global/settings.json"
        for rule in ("Bash(git push)", "PowerShell(git push *)", "Bash(git push *)", "Bash(git *)"):
            data["permissions"]["ask"] = [rule]
            self.assertEqual(bool(self.findings(self.write(path, data), E2)), rule in (
                "Bash(git push)", "PowerShell(git push *)"))
        git = ["Bash(git reset *)", "Bash(git clean *)", "Bash(git checkout *)",
               "Bash(git stash *)", "Bash(gh pr *)"]
        for prefix in ["~", "//c/Users/name", "C:/Users/name"]:
            home = [f"{tool}({prefix}/{folder}/{glob})" for folder in (".ssh", ".aws", ".cli-proxy-api")
                    for tool, glob in (("Read", "**"), ("Edit", "*"))]
            data["permissions"]["deny"] = home + git
            self.assertFalse(self.findings(self.write(path, data), E3))
        data["permissions"]["deny"] = ["Read(/**)", "Edit(/**)", "Bash(git reset --hard)"] + git[1:]
        result = self.findings(self.write(path, data), E3)
        self.assertEqual(len(result), 2)
        self.assertTrue(any("git reset --hard" in f["evidence"] for f in result))
        self.assertTrue(any("~/.ssh" in f["evidence"] for f in result))

    def stop(self, script):
        return self.findings(self.write(".claude/hooks/stop.sh", script), E4)

    def test_branch_prints_and_early_returns(self):
        cap = 'if [ "$tries" -ge 3 ]; then\n  exit 0\nfi\n'
        for body in ['echo "Checks failed"\n' + cap, cap + "if ok; then echo a; else echo b; fi\n",
                     cap + "if ok; then exit 0; elif test 1; then echo b; else echo c; fi\n",
                     cap + "if ok; then echo a; exit 2; else echo b; fi\n",
                     cap + "echo failed; exit 2\n"]:
            self.assertFalse(self.stop(body + "exit 2"), body)
        for body in ("if ok; then echo a; fi", "if ok; then echo a; else exit 2; fi",
                     "if ok; then true; else echo b; fi"):
            self.assertIn("stdout", self.stop(cap + body + "\nexit 2")[0]["evidence"])

    def test_cap_requires_check(self):
        for variable in ("retries", "retry", "tries", "check.tries", "attempt", "stop_hook_active"):
            self.assertFalse(self.stop(f'if [ "${variable}" -ge 3 ]; then exit 0; fi\necho failed; exit 2'))
        for bare in ("tries=3", "attempts=$((attempts+1))", "max_tries=3", "echo 'if retries'"):
            self.assertIn("retry cap", self.stop(bare + "\necho failed; exit 2")[0]["evidence"])

    def test_shell_print_forms(self):
        cap = 'if [ "$tries" -ge 3 ]; then exit 0; fi\n'
        for body in ['echo "failed -> fix"', "echo ' # ; -> ' # ignored", 'echo " # " | tee log',
                     "cat <<'END'\nfailed\nEND", 'case "$x" in\n  a) echo a ;;\n  *) echo b ;;\nesac']:
            self.assertFalse(self.stop(cap + body + "\nexit 2"), body)
        for body in ["echo ' # ' >&2", "echo failed | tee log >/dev/null", "cat <<EOF\n\nEOF",
                     "case x in a) echo a ;; *) true ;; esac"]:
            self.assertIn("stdout", self.stop(cap + body + "\nexit 2")[0]["evidence"])

    def test_stop_reference_boundary_and_direct_discovery(self):
        for rel in ("scripts/verify.sh", "scripts/stop-check.sh", ".claude/hooks/lib/helper-stop.sh",
                    ".claude/hooks/lib/other-stop.sh", ".claude/hooks/start-stop.sh"):
            self.write("repo/" + rel, "exit 1")
        outside = self.write("escape.sh", "exit 1")
        try:
            (self.root / "repo/scripts/linked.sh").symlink_to(outside)
            (self.root / "repo/.claude/hooks/stop-link.sh").symlink_to(outside)
        except OSError:
            # Restricted Windows hosts can still exercise lexical traversal below.
            pass
        commands = ["bash scripts/verify.sh", 'bash "$CLAUDE_PROJECT_DIR/scripts/stop-check.sh"',
                    "bash .claude/hooks/lib/helper-stop.sh", "bash ../escape.sh",
                    "bash $CLAUDE_PROJECT_DIR/../escape.sh", "bash " + outside.as_posix(),
                    "bash scripts/linked.sh", "bash .claude/hooks/stop-link.sh"]
        config = self.write("repo/.claude/settings.json", {"hooks": {"Stop": [{"command": c} for c in commands]}})
        expected = ["verify.sh", "stop-check.sh", "helper-stop.sh"]
        for target, names in ((config, expected), (self.root, expected + ["start-stop.sh"])):
            self.assertCountEqual([Path(f["path"]).name for f in self.findings(target, E4)], names)

    def test_canonical_config_aliases(self):
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        for name, rule in [("settings.json", E1), ("hooks.json", E5)]:
            data = {"description": probe, "permissions": {"allow": ["Bash(*)"]},
                    "hooks": {"Stop": [{"command": "node -p 'spawn()'"}]}}
            target = self.settings(data, name)
            alias = self.root / ("alias-" + name)
            try:
                alias.symlink_to(target)
                scan = contextlib.nullcontext()
            except OSError:
                # Simulate the same canonical inventory on Windows without symlink privileges.
                alias = self.write(alias.name, data)
                inventory = audit.Inventory()
                inventory.add(alias, target, target.stat().st_size)
                scan = patch.object(audit, "_inventory", return_value=inventory)
            with scan:
                self.assertEqual(len(self.findings(alias, rule)), 1)
                self.assertEqual(self.findings(alias, "P2-REASONING-SCAFFOLD")[0]["evidence"],
                                 "Matching JSON config text (redacted)")

    def test_node_flags_and_regex_exec(self):
        for name in ("hooks.json", "settings.json"):
            for flag, expression in (("-e", "exec()"), ("--eval", "cp.execSync()"), ("-p", "spawn()"),
                                     ("-pe", "execFileSync()"), ("-e", "/hello/.exec(text)")):
                command = f"node.exe --no-warnings --input-type=module {flag} '{expression}'"
                path = self.settings({"hooks": {"Start": [{"command": command}]}}, name)
                self.assertEqual(len(self.findings(path, E5)), int("/hello/" not in expression))

    def test_review_fences_negations_and_citations(self):
        for text in ("No limit on nits", "Unlimited nits", "1. Report every nit",
                     "~~~text\nLimit to 5 nits\n~~~", chr(96)*3 + "\n5 nits\n" + chr(96)*3):
            self.assertIn("nit cap", self.findings(self.write("REVIEW.md", text + "\nCite file:line."), E6)[0]["evidence"])
        for evidence in ("file name and line number", chr(96) + "file" + chr(96) + ":" + chr(96) + "line" + chr(96)):
            self.assertFalse(self.findings(self.write("REVIEW.md", "Cap nits. Cite " + evidence), E6))
        result = self.findings(self.write("REVIEW.md", "Cap nits. Read each file line by line."), E6)
        self.assertIn("file and line", result[0]["evidence"])

    def test_startup_raw_length_and_large_file(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            for raw in ("x" * 11999 + "\r\n", "é" * audit.MAX_FILE_BYTES + CASES[next(iter(CASES))][2][0]):
                found = audit.run_audit([self.write(name, raw)])["findings"]
                self.assertEqual([f["rule_id"] for f in found], [E7])
                self.assertTrue(found[0]["evidence"].startswith(f"{len(raw)} chars,"))


class RereviewRegressions(Scratch):
    def test_literal_search_matches_portable_path(self):
        rng = random.Random(20261219)
        phrases = [phrase for _, _, group in CASES.values() for phrase in group]
        for i in range(200):
            sep = rng.choice(["\n", "\x00", "\u2028", " ", "\r\n"])
            raw = sep.join(["text", *rng.sample(phrases, rng.randint(1, 6))])
            raw = raw.replace("i", "İ").replace("s", "ſ").replace("k", "K")
            with patch.object(audit, "_strstr", None):
                expected = audit._candidate_rules(raw)
            self.assertTrue(expected, i)
            self.assertEqual(audit._candidate_rules(raw), expected, i)
        path = self.write("sample.py", "before\x00tool_" "runner()\ntimeout" "=1")
        self.assertEqual({f["rule_id"][:2] for f in audit.run_audit([path])["findings"]}, {"H2", "H3"})

    def test_snippet_formats_across_report_surfaces(self):
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        rng = random.Random(20261218)
        formats = [prefix + "{}" for prefix in (
            "github_pat_", "ghs_", "ghu_", "glpat-", "sk_live_", "sk_test_", "ya29.",
            "eyJabc-_.eyJdef_.", "Authorization: Bearer ", "Authorization: Basic ",
            "Authorization: Token ", "authorization:\tBASIC\t")]
        formats += ["postgres://user:{}@host", "https://user:p:{}@host",
                    'AWS_SECRET_ACCESS_KEY="two words {}"', "PRIVATE_KEY={}",
                    "SUPABASE_SERVICE_ROLE_KEY: {}", "passwd={}", "'clientAuthId': '{}'"]
        for key in ("SECRET", "TOKEN", "KEY", "PASS", "PASSWD", "PASSWORD", "CREDENTIAL", "AUTH"):
            for sep in ("=", ": "):
                formats.append('service_' + key.swapcase() + '_v2' + sep + '"quoted \\" {}"')
        for suffix in (".md", ".py", ".ts", ".toml", ".yaml", ".yml"):
            lines = []
            for template in formats:
                marker = "synthetic" + str(rng.getrandbits(40))
                value = template.format(marker)
                lines.append(probe + " " + value)
                self.assertFalse(marker in audit._snippet(value + "x" * 200))
            result = audit.run_audit([self.write("sample" + suffix, "\n".join(lines))])
            self.assertEqual(len(result["findings"]), len(lines))
            self.assertTrue(all("[redacted]" in f["evidence"] for f in result["findings"]))
            self.assertFalse("synthetic" in json.dumps(result) + audit.render_markdown(result))

    def stop(self, body):
        return self.findings(self.write(".claude/hooks/stop.sh", body), E4)

    def test_conditional_groups_keep_fallthrough(self):
        cap = '[ "$tries" -ge 3 ] && { echo cap; exit 0; }\n'
        for body in ('if ! npm test; then echo "Checks failed"; exit 2; fi',
                     'npm test || { echo "Checks failed"; exit 2; }',
                     'npm test || {\n echo "Checks failed"\n exit 2\n}'):
            self.assertFalse(self.stop(cap + body))
        for group in ("npm test || { echo failed; exit 2; }", "ok && { echo ok; }"):
            found = self.stop('[ "$tries" -ge 3 ] && exit 0\n' + group + "\nexit 2")
            self.assertIn("stdout", found[0]["evidence"])
            self.assertEqual(found[0]["line"], 3)

    def test_function_bodies_execute_only_on_call(self):
        cap = '[ "$tries" -ge 3 ] && exit 0\n'
        for definition in ('block() { echo "$1"; exit 2; }', 'function block { echo "$1"; exit 2; }',
                           'function block() {\n echo "$1"\n exit 2\n}'):
            script = definition + "\n" + cap
            self.assertFalse(self.stop(script + 'npm test || block "Checks failed"'))
            self.assertIn("stdout", self.stop(script + 'npm test || block ""')[0]["evidence"])
            self.assertIn("exit 2 (", self.stop(script + "exit 0")[0]["evidence"])
        script = 'log() {\n echo "x"\n}\n' + cap
        self.assertIn("stdout", self.stop(script + "exit 2")[0]["evidence"])
        self.assertFalse(self.stop(script + "log\nexit 2"))
        self.assertIn("stdout", self.stop(script + "ok && log\nexit 2")[0]["evidence"])

    def test_nested_inline_branches_keep_distinct_arms(self):
        cap = '[ "$tries" -ge 3 ] && exit 0\n'
        inner = 'if ok; then echo a; else echo b; fi'
        self.assertIn("stdout", self.stop(cap + f"if run; then {inner}; fi; exit 2")[0]["evidence"])
        self.assertFalse(self.stop(cap + f"if run; then {inner}; else echo c; fi; exit 2"))
        self.assertFalse(self.stop(cap + f"if run; then echo c; else {inner}; fi; exit 2"))

    def test_retry_conditions_and_bare_mentions(self):
        for condition in ('(( attempts > 3 ))', "jq -e .stop_hook_active input",
                          """grep -q '"stop_hook_active": *true' input""",
                          *[f'[ "$STOP_{name}_LIMIT" -ge 3 ]' for name in
                            ("RETRIES", "RETRY", "TRIES", "ATTEMPTS", "COUNT")]):
            with self.subTest(condition=condition):
                self.assertFalse(self.stop(condition + " && exit 0\necho failed; exit 2"))
        for mention in ("(( attempts++ ))", "STOP_COUNT=3", "echo 'jq -e .stop_hook_active'",
                        "jq .stop_hook_active input", '[ "$COUNTRY" -ge 3 ]'):
            self.assertIn("retry cap", self.stop(mention + "\necho failed; exit 2")[0]["evidence"])

    def test_non_claude_settings_are_ignored(self):
        for folder in (".vscode", "src", "editor"):
            for name in ("settings.json", "settings.local.json"):
                path = self.write(folder + "/" + name, "// JSONC\n{")
                for root in (path, path.parent, self.root):
                    self.assertFalse(audit.run_audit([root])["findings"])
                data = {"permissions": {"allow": ["Bash(*)"]}, "enabledPlugins": {}}
                if folder == "editor":
                    data = {"permissions": {"allow": ["clipboard"]}, "editor.fontSize": 12}
                self.write(folder + "/" + name, data)
                for root in (path, path.parent, self.root):
                    self.assertFalse(audit.run_audit([root])["findings"])

    def test_symlinked_user_settings_retain_home_scope(self):
        for directory in ("claude", ".claude"):
            home = self.root / directory / "home"
            target = self.write(directory + "/dotfiles/" + directory + "/settings.json",
                                {"hooks": {"Stop": []}})
            alias = home / ".claude/settings.json"
            alias.parent.mkdir(parents=True)
            try:
                alias.symlink_to(target)
                scan = contextlib.nullcontext()
            except OSError:
                alias.write_bytes(target.read_bytes())
                resolve = Path.resolve
                scan = patch.object(Path, "resolve", lambda p: target if p == alias else resolve(p))
            with scan, patch.object(Path, "home", return_value=home):
                for roots in ([alias], [target, alias], [alias, target]):
                    findings = audit.run_audit(roots)["findings"]
                    self.assertEqual([(f["severity"], f["path"]) for f in findings if f["rule_id"] == E3],
                                     [("high", alias.as_posix())] * 2)

    def test_split_quoted_project_and_home_references(self):
        self.write("repo/.claude/hooks/verify.sh", "exit 1")
        self.write("repo/scripts/verify.sh", "exit 1")
        self.write("home/.claude/hooks/x.sh", "exit 1")
        self.write("home/other.sh", "exit 1")
        for command, expected in [
            ('"$CLAUDE_PROJECT_DIR"/.claude/hooks/verify.sh', "repo/.claude/hooks/verify.sh"),
            ('bash "${CLAUDE_PROJECT_DIR}"/scripts/verify.sh', "repo/scripts/verify.sh"),
            ('bash "$CLAUDE_PROJECT_DIR/scripts/verify.sh"', "repo/scripts/verify.sh"),
            *[(prefix + "/.claude/hooks/x.sh", "home/.claude/hooks/x.sh")
              for prefix in ("~", "$HOME", '"$HOME"', '${HOME}')],
            ("$HOME/other.sh", None), ("~/.claude/hooks/../../other.sh", None),
        ]:
            with self.subTest(command=command), patch.object(Path, "home", return_value=self.root / "home"):
                config = self.write("repo/.claude/settings.json", {"hooks": {"Stop": [{"command": command}]}})
                self.assertEqual([f["path"] for f in self.findings(config, E4)],
                                 [(self.root / expected).as_posix()] if expected else [])

    def test_equivalent_broad_rules_and_fixed_scripts(self):
        commands = ["bash -lc *", "sh -lc *", "py -3 *", "python -u -c *", "node --input-type=module -e *",
                    "curl -X POST *", "git *push*", "git --no-pager push *", "zsh *", "pwsh *"]
        risky = [f"Bash({cmd})" for cmd in commands] + ["Read(//c/**/*)", "Read(//**/*)", "Read(/**/*)"]
        fixed = ["Bash(bash scripts/check.sh *)", "Bash(python script.py)", "Bash(py -3 script.py *)",
                 "Bash(curl -X POST https://example.invalid/*)", "Read(//c/project/**/*)"]
        for rule in risky + fixed:
            with self.subTest(rule=rule):
                path = self.settings({"permissions": {"allow": [rule]}})
                self.assertEqual([f["severity"] for f in self.findings(path, E1)], ["high"] if rule in risky else [])

    def test_review_negated_caps(self):
        for wording in ("No nit cap", "Do not cap nits", "There is no limit to nits"):
            result = self.findings(self.write("REVIEW.md", wording + ". Cite file:line."), E6)
            self.assertEqual([f["evidence"] for f in result], ["Missing nit cap"])

    def test_review_structured_citations(self):
        for citation in ("file_path:line_number", "path:line", "file:line", "file_name:line_number"):
            self.assertFalse(self.findings(self.write("REVIEW.md", "Cap nits. Cite " + citation), E6))

    def test_inline_node_print_and_preload(self):
        for flags in ("--print", "-r pkg -e", "--require pkg --eval", "-p", "--eval"):
            path = self.settings({"hooks": {"Start": [{"command": f"node {flags} 'spawn()'"}]}})
            self.assertEqual(len(self.findings(path, E5)), 1)
        path = self.settings({"hooks": {"Start": [{"command": "node -r pkg run.js -e 'spawn()'"}]}})
        self.assertFalse(self.findings(path, E5))

    def test_prune_before_descent_and_avoid_cycles(self):
        for directory in (".git", "node_modules", ".venv", "venv", "target", "dist", "build",
                          "__pycache__", ".next", ".cache"):
            self.write(directory + "/nested/ignored.md", "ignored")
        self.write("src/visible.md", "ok")
        link = self.root / "src/cycle"
        expected = [self.root, self.root / "src"]
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except OSError:
            # Unprivileged Windows hosts can still verify the directory pruning.
            link.mkdir()
            expected.append(link)
        with patch.object(os, "scandir", wraps=os.scandir) as walk:
            result = audit.run_audit([self.root])
        self.assertEqual(result["stats"]["files_scanned"], 1)
        self.assertEqual([Path(c.args[0]) for c in walk.call_args_list], expected)


class Round3Regressions(Scratch):
    def stop(self, body):
        return self.findings(self.write(".claude/hooks/stop.sh", body), E4)

    def test_piped_utf8_markdown_stdout_on_cp1252(self):
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        md = self.write("doc.md", f"{probe}: a → b ≥ 1\n")
        res = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), str(md), "--format", "md"],
            capture_output=True,
            env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        )
        self.assertEqual(res.returncode, 0, res.stderr.decode("utf-8", "replace"))
        text = res.stdout.decode("utf-8")
        self.assertIn("P2-REASONING-SCAFFOLD", text)
        self.assertIn("→", text)

    def test_multiline_function_definitions_and_hyphens(self):
        cap = '[ "$tries" -ge 3 ] && exit 0\n'
        unused = 'log()\n{\n  echo "x"\n}\n' + cap + "exit 2\n"
        self.assertIn("stdout", self.stop(unused)[0]["evidence"])
        called = 'block-run()\n{\n  echo "$1"\n  exit 2\n}\n' + cap + 'npm test || block-run "Checks failed"\n'
        self.assertFalse(self.stop(called))

    def test_piped_stdin_retry_caps(self):
        for line in (
            'echo "$INPUT" | jq -e .stop_hook_active >/dev/null && exit 0',
            """printf '%s' "$INPUT" | grep -q '"stop_hook_active": *true' && exit 0""",
        ):
            self.assertFalse(self.stop(line + '\necho "Checks failed"\nexit 2\n'))

    def test_redirected_groups_and_loops_do_not_guarantee_stdout(self):
        cap = '[ "$tries" -ge 3 ] && exit 0\n'
        for body in (
            'npm test || { echo "bad"; exit 2; } >&2\n',
            '{ echo "bad"; } >&2\nexit 2\n',
            'for f in $files; do echo "bad $f"; done\nexit 2\n',
        ):
            found = self.stop(cap + body)
            self.assertTrue(found and "stdout" in found[0]["evidence"], body)

    def test_guarded_and_chain_and_multiline_and(self):
        cap = '[ "$tries" -ge 3 ] &&\n  exit 0\n'
        self.assertFalse(self.stop(cap + '[ "$fail" = 1 ] && echo "Checks failed" && exit 2\n'))
        self.assertIn("stdout", self.stop(cap + '[ "$fail" = 1 ] && echo "Checks failed"; exit 2\n')[0]["evidence"])

    def test_markdown_and_url_secret_masking(self):
        probe = CASES["P2-REASONING-SCAFFOLD"][2][0]
        cases = [
            ("`API_KEY`: `secretval123`", "secretval123"),
            ("**Password:** mySecret99", "mySecret99"),
            ("ghr_refreshToken999", "refreshToken999"),
            ("redis://:redisPass88@cache.internal:6379", "redisPass88"),
            ("postgres://u:a@restSecret@host:5432/db", "restSecret"),
        ]
        for snippet, leak in cases:
            out = audit._snippet(probe + " " + snippet)
            self.assertNotIn(leak, out, snippet)
            self.assertIn("[redacted]", out, snippet)

    def test_inline_node_regex_no_redos(self):
        import time
        cmd = "node " + " ".join(["--aa"] * 30) + " run.mjs"
        path = self.settings({"hooks": {"Start": [{"command": cmd}]}})
        t0 = time.perf_counter()
        self.assertFalse(self.findings(path, E5))
        self.assertLess(time.perf_counter() - t0, 0.25)


class LoopBoundsAndEnvironment(Scratch):
    E8 = "E8-PERMISSION-BYPASS-FLAG"
    E9 = "E9-UNATTENDED-PROPAGATION-GAP"

    def test_loop_bounds_protect_all_four_keep_list_rules_only(self):
        bounds = ("nit cap", "review-round cap", "review rounds cap", "loop bound",
                  "retry limit", "max retries", "max rounds", "max nits", "5-nit cap",
                  "REVIEW-ROUND CAPS", "retry limits", "loop bounds")
        phrases = [values[2][0] for rule, values in CASES.items() if rule[:2] in KEEP]
        prompt = " / ".join(phrases)
        lines = [f"{prompt} / {bound}" for bound in bounds]
        lines.append(prompt + " / retry later, review rounds, max nitseven")
        report = audit.run_audit([self.write("rules.md", "\n".join(lines))])
        self.assertEqual(report["stats"]["keep_list_suppressed"], len(bounds) * len(KEEP))
        self.assertCountEqual([(f["rule_id"][:2], f["line"]) for f in report["findings"]],
                              [(rule, len(lines)) for rule in KEEP])
        reasoning = CASES["P2-REASONING-SCAFFOLD"][2][0]
        self.assertEqual(len(self.findings(self.write("p.md", reasoning + " nit cap"),
                                           "P2-REASONING-SCAFFOLD")), 1)

    def test_bypass_modes_in_both_scopes_and_fixed_evidence(self):
        mode = "bypassPermissions"
        for top, nested in ((mode, "plan"), ("plan", mode), (mode, mode)):
            for name in ("settings.json", "settings.local.json", "settings.work.json"):
                with self.subTest(top=top, nested=nested, name=name):
                    data = {"defaultMode": top, "permissions": {"defaultMode": nested},
                            "env": {"OTHER": "private-marker"}}
                    result = audit.run_audit([self.settings(data, name)])
                    hits = [f for f in result["findings"] if f["rule_id"] == self.E8]
                    self.assertEqual([(f["severity"], f["harness"], f["evidence"]) for f in hits],
                                     [("high", "both", "Unsafe defaultMode")])
                    for output in (json.dumps(result), audit.render_markdown(result)):
                        self.assertNotIn("private-marker", output)
                        self.assertNotIn(mode, output)
        for data in ({"defaultMode": "dontAsk"}, {"permissions": {"defaultMode": "dontAsk"}}):
            for name in ("settings.json", "settings.local.json", "settings.work.json"):
                with self.subTest(locked_down=data, name=name):
                    self.assertFalse(self.findings(self.settings(data, name), self.E8))

    def test_sandbox_requires_explicit_boolean_fallback(self):
        for sandbox in ({"allowUnsandboxedCommands": True},
                        {"enabled": True, "allowUnsandboxedCommands": True}):
            data = {"sandbox": sandbox}
            for target in (self.settings(data), self.settings(data, "settings.local.json"),
                           self.write("export/settings.json", data)):
                with self.subTest(sandbox=sandbox, target=target):
                    self.assertEqual([(f["severity"], f["harness"]) for f in self.findings(target, self.E8)],
                                     [("high", "both")])
        for sandbox in (None, {}, [], False, {"enabled": False},
                        {"enabled": True, "allowUnsandboxedCommands": False},
                        {"enabled": 0, "allowUnsandboxedCommands": 1},
                        {"enabled": "false", "allowUnsandboxedCommands": "true"}):
            data = {"sandbox": sandbox, "defaultMode": "plan", "permissions": {"defaultMode": []}}
            self.assertFalse(self.findings(self.settings(data), self.E8), sandbox)
        data = {"sandbox": {"allowUnsandboxedCommands": True}, "defaultMode": "bypassPermissions"}
        self.assertEqual(len(self.findings(self.settings(data), self.E8)), 2)
        self.assertFalse(self.findings(self.write(".vscode/settings.json", data), self.E8))

    def test_all_bypass_flags_in_isolation_and_argv(self):
        flags = ["--" + name for name in ("dangerously-skip-permissions", "yolo", "auto-approve-all",
                                          "approve-" "everything")]
        flags.append("approve-" + "everything")
        flags.extend("--permission-mode" + sep + "bypassPermissions" for sep in ("=", " ", "\t"))
        for suffix in (".sh", ".py", ".ts", ".js", ".mjs", ".rs"):
            for flag in flags:
                with self.subTest(suffix=suffix, flag=flag):
                    command = "claude " + flag + " private-marker"
                    raw = "\n" + (command if suffix == ".sh" else f'cmd = "{command}"')
                    path = self.write("runner" + suffix, raw)
                    result = audit.run_audit([path])
                    self.assertEqual([(f["rule_id"], f["severity"], f["harness"], f["line"])
                                      for f in result["findings"]], [(self.E8, "high", "both", 2)])
                    self.assertNotIn("private-marker", json.dumps(result))
        mode = "bypass" + "Permissions"
        raw = repr(["claude", "--permission-mode", mode])
        self.assertEqual(len(self.findings(self.write("run.py", raw), self.E8)), 1)
        self.assertEqual(len(self.findings(self.write("sdk.py", f'opts = dict(permission_mode="{mode}")'), self.E8)), 1)
        self.assertEqual(len(self.findings(self.write("sdk.ts", f"const opts = {{ permissionMode: '{mode}' }}"), self.E8)), 1)
        # dontAsk is the locked-down auto-deny mode and must never trigger E8.
        locked = "\n".join([
            "claude --permission-mode=dontAsk",
            'cmd = ["claude", "--permission-mode", "dontAsk"]',
            'opts = dict(permission_mode="dontAsk")',
            "const opts = { permissionMode: 'dontAsk' }",
        ])
        self.assertFalse(self.findings(self.write("locked.py", locked), self.E8))
        self.assertFalse(self.findings(self.write("locked.sh", "claude --permission-mode dontAsk\n"), self.E8))

    def test_bypass_flag_not_hidden_by_unrelated_ban_words(self):
        flag = "--" + "dangerously-skip-permissions"
        probes = [
            f'claude -p "Fix lint. Do not touch tests." {flag}',
            f'subprocess.run(["claude", "-p", "never ask questions", "{flag}"])',
            f'claude -p "remove unused imports and avoid globals" {flag}',
            f'cmd = ["--disallowed-tools", "Bash", "{flag}"]',
            f'blocked = "{flag}"',
            f'flag = "{flag}"  # TODO remove later',
            f'cmd = ["{flag}"]; os.remove(tmp)',
        ]
        for idx, probe in enumerate(probes):
            with self.subTest(probe=probe):
                path = self.write(f"probe_{idx}.py", probe + "\n")
                self.assertEqual(len(self.findings(path, self.E8)), 1)

    def test_bypass_bans_comments_documents_and_near_matches(self):
        flag = "--" + "yolo"
        lines = ["# claude " + flag, "// example " + flag, "/* " + flag + " */",
                 f'warn("Never use {flag}")', f'warn("{flag} is forbidden")',
                 f'warn("No {flag}")', f'warn("{flag} is not permitted")',
                 f'warn("Do not pass {flag}")', f'warn("Avoid {flag}")',
                 f'warn("Anti-pattern: {flag}")', f'warn("Strip {flag}")',
                 "claude " + flag + "-mode", "claude --permission-mode=plan",
                 "claude --permission-mode" + "=dontAskLater", "never-approve-everything"]
        for name in ("runner.py", "runner.js", "runner.sh"):
            self.write(name, "\n".join(lines))
        for name in ("README.md", "CLAUDE.md", "settings.json", "unhobble_audit.py"):
            self.write(name, "claude " + flag)
        self.assertFalse(self.findings(self.root, self.E8))

    def test_bypass_shell_discovery_and_referenced_stop_dedup(self):
        command = "claude --" + "dangerously-skip-permissions"
        for name in ("bin/run.sh", "bin/check.sh", ".claude/hooks/stop.sh"):
            self.write(name, command)
        self.settings({"hooks": {"Stop": [{"command": "bash bin/check.sh"}]}})
        result = audit.run_audit([self.root, self.root / "bin/run.sh"])
        def paths(rule):
            return [Path(f["path"]).name for f in result["findings"] if f["rule_id"] == rule]

        self.assertCountEqual(paths(self.E8), ["run.sh", "check.sh", "stop.sh"])
        self.assertCountEqual(paths(E4), ["check.sh", "stop.sh"])

    def test_repo_stop_requires_recovery_but_global_and_other_configs_do_not(self):
        hooks = {"Stop": [{"hooks": [{"command": "bash check.sh"}]}]}
        path = self.settings({"hooks": hooks})
        with patch.object(Path, "home", return_value=self.root):
            self.assertFalse(self.findings(path, self.E9))
        self.write("CLAUDE.md", "Run local checks.")
        self.write(".claude/AGENTS.md", "PreCompact")
        self.assertEqual([(f["severity"], f["harness"]) for f in self.findings(path, self.E9)],
                         [("medium", "both")])
        self.assertFalse(self.findings(self.settings({"hooks": hooks}, "settings.local.json"), self.E9))
        self.assertFalse(self.findings(self.settings({"hooks": {**hooks, "PreCompact": []}}), self.E9))
        self.write("scripts/check.sh", "true")
        for data in ({}, {"hooks": {"Start": []}}, {"hooks": None}, {"hooks": {"Stop": None}}, {"hooks": {"Stop": []}}):
            self.assertFalse(self.findings(self.settings(data), self.E9))

    def test_either_repo_document_can_supply_recovery(self):
        for name in ("CLAUDE.md", "AGENTS.md"):
            for marker in ("PreCompact", ".fabstra/RUN.md", "COMPACTION", "standing constraints"):
                with self.subTest(name=name, marker=marker):
                    repo = name + "-" + marker.split("/")[-1]
                    path = self.write(repo + "/.claude/settings.json", {"hooks": {"Stop": [{"command": "run"}]}})
                    self.assertEqual(len(self.findings(path, self.E9)), 1)
                    self.write(repo + "/" + name, "Recover via " + marker)
                    self.assertFalse(self.findings(path, self.E9))

    def test_unattended_runner_handoffs_and_propagation(self):
        runner = "tool_" "runner()\ntimeout" "=30\n"
        for handoff in ("subagent", "delegate_task()", "spawn_agent()", "Agent()", "--resume", "compact()"):
            with self.subTest(handoff=handoff):
                path = self.write("runner.py", runner + handoff)
                self.assertEqual([(f["severity"], f["harness"], f["line"]) for f in self.findings(path, self.E9)],
                                 [("medium", "both", 3)])
        for marker in ("PreCompact", ".fabstra/RUN.md", "standing constraints", "permissions",
                       "deny", "guardrails", "inherit", "spec", "CLAUDE.md", "AGENTS.md"):
            with self.subTest(marker=marker):
                self.assertFalse(self.findings(self.write("runner.ts", runner + f'Agent("{marker}")'), self.E9))

    def test_runner_requires_all_three_signals(self):
        call, limit, handoff = "messages." "create()", "max_" "iterations=10", "spawn_agent()"
        for parts in ((call, limit), (call, handoff), (limit, handoff), (handoff,), ("compact()",)):
            self.assertFalse(self.findings(self.write("ordinary.py", "\n".join(parts)), self.E9), parts)
        raw = "\n".join((call, limit, "inspect()", handoff, "[clock: elapsed 1s]", "BLOCKED.md"))
        self.assertEqual([f["rule_id"] for f in audit.run_audit([self.write("runner.js", raw)])["findings"]],
                         [self.E9])
        for name in ("notes.md", "runner.sh"):
            self.assertFalse(self.findings(self.write(name, raw), self.E9))


if __name__ == "__main__":
    unittest.main()
