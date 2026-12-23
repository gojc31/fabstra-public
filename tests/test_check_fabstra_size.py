"""The size caps count the committed (LF) text, so a Windows CRLF checkout does not fail them."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check-fabstra.py"
spec = importlib.util.spec_from_file_location("check_fabstra", SCRIPT)
check_fabstra = importlib.util.module_from_spec(spec)
sys.modules["check_fabstra"] = check_fabstra
spec.loader.exec_module(check_fabstra)


def test_size_ignores_crlf_checkout(tmp_path: Path) -> None:
    lf, crlf = tmp_path / "lf.md", tmp_path / "crlf.md"
    lf.write_bytes(b"one\ntwo\n")
    crlf.write_bytes(b"one\r\ntwo\r\n")
    assert check_fabstra.size(lf) == check_fabstra.size(crlf) == 8


def test_size_still_counts_real_text(tmp_path: Path) -> None:
    p = tmp_path / "big.md"
    p.write_bytes(b"x" * 6801 + b"\r\n")
    assert check_fabstra.size(p) == 6802


def test_size_missing_file(tmp_path: Path) -> None:
    assert check_fabstra.size(tmp_path / "nope.md") is None
