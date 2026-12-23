"""Fail-closed wrapper: hand one narrow UI goal to the Jev executor in its own tab.

Run: uv run --env-file .env python jc/jev_goal.py --url URL --goal GOAL [--goal NEXT] [--max-steps N] [--close]
The daemon name is the BU_NAME environment variable (default "default"); it is read at import time
by the harness modules, so it is never a flag. Prints ONE JSON line on stdout.
Exit codes: 0 done / 1 blocked or budget / 2 error / 3 login wall / 4 blocked_host (host policy).
Hosts must use https and be allowed by allowed-hosts.txt ('*' permits any host), but not match
blocked-hosts.txt or its subdomains. Non-canonical names, IP literals, local names and hosts resolving
to any non-global address are blocked. Both host files are required and fail closed.
DNS results are cached per process. Residual risk: DNS rebinding between this check and Chrome's own lookup.
Every run writes a local trace to jc/traces/; its path goes to stderr. Host/login blocks retain
only summary metadata with a host-only URL; other runs include the snapshot with typed text.
"""

import argparse
import ipaddress
import json
import math
import os
import re
import socket
import sys
import threading
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_PREFIX = "https://openrouter.ai/"
ALLOWED_HOSTS = Path(__file__).with_name("allowed-hosts.txt")
BLOCKED_HOSTS = Path(__file__).with_name("blocked-hosts.txt")
TRACE_DIR = Path(__file__).with_name("traces")
LOGIN_URL = re.compile(
    r"(?:^|[/._#-])(login|log-in|signin|sign-in|sign_in|auth|sso|password|challenge|checkpoint|verify)(?:$|[/._?#-])",
    re.I,
)
LOGIN_TITLE = re.compile(r"\b(log ?in|sign ?in)\b", re.I)
EXIT_CODES = {"done": 0, "blocked": 1, "budget": 1, "error": 2, "blocked_login": 3, "blocked_host": 4}
SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|AUTH|COOKIE)", re.I)


class LoginWall(RuntimeError):
    """The observed page looks like a login wall (or could not be inspected)."""


class HostBlocked(RuntimeError):
    """The host policy blocks the page (or its URL could not be read)."""


@dataclass(frozen=True)
class HostPolicy:
    allowed: frozenset[str]
    wildcard: bool
    blocked: frozenset[str]


