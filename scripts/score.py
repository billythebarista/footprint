#!/usr/bin/env python3
"""Score a feature out of 100: half for return on its AI spend, half for its environmental cost.

The rubric has four parts of 25 points, each scored against plain thresholds in config
(scoring.parts). Input: an estimate JSON (see ../estimate.example.json). Config: config.default.json,
deep-merged with ~/.config/footprint/config.json, then <repo>/.footprint.json,
then --config. Every constant is in config so anyone can substitute their own numbers.

Standard library only. Usage:
    python3 score.py estimate.json                # markdown report
    python3 score.py estimate.json --json         # machine-readable
    python3 score.py estimate.json --config my.json
    python3 score.py estimate.json --chart        # just the score ring
    python3 score.py estimate.json --chart --detail   # ring plus the breakdown
    python3 score.py a.json b.json --chart        # compare variants side by side
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TYPES = ("input", "cache_write", "cache_read", "output")


# ---------------------------------------------------------------- config

def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def repo_root() -> Path | None:
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(top.stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        return None


def load_config(extra: str | None) -> tuple[dict, list[str]]:
    cfg = json.loads((HERE.parent / "config.default.json").read_text())
    layers = ["config.default.json"]
    candidates = [Path.home() / ".config" / "footprint" / "config.json"]
    root = repo_root()
    if root:
        candidates.append(root / ".footprint.json")
    if extra:
        candidates.append(Path(extra))
    for p in candidates:
        if p.is_file():
            cfg = deep_merge(cfg, json.loads(p.read_text()))
            layers.append(str(p))
    return cfg, layers


# ---------------------------------------------------------------- maths

def model_class(cfg: dict, model: str) -> float:
    classes = {k: v for k, v in cfg["energy"]["model_class"].items() if not k.startswith("_")}
    match = max((k for k in classes if k != "default" and model.startswith(k)), key=len, default=None)
    return float(classes[match] if match else classes["default"])


def price(cfg: dict, model: str, tokens: dict, ttl: str) -> float:
    models = cfg["pricing"]["models"]
    if model not in models:
        raise SystemExit(f"No price for model '{model}'. Add it under pricing.models in your config.")
    p = models[model]
    write_mult = cfg["pricing"]["cache_write_multiplier_1h" if ttl == "1h" else "cache_write_multiplier_5m"]
    usd = (
        tokens.get("input", 0) * p["input"]
        + tokens.get("output", 0) * p["output"]
        + tokens.get("cache_read", 0) * p["cache_read"]
        + tokens.get("cache_write", 0) * p["input"] * write_mult
    )
    return usd / 1e6 * cfg.get("usd_to_currency", 1.0)


def energy_kwh(cfg: dict, model: str, tokens: dict, scenario: str) -> float:
    """Facility-level kWh for some tokens on one model, under one energy scenario."""
    e = cfg["energy"]
    s = e["scenarios"][scenario]
    wh_per_mtok = {
        "input": s["input"],
        "output": s["output"],
        "cache_read": s["input"] * s["cache_read_ratio"],
        "cache_write": s["input"] * s["cache_write_ratio"],
    }
    wh = sum(tokens.get(t, 0) / 1e6 * wh_per_mtok[t] for t in TYPES)
    # Each published factor set already contains some data-centre overhead (pue_included).
    # Dividing it out first means PUE is applied exactly once.
    return wh * model_class(cfg, model) * e["pue"] / s["pue_included"] / 1000


def footprint(cfg: dict, kwh: float) -> dict:
    c, w = cfg["carbon"], cfg["water"]
    co2e = kwh * (c["grid_g_co2e_per_kwh"] + c["embodied_g_co2e_per_kwh"]) / 1000
    # Off-site water follows all the electricity; on-site cooling water is quoted per kWh of IT energy.
    water = kwh * w["offsite_l_per_kwh"] + kwh / cfg["energy"]["pue"] * w["onsite_l_per_kwh_it"]
    return {"kwh": kwh, "kg_co2e": co2e, "litres_water": water}


def scale(tokens: dict, n: float) -> dict:
    return {t: tokens.get(t, 0) * n for t in TYPES}


def measure(est: dict, cfg: dict, scenario: str) -> dict:
    """The facts the rubric scores: value, AI cost, energy, carbon, water."""
    horizon = float(est.get("horizon_years") or cfg["horizon_years"])
    v = est.get("value", {})
    if v.get("annual_value") is not None:
        value_year = float(v["annual_value"])
    else:
        value_year = (float(v.get("customers", 0)) * float(v.get("value_per_customer_per_year", 0))
                      * float(v.get("adoption", 1))
                      * float(v.get("confidence", cfg["value"]["default_confidence"])))

    b = est.get("build_ai") or {}
    per_session = b.get("tokens_per_session") or {
        k: n for k, n in cfg["build_fallback"]["tokens_per_session"].items() if not k.startswith("_")}
    sessions = float(b.get("sessions", 0))
    mix = b.get("model_mix") or {b.get("model", "claude-opus-5-5"): 1.0}
    mix_total = sum(mix.values()) or 1.0
    build_tokens = scale(per_session, sessions)
    build_cost = build_kwh = 0.0
    for model, share in mix.items():
        t = scale(build_tokens, share / mix_total)
        build_cost += price(cfg, model, t, cfg["pricing"]["build_cache_ttl"])
        build_kwh += energy_kwh(cfg, model, t, scenario)

    calls = []
    run_cost_year = run_kwh_year = 0.0
    for call in est.get("runtime_ai") or []:
        t = scale(call["tokens_per_use"], float(call["uses_per_year"]))
        c = price(cfg, call["model"], t, cfg["pricing"]["runtime_cache_ttl"])
        k = energy_kwh(cfg, call["model"], t, scenario)
        run_cost_year += c
        run_kwh_year += k
        calls.append({**call, "cost_per_year": c, "kwh_per_year": k})

    fp = footprint(cfg, build_kwh + run_kwh_year * horizon)
    return {
        "feature": est.get("feature", "(unnamed)"),
        "horizon_years": horizon,
        "value_year": value_year,
        "value_total": value_year * horizon,
        "rationale": v.get("rationale"),
        "sessions": sessions,
        "build_tokens": sum(build_tokens.values()),
        "build_cost": build_cost,
        "build_kg": footprint(cfg, build_kwh)["kg_co2e"],
        "runtime_calls": calls,
        "run_cost_year": run_cost_year,
        "run_kg": footprint(cfg, run_kwh_year * horizon)["kg_co2e"],
        "ai_cost": build_cost + run_cost_year * horizon,
        **fp,
    }


# ---------------------------------------------------------------- rubric

def part_value(key: str, m: dict) -> float | None:
    """The number each rubric part is scored on. None = full marks (nothing to measure)."""
    if key == "return_on_ai":
        return m["value_total"] / m["ai_cost"] if m["ai_cost"] > 0 else None
    if key == "running_cost":
        if not m["runtime_calls"]:
            return None
        return 100 * m["run_cost_year"] / m["value_year"] if m["value_year"] > 0 else math.inf
    if key == "carbon":
        return m["kg_co2e"]
    if key == "value_per_kg":
        return m["value_total"] / m["kg_co2e"] if m["kg_co2e"] > 0 else None
    raise SystemExit(f"Unknown rubric part '{key}'")


def points_for(part: dict, x: float | None) -> tuple[float, dict | None]:
    """Points from the first step the value reaches; also the next step up, if any."""
    steps = part["steps"]  # best first: [threshold, points]
    if x is None:
        return part["max"], None
    higher = part["better"] == "higher"
    got, nxt = 0.0, None
    for threshold, pts in steps:
        if (x >= threshold) if higher else (x <= threshold):
            got = pts
            break
        nxt = {"threshold": threshold, "points": pts}
    return float(got), nxt


def score(m: dict, cfg: dict) -> dict:
    parts = {k: v for k, v in cfg["scoring"]["parts"].items() if not k.startswith("_")}
    rows = []
    for key, part in parts.items():
        x = part_value(key, m)
        pts, nxt = points_for(part, x)
        rows.append({"key": key, "label": part["label"], "short": part.get("short", part["label"][:10]),
                     "group": part["group"], "value": x,
                     "points": pts, "max": part["max"], "next": nxt})
    total = sum(r["points"] for r in rows)
    out_of = sum(r["max"] for r in rows)
    total100 = round(100 * total / out_of) if out_of else 0
    band = next(b["label"] for b in sorted(cfg["scoring"]["bands"], key=lambda b: -b["min"])
                if total100 >= b["min"])
    return {"score": total100, "band": band, "parts": rows,
            "target": cfg["scoring"]["target"], "met": total100 >= cfg["scoring"]["target"]}


def evaluate(est: dict, cfg: dict) -> dict:
    """The configured scenario, plus the score and carbon under every energy scenario."""
    names = [k for k in cfg["energy"]["scenarios"] if not k.startswith("_")]
    main = cfg.get("scenario", "central")
    if main not in names:
        raise SystemExit(f"Unknown scenario '{main}'. Choose one of: {', '.join(names)}.")
    runs = {sc: measure(est, cfg, sc) for sc in names}
    scores = [score(m, cfg)["score"] for m in runs.values()]
    kgs = [m["kg_co2e"] for m in runs.values()]
    return {**runs[main], **score(runs[main], cfg), "scenario": main,
            "range": (min(scores), max(scores)), "kg_range": (min(kgs), max(kgs))}


# ---------------------------------------------------------------- output

def money(x: float | None, cfg: dict) -> str:
    if x is None:
        return "n/a"
    cur = cfg["currency"]
    sym = {"USD": "$", "GBP": "£", "EUR": "€"}.get(cur, cur + " ")
    if abs(x) >= 100:
        return f"{sym}{x:,.0f}"
    return f"{sym}{x:,.2f}" if abs(x) >= 1 or x == 0 else f"{sym}{x:.3f}"


def num(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 else (f"{x:,.1f}" if x >= 1 else f"{x:.2f}")


def explain(row: dict, r: dict, cfg: dict) -> str:
    """The plain-language fact next to each part."""
    k, x = row["key"], row["value"]
    if k == "return_on_ai":
        if x is None:
            return "no AI cost"
        return f"{num(x)}× ({money(r['value_total'], cfg)} value / {money(r['ai_cost'], cfg)} of AI)"
    if k == "running_cost":
        if x is None:
            return "no AI once shipped"
        return f"{money(r['run_cost_year'], cfg)}/yr of AI = {num(x)}% of the value"
    if k == "carbon":
        return f"{num(x)} kg CO2e ({num(r['kwh'])} kWh, {num(r['litres_water'])} L water)"
    if k == "value_per_kg":
        return "no carbon" if x is None else f"{money(x, cfg)} per kg"
    return ""


def next_step(row: dict, r: dict, cfg: dict) -> str | None:
    """What it takes to reach the next threshold for this part, in plain words."""
    n, x, k = row["next"], row["value"], row["key"]
    if not n or x is None:
        return None
    gain = n["points"] - row["points"]
    t = n["threshold"]
    if k == "return_on_ai":
        how = (f"get AI cost under {money(r['value_total'] / t, cfg)} "
               f"or value above {money(t * r['ai_cost'], cfg)}")
    elif k == "running_cost":
        how = f"get runtime AI under {money(t / 100 * r['value_year'], cfg)}/yr"
    elif k == "carbon":
        how = f"get under {t:g} kg CO2e (about {100 * t / x:.0f}% of the planned AI tokens)"
    else:
        up = t / x
        how = (f"reach {money(t, cfg)}/kg (value ×{up:.2f}" if up < 1.1 else f"reach {money(t, cfg)}/kg (value ×{up:.1f}")
        how += f", or AI tokens to {100 * x / t:.0f}%)"
    return f"{row['label']} +{gain:g}: {how}"


def bar(points: float, max_points: float, width: int, target: float | None = None) -> str:
    filled = round(points / max_points * width) if max_points else 0
    cells = ["█"] * filled + ["·"] * (width - filled)
    if target is not None:
        cells[min(int(target / max_points * width), width - 1)] = "┃"
    return "".join(cells)


def donut(segments: list[tuple[float, str]], centre: list[str], rows: int = 9) -> list[str]:
    """A ring drawn in text. segments are (share of the ring, character), clockwise from 12 o'clock."""
    cols = rows * 2 + 1  # a terminal cell is about twice as tall as it is wide
    outer, inner = rows / 2, rows / 2 * 0.56
    grid = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            dy, dx = y + 0.5 - rows / 2, (x + 0.5 - cols / 2) / 2
            ch = " "
            if inner <= math.hypot(dx, dy) <= outer:
                at = (math.atan2(dx, -dy) / (2 * math.pi)) % 1
                edge = 0.0
                for share, mark in segments:
                    edge += share
                    if at < edge:
                        ch = mark
                        break
            line += ch
        grid.append(line)
    top = rows // 2 - (len(centre) - 1) // 2
    for i, text in enumerate(centre):
        row, left = grid[top + i], (cols - len(text)) // 2
        grid[top + i] = row[:left] + text + row[left + len(text):]
    return grid


