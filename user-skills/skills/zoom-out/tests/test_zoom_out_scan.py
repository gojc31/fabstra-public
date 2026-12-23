import datetime as dt
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import zoom_out_scan as zos  # noqa: E402
import zoom_out_weekly as zow  # noqa: E402


class TestZoomOutScan(unittest.TestCase):
    def test_redacts_secrets(self) -> None:
        raw = (
            "use key " + "sk" + "-proj-ABCDEF1234567890abcdef and token " + "ghp" + "_1234567890abcdefghij123456 "
            "plus " + "Bearer " + "eyJ" + "hbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc123def456ghi789 "
            "and api_key=mySuperSecretKeyValue123456"
        )
        cleaned = zos.redact_secrets(raw)
        self.assertNotIn("sk" + "-proj-ABCDEF", cleaned)
        self.assertNotIn("ghp" + "_1234567890", cleaned)
        self.assertNotIn("eyJhbGciOiJIUzI1NiJ9", cleaned)
        self.assertNotIn("mySuperSecretKeyValue123456", cleaned)
        self.assertIn("[REDACTED_API_KEY]", cleaned)
        self.assertIn("[REDACTED_GH_TOKEN]", cleaned)

    def test_filters_boilerplate_and_unwraps_user_request(self) -> None:
        self.assertFalse(zos.is_genuine_user_prompt("[T3 Code: the agent in T3 thread 'x' sent this]"))
        self.assertFalse(zos.is_genuine_user_prompt("Delegated task node:delegated-task:abc"))
        self.assertFalse(zos.is_genuine_user_prompt("This session is being continued from a previous conversation"))
        self.assertFalse(zos.is_genuine_user_prompt("<task-notification><summary>done</summary></task-notification>"))
        self.assertTrue(zos.is_genuine_user_prompt("Can we consolidate the three Airlock repos?"))

        wrapped = "<t3_code_instructions>rules</t3_code_instructions>\n<user_request>\neli5\n</user_request>"
        self.assertEqual(zos.unwrap_user_text(wrapped), "eli5")

    def test_t3_sqlite_extraction_skips_delegated_and_notifications(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            client = root / "ClientA"
            client.mkdir()
            db_path = root / "statev2.sqlite"

            con = sqlite3.connect(db_path)
            con.executescript(
                """
                CREATE TABLE projection_projects (project_id TEXT, title TEXT, workspace_root TEXT, deleted_at TEXT);
                CREATE TABLE orchestration_v2_projection_threads (thread_id TEXT, project_id TEXT, title TEXT, deleted_at TEXT);
                CREATE TABLE orchestration_v2_projection_subagents (child_thread_id TEXT);
                CREATE TABLE orchestration_v2_projection_messages (message_id TEXT, thread_id TEXT, role TEXT, created_at TEXT, payload_json TEXT);
                """
            )
            con.execute(
                "INSERT INTO projection_projects VALUES (?, ?, ?, NULL)",
                ("p0", "ParentHome", str(root)),
            )
            con.execute(
                "INSERT INTO projection_projects VALUES (?, ?, ?, NULL)",
                ("p1", "ClientA", str(client)),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_threads VALUES (?, ?, ?, NULL)",
                ("t-parent", "p0", "Unrelated Parent Thread"),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_threads VALUES (?, ?, ?, NULL)",
                ("t-human", "p1", "Main ClientA Thread"),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_threads VALUES (?, ?, ?, NULL)",
                ("t-child", "p1", "Delegated Worker"),
            )
            con.execute("INSERT INTO orchestration_v2_projection_subagents VALUES (?)", ("t-child",))

            now = dt.datetime(2026, 12, 10, 2, 0, tzinfo=dt.timezone.utc)
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m0", "t-parent", "2026-12-09T10:00:00Z", json.dumps({"text": "Parent noise", "createdBy": "user", "creationSource": "web"})),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m1", "t-human", "2026-12-09T10:00:00Z", json.dumps({"text": "Fix proposal send status", "createdBy": "user", "creationSource": "web"})),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m2", "t-human", "2026-12-09T11:00:00Z", json.dumps({"text": "Delegated completion", "createdBy": "agent", "creationSource": "server", "delegatedCompletion": True})),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m2b", "t-human", "2026-12-09T11:30:00Z", json.dumps({"text": "Durable wake from peer agent", "createdBy": "agent", "creationSource": "server"})),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m3", "t-human", "2026-12-09T12:00:00Z", json.dumps({"text": "PR watch stopped", "createdBy": "agent", "creationSource": "server", "notification": {"kind": "pr"}})),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m4", "t-child", "2026-12-09T13:00:00Z", json.dumps({"text": "Subagent task prompt"})),
            )
            con.execute(
                "INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, 'user', ?, ?)",
                ("m5", "t-human", "2026-08-01T10:00:00Z", json.dumps({"text": "Very old prompt outside window"})),
            )
            con.commit()
            con.close()

            prompts, meta = zos.extract_t3_prompts(client, db_path, now - dt.timedelta(days=60))
            self.assertTrue(meta["available"])
            self.assertEqual(len(prompts), 1)
            self.assertEqual(prompts[0]["text"], "Fix proposal send status")

    def test_claude_jsonl_and_sprawl_and_keeplist_readonly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            client = root / "DemoClient"
            client.mkdir()

            # Write AGENTS.md with keep-list rule
            (client / "AGENTS.md").write_text(
                "# DemoClient\n- **Hard rule: never run token:rotate in prod.**\n- Normal info line.\n",
                encoding="utf-8",
            )
            # Create two overlapping folders + one git repo + one loose file
            (client / "airlock-demo").mkdir()
            (client / "airlock-backup-2026-10-01").mkdir()
            repo = client / "airlock-app"
            repo.mkdir()
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
            (repo / "README.md").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True)
            (client / "notes.docx").write_text("loose", encoding="utf-8")

            # Create fake Claude JSONL project dir
            claude_dir = root / "claude_projects" / "c--Users-you-DemoClient"
            claude_dir.mkdir(parents=True)
            now = dt.datetime.now(tz=dt.timezone.utc)
            ts = now.isoformat()
            lines = [
                json.dumps({"type": "user", "timestamp": ts, "message": {"content": "Why do we have 3 airlock folders?"}}),
                json.dumps({"type": "user", "timestamp": ts, "isMeta": True, "message": {"content": "Meta prompt"}}),
                json.dumps({"type": "user", "timestamp": ts, "message": {"content": [{"type": "tool_result", "content": "ok"}]}}),
            ]
            (claude_dir / "sess1.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

            before_entries = sorted(p.name for p in client.iterdir())
            report = zos.build_report(
                target_path=client,
                days=60,
                max_prompts=50,
                use_t3=False,
                use_claude=True,
                claude_projects_dir=root / "claude_projects",
                now=now,
            )
            after_entries = sorted(p.name for p in client.iterdir())
            self.assertEqual(before_entries, after_entries, "Scanner must stay strictly read-only")

            self.assertEqual(len(report["keep_list"]), 1)
            self.assertIn("never run token:rotate", report["keep_list"][0]["rule"])
            self.assertEqual(len(report["sprawl"]["repos"]), 1)
            self.assertIn("airlock", report["sprawl"]["overlap_clusters"])
            self.assertEqual(len(report["sprawl"]["overlap_clusters"]["airlock"]), 3)
            self.assertEqual(report["sprawl"]["loose_root_files"], 1)
            self.assertEqual(len(report["prompts"]), 1)
            self.assertIn("3 airlock folders", report["prompts"][0]["text"])

            md = zos.render_markdown(report)
            self.assertIn("## 1. Client Keep-List", md)
            self.assertIn("airlock-app", md)

    def test_weekly_portfolio_deltas_and_html_output(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            c1 = root / "ClientA"
            c1.mkdir()
            (c1 / "worktrees" / "app" / "wt1").mkdir(parents=True)
            (c1 / "worktrees" / "app" / "wt2").mkdir(parents=True)
            (c1 / "stray.mp4").write_bytes(b"0" * 1024)

            state_file = root / "state.json"
            html_file = root / "weekly.html"
            rc = zow.main(
                [
                    "--base-dir",
                    str(root),
                    "--clients",
                    "ClientA",
                    "--state",
                    str(state_file),
                    "--save-state",
                    "--html-out",
                    str(html_file),
                    "--t3-db",
                    str(root / "missing.sqlite"),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(state_file.is_file())
            self.assertTrue(html_file.is_file())
            html_text = html_file.read_text(encoding="utf-8")
            self.assertIn("ClientA", html_text)
            self.assertIn("var(--card)", html_text)

            # Add one more worktree and verify delta (+1)
            (c1 / "worktrees" / "app" / "wt3").mkdir(parents=True)
            rc2 = zow.main(
                [
                    "--base-dir",
                    str(root),
                    "--clients",
                    "ClientA",
                    "--state",
                    str(state_file),
                    "--html-out",
                    str(html_file),
                    "--t3-db",
                    str(root / "missing.sqlite"),
                ]
            )
            self.assertEqual(rc2, 0)
            self.assertIn("3 (+1)", html_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