class _ArgError(Exception):
    """A command-line usage error; reported as one JSON line instead of argparse's exit."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _ArgError(message)


def _secret_values() -> list[str]:
    """Values (8+ chars) of every credential-named environment variable, longest first. Read at call time."""
    values = {value for name, value in os.environ.items() if SECRET_NAME.search(name) and len(value) >= 8}
    return sorted(values, key=len, reverse=True)


def redact(text: str) -> str:
    """Replace every secret value (raw or JSON-escaped) with [REDACTED]."""
    for value in _secret_values():
        text = text.replace(value, "[REDACTED]")
        escaped = json.dumps(value)[1:-1]
        if escaped != value:
            text = text.replace(escaped, "[REDACTED]")
    return text


def inject_keys() -> None:
    key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("refusing: set OPENROUTER_API_KEY in your user environment")
    os.environ["TYPESAFE_API_KEY"] = key
    os.environ["TEXT_MODEL_API_KEY"] = key


def check_endpoints() -> None:
    urls = (os.environ.get("TYPESAFE_BASE_URL", ""), os.environ.get("TEXT_MODEL_BASE_URL", ""))
    if not all(u.startswith(ALLOWED_PREFIX) for u in urls):
        raise RuntimeError(
            "refusing: TYPESAFE_BASE_URL/TEXT_MODEL_BASE_URL must be OpenRouter (run with uv run --env-file .env)"
        )


def _normalize_host(host: str) -> str:
    host = host.lower()
    return host[:-1] if host.endswith(".") else host


def _canonical_host(host: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9.-]+", host)) and all(
        label and not label.startswith("-") and not label.endswith("-") for label in host.split(".")
    )


def _load_hosts(path, filename: str, *, wildcard: bool = False) -> frozenset[str]:
    """One plain hostname per line; '#' starts a comment. Invalid files fail closed."""
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError, TypeError, UnicodeError):
        lines = []
    hosts = set()
    for line in lines:
        entry = line.split("#", 1)[0].strip()
        if not entry:
            continue
        host = _normalize_host(entry)
        if not (wildcard and entry == "*") and (not entry.isascii() or not _canonical_host(host)):
            raise RuntimeError(f"refusing: {filename} invalid entry: {entry!r}")
        hosts.add(host)
    if not hosts:
        raise RuntimeError(f"refusing: {filename} missing or empty")
    return frozenset(hosts)


def load_allowed_hosts(path=None) -> frozenset[str]:
    """Load exact hosts, retaining a whole-line '*' when present; missing/invalid files fail closed."""
    return _load_hosts(ALLOWED_HOSTS if path is None else path, "allowed-hosts.txt", wildcard=True)


def load_host_policy(allowed_path=None, blocked_path=None) -> HostPolicy:
    allowed = load_allowed_hosts(allowed_path)
    blocked = _load_hosts(BLOCKED_HOSTS if blocked_path is None else blocked_path, "blocked-hosts.txt")
    return HostPolicy(allowed=allowed - {"*"}, wildcard="*" in allowed, blocked=blocked)


def _url_label(url) -> str:
    if not isinstance(url, str):
        return repr(url)
    try:
        parts = urlparse(url)
        host = parts.hostname
        return _normalize_host(host) if isinstance(host, str) else parts.scheme or repr(url)
    except (TypeError, ValueError):
        return repr(url)


@lru_cache(maxsize=None)
def _resolved_global(host: str) -> bool:
    """Resolve once per hostname; every address must be global. Errors and empty results fail closed."""
    try:
        addresses = socket.getaddrinfo(host, 443)
        return bool(addresses) and all(ipaddress.ip_address(address[4][0]).is_global for address in addresses)
    except (OSError, ValueError, TypeError, IndexError):
        return False


def host_block_reason(url, policy: HostPolicy) -> "str | None":
    """One fail-closed policy for start URLs, live pages, snapshots and suite tabs."""
    unlisted = f"host not in allowed-hosts.txt: {_url_label(url)}"
    if not isinstance(url, str) or "\\" in url or any(c.isspace() or ord(c) < 32 or 127 <= ord(c) <= 159 for c in url):
        return unlisted
    try:
        parts = urlparse(url)
        raw_host = parts.hostname
    except (TypeError, ValueError):
        return unlisted
    if parts.scheme != "https" or not raw_host or "@" in parts.netloc:
        return unlisted
    # urllib.parse can lowercase non-ASCII characters (such as the Kelvin sign) into ASCII.
    if not parts.netloc.isascii():
        return f"non-canonical host: {parts.netloc.split(':', 1)[0]!r}"
    host = _normalize_host(raw_host)
    private = f"host private/local address: {host}"
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        return private
    if not _canonical_host(host):
        return f"non-canonical host: {raw_host!r}"
    if parts.netloc.lower() not in (raw_host, raw_host + ":443"):
        return unlisted
    last_label = host.rsplit(".", 1)[-1]
    local_suffixes = ("localhost", "local", "internal", "lan", "home.arpa", "corp", "intranet", "private")
    if (
        "." not in host
        or last_label.isdigit()
        or last_label.startswith("0x")
        or any(host == suffix or host.endswith("." + suffix) for suffix in local_suffixes)
    ):
        return private
    if any(host == blocked or host.endswith("." + blocked) for blocked in policy.blocked):
        return f"host blocked by blocked-hosts.txt: {host}"
    if not policy.wildcard and host not in policy.allowed:
        return f"host not in allowed-hosts.txt: {host}"
    if not _resolved_global(host):
        return private
    return None


def host_allowed(url, policy: HostPolicy) -> bool:
    return host_block_reason(url, policy) is None


def _inspect(browser):
    """Evaluate all three probes; returns (values, any_failed)."""
    values, failed = [], False
    for expr in ("location.href", "document.title", "!!document.querySelector('input[type=password]')"):
        try:
            values.append(browser.evaluate(expr))
        except Exception:
            values.append(None)
            failed = True
    return values, failed


def login_wall(browser) -> "str | None":
    (url, title, password), failed = _inspect(browser)
    if failed:
        time.sleep(0.2)
        (url, title, password), failed = _inspect(browser)
        if failed:
            return "page uninspectable"
    if password:
        return "password field on page"
    parts = urlparse(url or "")
    if LOGIN_URL.search(parts.path + "?" + parts.query + "#" + parts.fragment):
        return "login-like url"
    if LOGIN_TITLE.search(title or ""):
        return "login-like title"
    return None


def host_block(browser, policy: HostPolicy) -> "str | None":
    """Same rule as login_wall: an evaluate failure is retried once, then treated as blocked."""
    try:
        url = browser.evaluate("location.href")
    except Exception:
        time.sleep(0.2)
        try:
            url = browser.evaluate("location.href")
        except Exception:
            return "page url uninspectable"
    return host_block_reason(url, policy)


def _check_page(browser, policy: HostPolicy) -> None:
    reason = host_block(browser, policy)
    if reason:
        raise HostBlocked(reason)
    reason = login_wall(browser)
    if reason:
        raise LoginWall(reason)


def _check_snapshot(page, policy: HostPolicy) -> None:
    """The captured snapshot itself must be on an allowed host; a page without a url fails closed."""
    url = page.get("url") if isinstance(page, dict) else None
    reason = host_block_reason(url, policy)
    if reason:
        raise HostBlocked(f"snapshot host not allowed: {_url_label(url)}; {reason}")


def _settle_browser(browser, *, timeout, quiet, clock, sleep):
    """Best-effort in-page wait; retry all wait failures within the same cap.

    A stalled protocol response cannot block the caller beyond the deadline. The
    worker never reads or publishes page content, and its late result is discarded.
    """
    started = clock()
    deadline = started + min(timeout, 1.5)
    finished, cancelled = threading.Event(), threading.Event()
    errors = []

    def worker():
        try:
            while not cancelled.is_set():
                remaining = deadline - clock()
                if remaining <= 0:
                    return
                try:
                    browser.wait_quiet(timeout=remaining, quiet=quiet)
                    return
                except Exception:
                    # Quiet reads can fail during renderer swaps; the guarded observe
                    # after settling remains responsible for page errors and safety.
                    pass
                remaining = deadline - clock()
                if remaining > 0 and not cancelled.is_set():
                    sleep(min(0.05, remaining))
        except Exception as exc:
            if not cancelled.is_set() and clock() < deadline:
                errors.append(exc)
        finally:
            finished.set()

    thread = threading.Thread(target=worker, name="jev-settle", daemon=True)
    thread.start()
    finished.wait(max(0.0, deadline - clock()))
    cancelled.set()
    elapsed = max(0.0, clock() - started) * 1000
    if errors:
        raise errors[0]
    return elapsed


def guard_browser(agent, policy: HostPolicy, *, timing=None, clock=None, sleep=None,
                  settle_timeout=1.5, quiet=0.15) -> None:
    """Guard every snapshot and fresh check; wait only after stale decisions or reads."""
    from jev_ultrafast.browser import StalePage

    original_observe = agent.browser.observe
    original_fresh = agent.browser.fresh
    original_act = agent.browser.act
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    needs_settle = False

    def guarded(*a, **k):
        nonlocal needs_settle
        if needs_settle:
            needs_settle = False
            started = clock()
            try:
                _settle_browser(agent.browser, timeout=settle_timeout, quiet=quiet,
                                clock=clock, sleep=sleep)
            finally:
                if timing is not None:
                    timing["settle_ms"] = timing.get("settle_ms", 0) + max(0.0, clock() - started) * 1000
        _check_page(agent.browser, policy)
        try:
            page = original_observe(*a, **k)
        except StalePage:
            needs_settle = True
            raise
        _check_page(agent.browser, policy)
        _check_snapshot(page, policy)
        return page

    def guarded_fresh(page, action=None):
        nonlocal needs_settle
        _check_snapshot(page, policy)
        try:
            ok = original_fresh(page, action)
        except StalePage:
            needs_settle = True
            raise
        if not ok:
            needs_settle = True
        _check_page(agent.browser, policy)
        return ok

    def guarded_act(*a, **k):
        nonlocal needs_settle
        try:
            result = original_act(*a, **k)
        except StalePage:
            needs_settle = True
            raise
        return result

    agent.browser.observe = guarded
    agent.browser.fresh = guarded_fresh
    agent.browser.act = guarded_act


THIN_ACTIONS = 3
THIN_TEXT = 100


def _thin(page) -> bool:
    # Either signal alone means "not rendered yet": mid-scroll-to-anchor frames show a few buttons and no text.
    return len(page.get("actions") or []) < THIN_ACTIONS or len(page.get("text") or "") < THIN_TEXT


def _shape(page):
    return len(page.get("actions") or []), len(page.get("text") or "")


def settle_initial(agent, timeout=6.0, interval=0.25, clock=time.monotonic, sleep=time.sleep) -> bool:
    """Re-observe a nearly empty first page (intro animations, anchor jumps, late hydration) before the first model
    call, until it is filled in AND looks the same on two consecutive reads. Normal pages return at once.
    Runs after guard_browser, so every re-observe is host- and login-checked.
    Returns True when the page settled (or was never thin), False when it stayed thin or unsettled until the timeout."""
    page = (getattr(agent, "state", None) or {}).get("page")
    if not isinstance(page, dict) or not _thin(page):
        return True
    deadline = clock() + timeout
    previous = None
    while clock() < deadline:
        sleep(interval)
        agent.state["page"] = agent.browser.observe(screenshot=agent.screenshots)
        page = agent.state["page"]
        if not _thin(page) and _shape(page) == previous:
            return True
        previous = _shape(page)
    return False


def _num(x) -> float:
    """Provider usage values are untrusted: None, non-numeric, or non-finite count as 0."""
    try:
        value = float(x)
    except (TypeError, ValueError):
        return 0.0
    return value if math.isfinite(value) else 0.0


def _timing_summary(state, status, timing=None):
    """Numbers only, including on host/login blocks and malformed snapshots."""
    result = {key: 0 for key in ("startup_ms", "page_load_ms", "loop_ms", "jev_ms", "settle_ms",
                                "decisions", "wasted_decisions")}
    if isinstance(timing, dict):
        result.update({key: max(0, _num(timing.get(key))) for key in result})
    try:
        decisions = state.get("decisions") or []
        history = state.get("history") or []
        result["decisions"] = len(decisions)
        result["jev_ms"] = sum(max(0, _num(d.get("latency_ms"))) for d in decisions if isinstance(d, dict))
        terminal = int(bool(decisions) and isinstance(decisions[-1], dict)
                       and status in {"done", "blocked"}
                       and decisions[-1].get("choice") == {"done": "DONE", "blocked": "BLOCKED"}[status])
        result["wasted_decisions"] = max(0, len(decisions) - len(history) - terminal)
    except Exception:
        pass
    return result


def summarize(state, *, status, target_id, session_id, error=None, timing=None) -> dict:
    """Never raises: a malformed state falls back to a minimal dict."""
    blocked = status in {"blocked_host", "blocked_login"}
    timing = _timing_summary(state, status, timing)
    try:
        page = state.get("page") or {}
        final_url = page.get("url")
        if blocked:
            try:
                host = urlparse(final_url).hostname if isinstance(final_url, str) else None
                final_url = _normalize_host(host) if host else None
            except ValueError:
                final_url = None
        decisions = state.get("decisions") or []
        history = state.get("history") or []
        usages = [(d.get("usage") or {}) for d in decisions]
        return {
            "status": status,
            "final_url": final_url,
            "title": None if blocked else page.get("title"),
            "target_id": target_id,
            "session_id": session_id,
            "actions": len(history),
            "decisions": len(decisions),
            "jev_input_tokens": int(sum(_num(u.get("input_tokens")) for u in usages)),
            "jev_cost_usd": round(sum(_num(u.get("cost")) for u in usages), 6),
            "elapsed_ms": state.get("elapsed_ms"),
            "timing": timing,
            "error": None if error is None else str(error),
            "history_tail": [] if blocked else [
                {"action": h.get("action"), "kind": h.get("kind"), "page_changed": h.get("page_changed")}
                for h in history[-5:]
            ],
        }
    except Exception as e:
        return {
            "status": status,
            "error": None if error is None else str(error),
            "target_id": target_id,
            "session_id": session_id,
            "summary_error": type(e).__name__ if blocked else f"{type(e).__name__}: {e}",
            "timing": timing,
        }


def write_trace(snap, summary) -> None:
    """Local attribution record built from the snapshot and summary only (never env values). Non-fatal."""
    if summary.get("status") in {"blocked_host", "blocked_login"}:
        snap = {}
    try:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        stem = f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{summary.get('status')}"
        path, n = TRACE_DIR / f"{stem}.json", 1
        while path.exists():
            path, n = TRACE_DIR / f"{stem}-{n}.json", n + 1
        text = redact(json.dumps({"summary": summary, "snapshot": snap}, indent=1, default=str))
        path.write_text(text, encoding="utf-8")
        print(f"trace: {path}", file=sys.stderr)
    except Exception as e:
        print(redact(f"trace not written: {type(e).__name__}: {e}"), file=sys.stderr)


def _emit(summary) -> None:
    """The ONE stdout line: serialized, then redacted with the secrets present at print time."""
    print(redact(json.dumps(summary, default=str)))


def main(argv=None) -> int:
    started = time.monotonic()
    timing = {}
    parser = _Parser(description="Hand one narrow UI goal to Jev (fail-closed).")
    parser.add_argument("--url", required=True)
    parser.add_argument("--goal", action="append", required=True)
    parser.add_argument("--max-steps", type=int, default=30)
    parser.add_argument("--close", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.max_steps < 1:
            raise _ArgError("--max-steps must be at least 1")
    except _ArgError as e:
        timing["startup_ms"] = (time.monotonic() - started) * 1000
        _emit(summarize({}, status="error", target_id=None, session_id=None, error=f"usage: {e}", timing=timing))
        return EXIT_CODES["error"]

    agent = None
    status, error = "error", None
    target_id = session_id = None
    page_started = loop_started = None
    try:
        from jev_ultrafast.questions import MAX_STEPS

        max_steps = min(args.max_steps, MAX_STEPS)
        check_endpoints()
        policy = load_host_policy()
        reason = host_block_reason(args.url, policy)
        if reason:
            raise HostBlocked(reason)
        inject_keys()
        from browser_harness.admin import require_existing_daemon

        require_existing_daemon(os.environ.get("BU_NAME") or None)

        from jev_ultrafast import Agent
        from jev_ultrafast.browser import StalePage  # noqa: F401 - raised by the loop, caught below as Exception
        from jev_ultrafast.model import start_warmup

        try:
            start_warmup(os.environ["TYPESAFE_BASE_URL"])
        except Exception:
            pass  # Best effort, sending no page data; the real model request retains its retries.
        page_started = time.monotonic()
        timing["startup_ms"] = (page_started - started) * 1000
        agent = Agent(args.url, args.goal, daemon_checked=True)
        target_id, session_id = agent.browser.target, agent.browser.session
        _check_page(agent.browser, policy)
        guard_browser(agent, policy, timing=timing)
        settle_initial(agent)
        loop_started = time.monotonic()
        timing["page_load_ms"] = (loop_started - page_started) * 1000
        for state in agent.run():
            if len(state["history"]) >= max_steps:
                status = "budget"
                break
        else:
            status = agent.state["status"]
    except LoginWall as e:
        status, error = "blocked_login", str(e)
    except HostBlocked as e:
        status, error = "blocked_host", str(e)
    except Exception as e:
        status, error = "error", f"{type(e).__name__}: {e}"
        if agent is None:
            # Browser() rolled back its own tab; keep its id (and any rollback failure) so the tab is never lost.
            target_id = getattr(e, "jev_target_id", None)
            close_error = getattr(e, "jev_close_error", None)
            if close_error:
                error = f"{error}; close failed: {close_error}"
    finally:
        finished = time.monotonic()
        if page_started is None:
            timing["startup_ms"] = (finished - started) * 1000
        elif loop_started is None:
            timing["page_load_ms"] = (finished - page_started) * 1000
        else:
            timing["loop_ms"] = (finished - loop_started) * 1000
        snap = {}
        if agent is not None:
            try:
                snap = agent.snapshot()
            except Exception:
                snap = {}
            if status in {"blocked_login", "blocked_host", "error"} or args.close:
                try:
                    agent.close()
                except Exception as e:
                    close_error = f"close failed: {type(e).__name__}: {e}"
                    error = "; ".join(x for x in (error, close_error) if x)
        summary = summarize(snap, status=status, target_id=target_id, session_id=session_id, error=error, timing=timing)
        write_trace(snap, summary)
        _emit(summary)
    return EXIT_CODES[status]


if __name__ == "__main__":
    raise SystemExit(main())