GROUP_MARKS = "█▒▚▞"


def groups(r: dict) -> list[dict]:
    """Points earned and available per group (ROI, Environment), on the 0-100 scale."""
    out_of = sum(row["max"] for row in r["parts"]) or 1
    out: dict[str, dict] = {}
    for row in r["parts"]:
        g = out.setdefault(row["group"], {"name": row["group"], "points": 0.0, "max": 0.0})
        g["points"] += row["points"] * 100 / out_of
        g["max"] += row["max"] * 100 / out_of
    for g, mark in zip(out.values(), GROUP_MARKS):
        g["mark"] = mark
    return list(out.values())


def summary(label: str, r: dict, cfg: dict) -> str:
    """The simple view: one score out of 100, as a ring split by where the points came from."""
    gs = groups(r)
    ring = donut([(g["points"] / 100, g["mark"]) for g in gs] + [(1.0, "·")], [str(r["score"]), "/100"])
    lo, hi = r["range"]
    text = ["", label, "",
            f"{r['score']} out of 100: {r['band']}",
            f"{'✓ meets' if r['met'] else '✗ below'} the target of {r['target']}",
            ""]
    text += [f"{g['mark']} {g['name']:<12}{g['points']:>3.0f} of {g['max']:.0f}" for g in gs]
    if lo != hi:
        text.append(f"  {lo} to {hi} across energy estimates")
    height = max(len(ring), len(text))
    ring += [" " * len(ring[0])] * (height - len(ring))
    text += [""] * (height - len(text))
    return "\n".join(f"{a}   {b}".rstrip() for a, b in zip(ring, text))


