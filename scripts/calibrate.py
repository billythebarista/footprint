#!/usr/bin/env python3
"""Measure what a Claude Code session actually costs in tokens, from your own logs.

Reads the JSONL transcripts Claude Code writes under ~/.claude/projects/ and
reports per-session token usage by type (fresh input, cache write, cache read,
output), including subagent transcripts, so build-cost estimates rest on your
history rather than on someone else's.

Each API message can appear on several transcript lines (one per content
block). Lines are deduplicated by message id; a naive line sum over-counts
by roughly 2x (Hausfather 2026, see SOURCES.md [S4]).

Standard library only. Usage:
    python3 calibrate.py                       # all projects
    python3 calibrate.py --project-filter my-repo --since 2026-09-01
    python3 calibrate.py --json                # machine-readable, for score.py
    python3 calibrate.py --session <id-prefix>   # what one past build really used
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

TYPES = ("input", "cache_write", "cache_read", "output")


def usage_of(line: dict) -> tuple[str, str, dict[str, int]] | None:
    msg = line.get("message")
    if not isinstance(msg, dict):
        return None
    usage = msg.get("usage")
    msg_id = msg.get("id")
    if not usage or not msg_id:
        return None
    return (
        msg_id,
        msg.get("model") or "unknown",
        {
            "input": int(usage.get("input_tokens") or 0),
            "cache_write": int(usage.get("cache_creation_input_tokens") or 0),
            "cache_read": int(usage.get("cache_read_input_tokens") or 0),
            "output": int(usage.get("output_tokens") or 0),
        },
    )


def session_files(projects_dir: Path, project_filter: str | None):
    """Yield (session_id, [files]) — the main transcript plus its subagents."""
    for proj in sorted(p for p in projects_dir.iterdir() if p.is_dir()):
        if project_filter and project_filter not in proj.name:
            continue
        for main in proj.glob("*.jsonl"):
            sid = main.stem
            files = [main, *sorted((proj / sid / "subagents").glob("*.jsonl"))]
            yield f"{proj.name}/{sid}", files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--project-filter", help="substring of the project folder name")
    ap.add_argument("--since", help="ISO date; ignore messages before it (e.g. 2026-09-01)")
    ap.add_argument("--min-calls", type=int, default=3, help="skip sessions with fewer API calls")
    ap.add_argument("--session", action="append", metavar="ID",
                    help="measure one past session (id or id prefix; repeatable), e.g. the one that built a "
                         "similar feature. Prints its totals in build_ai shape instead of percentiles.")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    projects_dir = Path(args.projects_dir).expanduser()
    if not projects_dir.is_dir():
        print(f"No Claude Code logs at {projects_dir}", file=sys.stderr)
        return 1

    sessions: list[dict] = []
    model_tokens: Counter[str] = Counter()
    for sid, files in session_files(projects_dir, args.project_filter):
        if args.session and not any(sid.split("/")[-1].startswith(x) for x in args.session):
            continue
        seen: set[str] = set()
        own_models: Counter[str] = Counter()
        totals = defaultdict(int)
        calls = 0
        for f in files:
            try:
                fh = f.open(encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh:
                for raw in fh:
                    if '"usage"' not in raw:
                        continue
                    try:
                        line = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if args.since and str(line.get("timestamp", "")) < args.since:
                        continue
                    got = usage_of(line)
                    if not got:
                        continue
                    msg_id, model, u = got
                    if msg_id in seen:
                        continue
                    seen.add(msg_id)
                    calls += 1
                    for t in TYPES:
                        totals[t] += u[t]
                    model_tokens[model] += sum(u.values())
                    own_models[model] += sum(u.values())
        if calls >= args.min_calls or args.session:
            sessions.append({"session": sid, "calls": calls, "subagents": len(files) - 1,
                             **{t: totals[t] for t in TYPES}, "models": own_models})

    if not sessions:
        print("No sessions matched.", file=sys.stderr)
        return 1

    if args.session:
        out = []
        for s_ in sessions:
            n = sum(s_["models"].values()) or 1
            out.append({
                "session": s_["session"], "calls": s_["calls"], "subagents": s_["subagents"],
                "tokens": {t: s_[t] for t in TYPES}, "total": sum(s_[t] for t in TYPES),
                "model_share": {m: round(v / n, 3) for m, v in s_["models"].most_common()},
            })
        print(json.dumps(out, indent=2))
        return 0

    def pct(values: list[int], q: float) -> int:
        values = sorted(values)
        return values[min(len(values) - 1, int(q * (len(values) - 1) + 0.5))]

    totals = {t: sum(s[t] for s in sessions) for t in TYPES}
    grand = sum(totals.values()) or 1
    per_session_total = [sum(s[t] for t in TYPES) for s in sessions]
    summary = {
        "sessions": len(sessions),
        "calls_median": int(statistics.median(s["calls"] for s in sessions)),
        "mix": {t: round(totals[t] / grand, 4) for t in TYPES},
        "tokens_per_session": {
            q: {t: pct([s[t] for s in sessions], p) for t in TYPES} | {"total": pct(per_session_total, p)}
            for q, p in (("p25", 0.25), ("p50", 0.5), ("p75", 0.75), ("p90", 0.9))
        },
        "model_share": {m: round(n / grand, 3) for m, n in model_tokens.most_common(6)},
    }

    if args.json:
        print(json.dumps(summary, indent=2))
        return 0

    print(f"Sessions analysed: {summary['sessions']}  (median {summary['calls_median']} API calls each)")
    print("Token mix: " + ", ".join(f"{t} {v:.1%}" for t, v in summary["mix"].items()))
    print(f"{'':6}" + "".join(f"{t:>14}" for t in (*TYPES, "total")))
    for q, row in summary["tokens_per_session"].items():
        print(f"{q:6}" + "".join(f"{row[t]:>14,}" for t in (*TYPES, "total")))
    print("Model share of tokens: " + ", ".join(f"{m} {s:.0%}" for m, s in summary["model_share"].items()))
    print("\nPercentiles are per column, so a row is not one real session.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
