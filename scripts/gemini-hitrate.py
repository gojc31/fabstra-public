"""Total the Gemini / Helium / Hydrogen hit-rate counts logged in FabStra RUN.md files.

One record per line (pro-consult.md, "Handling the answer"): a line whose first
token, after optional indentation and an optional `- ` or `* ` list marker, is
`seat=gemini`, `seat=helium`, `seat=hydrogen`, or a T3 seat (below), and which ends with `leads=<n> real=<m>`: n
items raised, m items the lead verified and used. Lines that mention seat=
anywhere else are not records; counts on a following line are not joined.
This script reads logbooks and writes nothing.

A launch the paid Gemini API answered (Carbon, Helium, or Hydrogen; geminipro sends
briefs to the API first since 2026-11-18) carries the whitespace-delimited
token `via=api` anywhere after the seat token:
`seat=<gemini|helium|hydrogen> mode=<m> via=api <free text> leads=<n> real=<m>`.
A record with `via=app`, no `via=` token, or any other `via=<x>` token is an
app launch. The seat names the model that answered (`seat=gemini` for Neon/Carbon,
`seat=helium` for Helium, `seat=hydrogen` for Hydrogen). App and API launches are separate rows
(`via` = app | api); the totals cover every row.

A record may also carry the whitespace-delimited token `model=<name>` anywhere
after the seat token (same rule as `via=`; name is lower-case [a-z0-9.-]+,
e.g. neon, carbon, helium, hydrogen):
`seat=gemini mode=review via=api model=neon review-r1 41 s ok leads=4 real=1`.
The canonical value is the API id geminipro's status line reports
(gemini-4-neon, gemini-4-carbon, gemini-helium, gemini-4-hydrogen). Rows group on that id,
folding the short names: neon and gemini-neon -> gemini-4-neon; carbon and
gemini-carbon -> gemini-4-carbon; helium and gemini-4-helium -> gemini-helium;
hydrogen -> gemini-4-hydrogen. Any other well-formed name stays as written.
A record with no such token (every line logged before the token existed), or
one whose token is not a whole lower-case token, gets model `-` (unknown).
Each model is its own row (`model` column after `via`); totals cover every row.

T3 runs log their Antigravity seats as `seat=agy-gemini-t3` (Gemini consults
and checks) and `seat=agyseat-t3` (Reviewer AG), in the same form (t3-code.md,
"Antigravity in T3"). They are rows with `via` = t3, in the same totals. An
`agyseat-t3` record with no mode= token is mode `review`. Their
`dispatch=<k>/<cap>` line, written before a launch, is not a result: a T3 line
with a dispatch= token and no terminal counts is not a record.

    python scripts/gemini-hitrate.py [PATH ...] [--json]

PATH is a folder (scans its .fabstra/RUN*.md) or a file. With no PATH it scans
<home>/.fabstra/RUN*.md, <home>/*/.fabstra/RUN*.md and D:/*/.fabstra/RUN*.md
(one-level globs, never recursive; an absent D:/ is skipped). The env var
GEMINI_HITRATE_ROOTS (os.pathsep-separated folders) replaces those defaults;
each root is scanned as <root>/.fabstra/RUN*.md and <root>/*/.fabstra/RUN*.md.

Per seat+mode+via+model: launches = scored + unscored + invalid + skipped.
  skipped  - `skipped:` directly after the mode=<m> token, or after a T3 seat token (a launch, never summed)
  scored   - terminal counts present and real <= leads (summed)
  invalid  - terminal counts present and real > leads (counted, not summed)
  unscored - no `leads=<n> real=<m>` pair at the end of the line
A file that cannot be read is skipped and counted as unreadable.
Exit 0 normally; exit 2 when a PATH given on the command line does not exist;
exit 64 on a usage error (unknown option).
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

# A record starts with seat=<name> as its first token, after optional
# indentation and an optional "- " / "* " list marker; any other line is not a record.
RECORD_RE = re.compile(r"^\s*(?:[-*]\s+)?seat=(gemini|helium|hydrogen|agy-gemini-t3|agyseat-t3)(?=\s|$)(.*)$")
# the T3 (Antigravity) seats and the mode of a record that names none
T3_SEATS = {"agy-gemini-t3": "unknown", "agyseat-t3": "review"}
# the T3 pre-launch line: `dispatch=<k>/<cap>`
DISPATCH_RE = re.compile(r"(?:^|\s)dispatch=\d")
# the record's first mode= token; `skipped:` counts only as the very next token
MODE_RE = re.compile(r"(?:^|\s)mode=([A-Za-z0-9_-]+)(\s+skipped:)?")
# the terminal count pair: the last thing on the line (optional unique=<u> after real=<m>, trailing whitespace allowed)
COUNTS_RE = re.compile(r"(?:^|\s)leads=(\d+)\s+real=(\d+)(?:\s+unique=(\d+))?\s*$")
# an API-backup launch: the exact token via=api anywhere after the seat token
VIA_RE = re.compile(r"(?:^|\s)via=api(?=\s|$)")
# the answering model: the first whole model=<name> token after the seat token
MODEL_RE = re.compile(r"(?:^|\s)model=([a-z0-9.-]+)(?=\s|$)")
# short model names fold to the canonical API id geminipro reports
MODEL_ALIASES = {
    "neon": "gemini-4-neon", "gemini-neon": "gemini-4-neon",
    "carbon": "gemini-4-carbon", "gemini-carbon": "gemini-4-carbon",
    "helium": "gemini-helium", "gemini-4-helium": "gemini-helium",
    "hydrogen": "gemini-4-hydrogen",
}
COUNT_KEYS = ("launches", "scored", "unscored", "invalid", "skipped", "leads", "real")
UNIQUE_KEYS = ("unique_scored", "unique_real", "unique")


_CASE_INSENSITIVE = os.name == "nt"
_ORIG_READ_TEXT = Path.read_text
_BOM = b"\xef\xbb\xbf"
_SEAT_BYTES = b"seat="


def d_root() -> Path:
    # Overridable for tests; the default is the D: drive.
    return Path(os.environ.get("GEMINI_HITRATE_D_ROOT", "D:/"))


def _collect_fabstra(fabstra_path: str | os.PathLike[str], out: list[Path]) -> None:
    case_insensitive = _CASE_INSENSITIVE
    try:
        with os.scandir(fabstra_path) as it:
            for entry in it:
                name = entry.name
                if case_insensitive:
                    n = name.lower()
                    if not (n.startswith("run") and n.endswith(".md")):
                        continue
                elif not (name.startswith("RUN") and name.endswith(".md")):
                    continue
                try:
                    if entry.is_file():
                        out.append(Path(entry.path))
                except OSError:
                    continue
    except OSError:
        return


def _scan_children_run_files(root: Path) -> list[Path]:
    out: list[Path] = []
    join = os.path.join
    try:
        with os.scandir(root) as it:
            for entry in it:
                try:
                    if not entry.is_dir():
                        continue
                except OSError:
                    continue
                _collect_fabstra(join(entry.path, ".fabstra"), out)
    except OSError:
        return out
    out.sort()
    return out


def run_files_in(folder: Path) -> list[Path]:
    out: list[Path] = []
    _collect_fabstra(os.path.join(folder, ".fabstra"), out)
    out.sort()
    return out


def default_files() -> list[Path]:
    env = os.environ.get("GEMINI_HITRATE_ROOTS")
    files: list[Path] = []
    if env:
        for root in filter(None, env.split(os.pathsep)):
            r = Path(root)
            try:
                is_dir = r.is_dir()
            except OSError:
                continue
            if is_dir:  # same one-level shape as the home default
                files += run_files_in(r)
                files += _scan_children_run_files(r)
        return files
    home = Path.home()
    files += run_files_in(home)
    files += _scan_children_run_files(home)
    d = d_root()
    try:
        if d.is_dir():
            files += _scan_children_run_files(d)
    except OSError:
        pass
    return files


def dedupe(files: list[Path]) -> list[Path]:
    seen: dict[str, Path] = {}
    parent_cache: dict[str, str] = {}
    normcase = os.path.normcase
    realpath = os.path.realpath
    split = os.path.split
    join = os.path.join
    islink = os.path.islink
    for f in files:
        s = os.fspath(f)
        parent, name = split(s)
        if (not parent or parent.endswith(":") or name in ("", ".", "..") or "~" in name
                or (_CASE_INSENSITIVE and (name.endswith((".", " ")) or ":" in name))):
            key = normcase(realpath(s))
        else:
            try:
                linked = islink(s)
            except OSError:
                linked = True
            if linked:
                key = normcase(realpath(s))
            else:
                real_parent = parent_cache.get(parent)
                if real_parent is None:
                    real_parent = normcase(realpath(parent))
                    parent_cache[parent] = real_parent
                key = normcase(join(real_parent, name))
        seen.setdefault(key, f)
    return [seen[k] for k in sorted(seen)]


def empty_counts(with_unique: bool = False) -> dict:
    keys = COUNT_KEYS + UNIQUE_KEYS if with_unique else COUNT_KEYS
    return {k: 0 for k in keys}


def hit_rate(c: dict):
    return round(100.0 * c["real"] / c["leads"], 1) if c["leads"] else None


def unique_rate(c: dict):
    return round(100.0 * c["unique"] / c["unique_real"], 1) if c.get("unique_scored") and c.get("unique_real") else None


def tally(files: list[Path], with_unique: bool = False) -> dict:
    rows: dict[tuple[str, str, str, str], dict] = {}
    read = unreadable = 0
    record_match = RECORD_RE.match
    counts_search = COUNTS_RE.search
    dispatch_search = DISPATCH_RE.search
    mode_search = MODE_RE.search
    via_search = VIA_RE.search
    model_search = MODEL_RE.search
    t3_seats = T3_SEATS
    model_aliases = MODEL_ALIASES
    rows_setdefault = rows.setdefault
    bom = _BOM
    seat_bytes = _SEAT_BYTES
    use_bytes = Path.read_text is _ORIG_READ_TEXT

    def _tally_line(line: str) -> None:
        rec = record_match(line)
        if not rec:
            return
        seat, rest = rec.groups()
        t3 = seat in t3_seats
        counts = counts_search(rest)
        if t3 and not counts and dispatch_search(rest):
            return  # written before the launch, not a result
        mode = mode_search(rest)
        via = "t3" if t3 else "api" if via_search(rest) else "app"
        model = model_search(rest)
        key = (seat, mode.group(1) if mode else t3_seats.get(seat, "unknown"), via,
               model_aliases.get(model.group(1), model.group(1)) if model else "-")
        c = rows_setdefault(key, empty_counts(with_unique=with_unique))
        c["launches"] += 1
        if (mode and mode.group(2)) or (t3 and rest.lstrip().startswith("skipped:")):
            c["skipped"] += 1
            return
        if not counts:
            c["unscored"] += 1
            return
        n, m = int(counts.group(1)), int(counts.group(2))
        u = int(counts.group(3)) if counts.group(3) is not None else None
        if m > n or (u is not None and u > m):
            c["invalid"] += 1
            return
        c["scored"] += 1
        c["leads"] += n
        c["real"] += m
        if with_unique and u is not None:
            c["unique_scored"] += 1
            c["unique_real"] += m
            c["unique"] += u

    for f in files:
        if use_bytes:
            try:
                raw = f.read_bytes()
            except OSError:  # PermissionError, a vanished file, a locked share
                unreadable += 1
                continue
            read += 1
            if raw.startswith(bom):
                raw = raw[3:]
            find = raw.find
            pos = find(seat_bytes)
            if pos == -1:
                continue
            raw_len = len(raw)
            rfind = raw.rfind
            while pos != -1:
                line_start = rfind(b"\n", 0, pos) + 1
                r_pos = rfind(b"\r", line_start, pos)
                if r_pos != -1:
                    line_start = r_pos + 1
                n_end = find(b"\n", pos)
                if n_end == -1:
                    n_end = raw_len
                r_end = find(b"\r", pos, n_end)
                line_end = r_end if r_end != -1 else n_end
                line = raw[line_start:line_end].decode("utf-8", errors="replace")
                if line.isascii() and "\x0b" not in line and "\x0c" not in line and "\x1c" not in line and "\x1d" not in line and "\x1e" not in line:
                    _tally_line(line)
                else:
                    for subline in line.splitlines():
                        _tally_line(subline)
                pos = find(seat_bytes, line_end)
        else:
            # Compatibility path when a caller/test monkeypatches Path.read_text.
            try:
                text = f.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:  # PermissionError, a vanished file, a locked share
                unreadable += 1
                continue
            read += 1
            if "seat=" not in text:
                continue
            for line in text.splitlines():
                _tally_line(line)
    out_rows = []
    totals = empty_counts(with_unique=with_unique)
    keys = COUNT_KEYS + UNIQUE_KEYS if with_unique else COUNT_KEYS
    for (seat, mode, via, model), c in sorted(rows.items()):
        entry = {"seat": seat, "mode": mode, "via": via, "model": model, **c, "hit_rate": hit_rate(c)}
        if with_unique:
            entry["unique_rate"] = unique_rate(c)
        out_rows.append(entry)
        for k in keys:
            totals[k] += c[k]
    totals["hit_rate"] = hit_rate(totals)
    if with_unique:
        totals["unique_rate"] = unique_rate(totals)
    return {"rows": out_rows, "totals": totals, "files_read": read, "unreadable": unreadable}


def fmt_rate(v) -> str:
    return "-" if v is None else f"{v:.1f}%"


def print_table(data: dict, with_unique: bool = False) -> None:
    cols = ("launches", "scored", "skipped", "leads", "real") + (("unique",) if with_unique else ())
    head = ["seat", "mode", "via", "model", *cols, "hit"] + (["uniq%"] if with_unique else [])
    body = []
    for r in data["rows"]:
        row = [r["seat"], r["mode"], r["via"], r["model"], *(str(r[k]) for k in cols), fmt_rate(r["hit_rate"])]
        if with_unique:
            row.append(fmt_rate(r.get("unique_rate")))
        body.append(row)
    t = data["totals"]
    trow = ["TOTAL", "", "", "", *(str(t[k]) for k in cols), fmt_rate(t["hit_rate"])]
    if with_unique:
        trow.append(fmt_rate(t.get("unique_rate")))
    body.append(trow)
    widths = [max(len(row[i]) for row in [head, *body]) for i in range(len(head))]
    for row in [head, *body]:
        print("  ".join(cell.ljust(w) if i < 4 else cell.rjust(w)
                        for i, (cell, w) in enumerate(zip(row, widths))).rstrip())
    print(f"unscored lines: {t['unscored']}")
    print(f"invalid lines (real > leads): {t['invalid']}")
    print(f"files read: {data['files_read']}")
    print(f"unreadable files: {data['unreadable']}")


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # usage errors exit 64 (EX_USAGE); exit 2 stays "path missing"
        self.print_usage(sys.stderr)
        self.exit(64, f"{self.prog}: error: {message}\n")


def main(argv=None) -> int:
    ap = _Parser(description="Total Gemini/Helium/Hydrogen leads and real counts from FabStra RUN.md files.")
    ap.add_argument("paths", nargs="*", help="folder (scans .fabstra/RUN*.md) or file")
    ap.add_argument("--json", action="store_true", help="print one JSON object")
    ap.add_argument("--with-unique", action="store_true", help="include marginal unique=<k> counts and rates")
    args = ap.parse_intermixed_args(argv)
    if args.paths:
        files: list[Path] = []
        for raw in args.paths:
            p = Path(raw)
            if not p.exists():
                print(f"gemini-hitrate: path does not exist: {raw}", file=sys.stderr)
                return 2
            files += run_files_in(p) if p.is_dir() else [p]
    else:
        files = default_files()
    data = tally(dedupe(files), with_unique=args.with_unique)
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print_table(data, with_unique=args.with_unique)
    return 0


if __name__ == "__main__":
    sys.exit(main())