def breakdown(r: dict, cfg: dict) -> str:
    """The optional extra: each part of the rubric, the fact behind it, and how to gain points."""
    L = []
    group = None
    for row in r["parts"]:
        if row["group"] != group:
            group = row["group"]
            L.append(group.upper())
        L.append(f"  {row['label']:<20}{row['points']:>3g}/{row['max']:<3g}"
                 f"{bar(row['points'], row['max'], 25)}  {explain(row, r, cfg)}")
    steps = [s for s in (next_step(row, r, cfg) for row in r["parts"]) if s]
    if steps:
        L.append("Next points:")
        L.extend(f"  {s}" for s in steps)
    return "\n".join(L)


def side_by_side(blocks: list[str], gap: int = 4) -> str:
    cols = [b.split("\n") for b in blocks]
    widths = [max(len(line) for line in c) for c in cols]
    height = max(len(c) for c in cols)
    return "\n".join(
        (" " * gap).join((c[i] if i < len(c) else "").ljust(w) for c, w in zip(cols, widths)).rstrip()
        for i in range(height))


def compare(runs: list[tuple[str, dict]]) -> str:
    rows = runs[0][1]["parts"]
    lw = max(10, max(len(n) for n, _ in runs) + 2)
    head = f"{'':<{lw}}" + "".join(f"{row['short']:>10}" for row in rows) + f"{'Score':>8}"
    out = [head]
    for name, r in runs:
        out.append(f"{name:<{lw}}" + "".join(f"{p['points']:>7g}/{p['max']:<2g}" for p in r["parts"])
                   + f"{r['score']:>8}")
    return "\n".join(out)


