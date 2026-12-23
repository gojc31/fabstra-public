"""Regression tests for scripts/install-user-skills.{ps1,sh} local overrides."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
PS1_SCRIPT = REPO_ROOT / "scripts" / "install-user-skills.ps1"
SH_SCRIPT = REPO_ROOT / "scripts" / "install-user-skills.sh"

_WIN_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0


def _find_bash() -> str | None:
    for candidate in (
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
    ):
        if Path(candidate).is_file():
            return candidate
    return shutil.which("bash")


def _run_ps1(home: Path, *extra_args: str) -> subprocess.CompletedProcess[str]:
    ps = shutil.which("powershell.exe") or shutil.which("powershell")
    if not ps:
        pytest.skip("powershell not available")
    return subprocess.run(
        [
            ps,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(PS1_SCRIPT),
            "-Home",
            str(home),
            *extra_args,
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        creationflags=_WIN_FLAGS,
        check=False,
    )


def _run_sh(home: Path, *extra_args: str) -> subprocess.CompletedProcess[str]:
    bash = _find_bash()
    if not bash:
        pytest.skip("bash not available")
    return subprocess.run(
        [bash, str(SH_SCRIPT), "--home", str(home), *extra_args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        creationflags=_WIN_FLAGS,
        check=False,
    )


def test_ps1_empty_and_cache_only_override_does_not_delete_installed_skill(tmp_path: Path) -> None:
    if sys.platform != "win32":
        pytest.skip("PowerShell 5.1 test runs on Windows")

    # Initial clean install
    first = _run_ps1(tmp_path)
    assert first.returncode == 0, first.stderr
    installed = tmp_path / ".claude" / "skills" / "harden" / "SKILL.md"
    assert installed.is_file()
    original_text = installed.read_text(encoding="utf-8")

    # Empty override dir must warn and fall back to repo copy (never delete installed skill)
    override_dir = tmp_path / ".fabstra-local" / "skills" / "harden"
    override_dir.mkdir(parents=True)
    second = _run_ps1(tmp_path)
    assert second.returncode == 0, second.stderr
    assert "empty local override ignored for harden" in second.stdout
    assert installed.is_file()
    assert installed.read_text(encoding="utf-8") == original_text

    # Cache-only override dir (__pycache__) must also be ignored
    cache_dir = override_dir / "__pycache__"
    cache_dir.mkdir()
    (cache_dir / "junk.pyc").write_bytes(b"\x00\x01")
    third = _run_ps1(tmp_path)
    assert third.returncode == 0, third.stderr
    assert "empty local override ignored for harden" in third.stdout
    assert installed.is_file()
    assert installed.read_text(encoding="utf-8") == original_text


def test_ps1_valid_local_override_wins_across_claude_gemini_and_agents(tmp_path: Path) -> None:
    if sys.platform != "win32":
        pytest.skip("PowerShell 5.1 test runs on Windows")

    override_dir = tmp_path / ".fabstra-local" / "skills" / "harden"
    override_dir.mkdir(parents=True)
    (override_dir / "SKILL.md").write_text("# custom local harden\n", encoding="utf-8")

    res = _run_ps1(tmp_path, "-SyncAntigravity")
    assert res.returncode == 0, res.stderr
    assert "harden (local override)" in res.stdout
    for target in (
        tmp_path / ".claude" / "skills" / "harden" / "SKILL.md",
        tmp_path / ".gemini" / "config" / "skills" / "harden" / "SKILL.md",
        tmp_path / ".agents" / "skills" / "harden" / "SKILL.md",
    ):
        assert target.is_file(), f"missing {target}"
        assert target.read_text(encoding="utf-8") == "# custom local harden\n"


def test_sh_local_override_parity_and_empty_override_guard(tmp_path: Path) -> None:
    # 1. Valid local override works across .claude, .gemini, and .agents
    override_dir = tmp_path / ".fabstra-local" / "skills" / "harden"
    override_dir.mkdir(parents=True)
    (override_dir / "SKILL.md").write_text("# custom sh local harden\n", encoding="utf-8")

    res = _run_sh(tmp_path, "--sync-antigravity")
    assert res.returncode == 0, res.stderr
    assert "harden (local override)" in res.stdout
    for target in (
        tmp_path / ".claude" / "skills" / "harden" / "SKILL.md",
        tmp_path / ".gemini" / "config" / "skills" / "harden" / "SKILL.md",
        tmp_path / ".agents" / "skills" / "harden" / "SKILL.md",
    ):
        assert target.is_file(), f"missing {target}"
        assert target.read_text(encoding="utf-8") == "# custom sh local harden\n"

    # 2. Replacing override with empty / __pycache__-only folder falls back safely instead of deleting
    (override_dir / "SKILL.md").unlink()
    cache_dir = override_dir / "__pycache__"
    cache_dir.mkdir()
    (cache_dir / "junk.pyc").write_bytes(b"\x00\x01")

    res2 = _run_sh(tmp_path, "--sync-antigravity")
    assert res2.returncode == 0, res2.stderr
    assert "empty local override ignored for harden" in res2.stdout
    repo_text = (REPO_ROOT / "user-skills" / "skills" / "harden" / "SKILL.md").read_text(encoding="utf-8")
    for target in (
        tmp_path / ".claude" / "skills" / "harden" / "SKILL.md",
        tmp_path / ".gemini" / "config" / "skills" / "harden" / "SKILL.md",
        tmp_path / ".agents" / "skills" / "harden" / "SKILL.md",
    ):
        assert target.is_file(), f"deleted {target}"
        assert target.read_text(encoding="utf-8") == repo_text


def test_sh_skip_skills_parity_with_ps1(tmp_path: Path) -> None:
    # 1. Default run skips auto-orchestrate and honors .fabstra-local/skip-skills.txt across all targets
    local_dir = tmp_path / ".fabstra-local"
    local_dir.mkdir(parents=True)
    (local_dir / "skip-skills.txt").write_text("# comment\n\nharden\r\n", encoding="utf-8")

    res = _run_sh(tmp_path, "--sync-antigravity")
    assert res.returncode == 0, res.stderr
    for skipped in ("auto-orchestrate", "harden"):
        for root in (
            tmp_path / ".claude" / "skills",
            tmp_path / ".gemini" / "config" / "skills",
            tmp_path / ".agents" / "skills",
        ):
            assert not (root / skipped).exists(), f"should have skipped {root / skipped}"
    assert (tmp_path / ".claude" / "skills" / "why" / "SKILL.md").is_file()

    # 2. --sync-neon-agents enables auto-orchestrate while still honoring skip-skills.txt
    res2 = _run_sh(tmp_path, "--sync-antigravity", "--sync-neon-agents")
    assert res2.returncode == 0, res2.stderr
    assert (tmp_path / ".claude" / "skills" / "auto-orchestrate" / "SKILL.md").is_file()
    assert (tmp_path / ".gemini" / "config" / "skills" / "auto-orchestrate" / "SKILL.md").is_file()
    assert not (tmp_path / ".claude" / "skills" / "harden").exists()
