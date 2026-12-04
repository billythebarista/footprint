#!/usr/bin/env python3
"""Compare this tool's energy model with figures other people have published.

For each published figure, the script runs the same tokens through every energy scenario in
config and prints the result beside the published number. Nothing here feeds the score: it is a
sanity check you can re-run after changing a factor, and the source of the cross-check table in
SOURCES.md.

Usage:
    python3 crosscheck.py [--config my.json]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import energy_kwh, load_config  # noqa: E402

M = 1_000_000

# (what was published, source id in SOURCES.md, published Wh, tokens, model family, note)
CHECKS = [
    ("Median Gemini text prompt", "S1", 0.24,
     {"input": 375, "output": 125}, "default",
     "measured; Google gives no token count, 375 in / 125 out is assumed by S5"),
    ("Claude 3.7 Sonnet, 100 in / 300 out", "S7", 0.950,
     {"input": 100, "output": 300}, "claude-sonnet", "modelled from API speed"),
    ("Claude 3.7 Sonnet, 1k in / 1k out", "S7", 2.989,
     {"input": 1_000, "output": 1_000}, "claude-sonnet", "modelled from API speed"),
    ("Claude 3.7 Sonnet, 10k in / 1.5k out", "S7", 5.671,
     {"input": 10_000, "output": 1_500}, "claude-sonnet", "modelled from API speed"),
    ("8 weeks of Claude Code, 3.2B tokens", "S4", 170_000,
     {"cache_read": 3_072 * M, "cache_write": 115.2 * M, "output": 12.8 * M}, "claude-opus",
     "published range 70-330 kWh; 96% cache reads, 0.4% output, the rest taken as cache writes"),
]


def fmt(wh: float) -> str:
    if wh >= 1000:
        return f"{wh / 1000:,.0f} kWh"
    return f"{wh:.2f} Wh" if wh < 10 else f"{wh:.1f} Wh"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    args = ap.parse_args()
    cfg, _ = load_config(args.config)
    names = [k for k in cfg["energy"]["scenarios"] if not k.startswith("_")]

    print(f"{'Published figure':<38}{'Source':<8}{'Published':>10}" + "".join(f"{n:>11}" for n in names))
    for label, src, published, tokens, family, _note in CHECKS:
        ours = [energy_kwh(cfg, family, tokens, n) * 1000 for n in names]
        print(f"{label:<38}{src:<8}{fmt(published):>10}" + "".join(f"{fmt(x):>11}" for x in ours))
    print()
    for label, src, _p, _t, family, note in CHECKS:
        print(f"  {label} [{src}], scored as {family}: {note}")

    print("\nWh per million tokens at the data centre, for the reference (Opus-class) model:")
    for n in names:
        row = {t: energy_kwh(cfg, "default", {t: M}, n) * 1000 for t in ("input", "cache_write", "cache_read", "output")}
        print(f"  {n:<9}" + "  ".join(f"{t} {v:,.0f}" for t, v in row.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