def report(label: str, r: dict, cfg: dict, layers: list[str]) -> str:
    L = [f"## Footprint: {r['feature']}\n", "```text", summary(label, r, cfg), "```\n",
         "### Breakdown\n", "```text", breakdown(r, cfg), "```\n"]
    L.append("| | |\n|---|---|")
    yrs = f"{r['horizon_years']:g} year" + ("" if r["horizon_years"] == 1 else "s")
    L.append(f"| Expected customer value | {money(r['value_total'], cfg)} over {yrs} |")
    L.append(f"| AI to build it | {money(r['build_cost'], cfg)} at API prices, "
             f"{r['build_tokens'] / 1e6:,.0f}M tokens, {num(r['build_kg'])} kg CO2e |")
    if r["runtime_calls"]:
        for c in r["runtime_calls"]:
            L.append(f"| AI when running: {c['name']} | {c['model']}, {c['uses_per_year']:,.0f} uses/yr, "
                     f"{money(c['cost_per_year'], cfg)}/yr |")
        L.append(f"| Runtime carbon over {yrs} | {num(r['run_kg'])} kg CO2e |")
    else:
        L.append("| AI when running | none |")
    lo, hi = r["kg_range"]
    L.append(f"| Carbon, lowest to highest energy estimate | {num(lo)} to {num(hi)} kg CO2e "
             f"(scored on '{r['scenario']}': {num(r['kg_co2e'])} kg) |")
    if r.get("rationale"):
        L.append(f"| Why that value | {r['rationale']} |")
    L.append("\n<sub>Config: " + ", ".join(layers) + ". Thresholds: scoring.parts. Sources: SOURCES.md. "
             "Energy and carbon are modelled estimates: Anthropic publishes no energy figures for its models.</sub>")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("estimate", nargs="+", help="one or more estimate files; several are compared")
    ap.add_argument("--config")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--chart", action="store_true", help="print only the score ring(s)")
    ap.add_argument("--detail", action="store_true", help="with --chart: add the breakdown of each score")
    args = ap.parse_args()

    cfg, layers = load_config(args.config)
    runs = []
    for path in args.estimate:
        est = json.loads(Path(path).read_text())
        runs.append((est.get("label") or Path(path).stem, evaluate(est, cfg)))
    if args.json:
        print(json.dumps({"config_layers": layers, "results": dict(runs)}, indent=2, default=str))
    elif args.chart:
        rings = [summary(n, r, cfg) for n, r in runs]
        if args.detail:
            print("\n\n".join(f"{ring}\n\n{breakdown(r, cfg)}" for ring, (_, r) in zip(rings, runs)))
            if len(runs) > 1:
                print("\n" + compare(runs))
        else:
            print(side_by_side(rings) if 1 < len(runs) <= 3 else "\n\n".join(rings))
    else:
        print("\n\n---\n\n".join(report(n, r, cfg, layers) for n, r in runs))
        if len(runs) > 1:
            print("\n## Comparison\n\n```text\n" + compare(runs) + "\n```")
    return 0


if __name__ == "__main__":
    sys.exit(main())
