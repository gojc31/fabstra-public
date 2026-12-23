"""Launch the fail-closed wrapper with project Python and plain .env values, without uv."""

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def fast_launch(argv, *, root=ROOT, environ=None):
    """Return the shared direct-venv command and environment; inherited values win, including empty ones.

    The project's .env consists of plain KEY=VALUE assignments. Values remain data: no shell execution,
    interpolation, or quote interpretation. uv's venv PATH and VIRTUAL_ENV are retained explicitly.
    """
    root = Path(root).resolve()
    environment = dict(os.environ if environ is None else environ)
    for number, line in enumerate((root / ".env").read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, separator, value = line.partition("=")
        name = name.strip()
        if not separator or not _NAME.fullmatch(name):
            raise ValueError(f"invalid .env assignment on line {number}")
        environment.setdefault(name, value.strip())
    venv = root / ".venv"
    scripts = str(venv / "Scripts")
    environment["VIRTUAL_ENV"] = str(venv)
    path = environment.get("PATH", "")
    if path.split(os.pathsep, 1)[0] != scripts:
        environment["PATH"] = scripts + (os.pathsep + path if path else "")
    command = [str(venv / "Scripts" / "python.exe"), str(root / "jc" / "jev_launch.py"), *argv]
    return command, environment


def main(argv=None, *, root=ROOT):
    """Apply the shared environment, then call jev_goal in this process (no second Python startup)."""
    argv = sys.argv[1:] if argv is None else argv
    _, environment = fast_launch(argv, root=root)
    os.environ.update(environment)
    utf8 = environment.get("PYTHONUTF8") == "1"
    ioencoding = environment.get("PYTHONIOENCODING")
    if utf8 or ioencoding:
        encoding, _, errors = (ioencoding or "").partition(":")
        encoding = encoding or ("utf-8" if utf8 else None)
        errors = errors or ("strict" if ioencoding else "surrogateescape")
        for name, stream in (("stdin", sys.stdin), ("stdout", sys.stdout), ("stderr", sys.stderr)):
            reconfigure = getattr(stream, "reconfigure", None)
            if reconfigure is not None:
                reconfigure(encoding=encoding, errors="backslashreplace" if name == "stderr" else errors)
    # PYTHONPATH from .env was not present during Python startup. Match its normal position after
    # the script directory, and resolve relative/empty entries against the project root.
    pythonpath = environment.get("PYTHONPATH")
    if pythonpath is not None:
        paths = [str((Path(root) / entry).resolve()) for entry in pythonpath.split(os.pathsep)]
        sys.path[1:1] = [path for path in paths if path not in sys.path]
    from jev_goal import main as goal_main

    return goal_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
