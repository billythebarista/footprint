---
name: footprint
description: Use after an implementation plan is written, to score a feature out of 100 on its return on AI spend (build and runtime) and its environmental cost (carbon, energy, water). Produces a scorecard next to the plan. Trigger with /footprint [path-to-plan].
argument-hint: "[path to plan or spec; defaults to the newest plan]"
---

# Footprint

Score a planned feature out of 100. Half the points are for **ROI**: does the customer value
repay the AI it takes to build and run? Half are for **environmental cost**: how much carbon
does that AI emit, and how much value do you get per kg? Run it after planning, before
building.

You estimate; the scripts calculate. Never do the arithmetic yourself, and never change
constants in the report by hand. Every number comes from config, with sources in
`SOURCES.md`.

Files in this skill's directory (`<skill>` below):
- `scripts/calibrate.py` reads the user's Claude Code logs to measure real tokens per session.
- `scripts/score.py` turns an estimate JSON into the report.
- `scripts/crosscheck.py` compares the energy model with published figures. Run it if the user
  asks how far to trust the numbers.
- `config.default.json` holds all constants. Users override them in
  `~/.config/footprint/config.json` or `<repo>/.footprint.json`, never here.
- `estimate.example.json` shows the input shape.

## Steps

### 1. Find the plan

Use the argument if one was given. Otherwise take the newest file in the usual plan folders
(`docs/superpowers/plans/`, `docs/plans/`, `docs/designs/`, `plans/`) and say which one you
chose. Read the plan and any spec or design doc it links to.

### 2. Customer value

Work out who benefits, what changes for them, and what that is worth per customer per
year. Base it on one of: time saved × the customer's hourly value, revenue the feature
enables, churn it prevents, or cost it removes. Then estimate:

- `customers`: how many could use it. Use `value.context` in the merged config if set.
- `value_per_customer_per_year`
- `adoption` (0–1): the share who will actually use it.
- `confidence` (0–1): how sure you are the value is real. Use about 0.3 for a hunch, 0.5 for a
  plausible case, and 0.8 or more when customers asked for it or data supports it.

If you can't infer the customer count or the value from the plan, the repo or the config,
ask the user once, with AskUserQuestion, giving your best guess as the first option. Put
the reasoning in `rationale`. A one-off or seasonal feature gets `horizon_years: 1`.

### 3. AI inside the feature (runtime)

List every model call the shipped feature will make: LLM calls, embeddings, batch jobs,
background enrichment. If there are none, set `runtime_ai: []` and say so plainly in the
summary. Zero runtime AI is a good result, not a gap.

For each call, estimate:
- `model`: the exact id. It must be in `pricing.models`; if it isn't, tell the user to add
  it to their config.
- `tokens_per_use`: count the real inputs. A system prompt and context are roughly
  characters ÷ 4 tokens; include tool definitions and retrieved records. Put
  `cache_read`/`cache_write` only where the plan uses prompt caching.
- `uses_per_year` = customers × adoption × triggers per customer per year.

Put the working in `assumptions`.

### 4. AI to build it

Run:

```zsh
python3 <skill>/scripts/calibrate.py --since <date 90 days ago> --json
```

Add `--project-filter <repo-folder-name>` when the user has enough history in this repo.
Use the p50 `tokens_per_session` row as `build_ai.tokens_per_session` and `model_share` as
`model_mix`. Drop `<synthetic>` and `unknown`, and any model missing from
`pricing.models`. If there are no logs, leave `tokens_per_session` null; the config
fallback applies, and the report must say so.

Calibrate's "session" is one transcript **plus all its subagents**. A plan run with
subagent-driven development in one orchestrating session is a single, very large session, far
above p50. So estimate the plan's total build tokens first, then express them as sessions:

- **Best: a reference build.** If a similar feature was built recently, find its session (grep
  the plan or branch name in `~/.claude/projects/*/*.jsonl`) and measure it:
  `python3 <skill>/scripts/calibrate.py --session <id-prefix>`. Scale its `tokens` by
  this plan's task count against that plan's task count, and use its `model_share`.
- **Otherwise, per task.** Subagent-driven work, with an implementer and reviewers for each
  task plus review rounds on the PR, costs about 2× the p50 session **per task**. Visual UI
  work with screenshot QA costs more.
  Set `sessions` to the task count and `tokens_per_session` to 2× the p50 row. Say in
  `assumptions` which method you used.

(Calibrated on one real build: an 11-task plan with 31 subagents and 5 review rounds on each
of its 2 PRs used 141M tokens, about 13M per task, against a 7.5M p50 session. The old
"1 session per 2–4 tasks" rule underestimated it 2.3×.)

### 5. Score

Write the estimate next to the plan as `<plan-stem>.footprint.json`, then:

```zsh
python3 <skill>/scripts/score.py <plan-stem>.footprint.json > <plan-stem>.footprint.md
```

The report opens with a ring: one score out of 100, split into ROI and environment points.
Under it is the breakdown: four parts of 25 points, each scored against thresholds in
`scoring.parts`, with the facts behind each part and what would earn the next points.

To print just the ring, add `--chart`; add `--detail` as well for the breakdown. To compare
variants (a cheaper model, fewer calls, or estimate against actual), write one estimate file
per variant, give each a short `"label"`, and run:

```zsh
python3 <skill>/scripts/score.py a.json b.json --chart
```

Read the report. If a number looks wrong, fix the estimate, not the output.

### 6. Report back

Keep the reply short:
- The ring from the top of the report, in a code block, as printed. Do not paste the
  breakdown unless the user asks for it; say it is in the saved report.
- Under it, one line on the part that scored worst and why.
- The one or two cheapest ways to gain points, from "Next points", turned into concrete
  changes to the plan. Typical ones: a smaller model for a runtime call, prompt caching for
  repeated context, batching non-urgent calls (half price on the Anthropic Batch API), fewer
  calls per use, rules instead of AI where rules would do, fewer build sessions, or a
  cheaper subagent model for reading-heavy work.
- Your least certain assumption, and the score if it is wrong. Re-run with the changed
  number rather than guessing.
- The path to the saved report.
- After the feature ships, offer a retro: measure the real build with `calibrate.py --session`,
  put it in a second estimate file and compare the two with `--chart`. That is how the token
  estimates improve.

## Rules

- Estimates are orders of magnitude. Round inputs sensibly and never present false precision.
- Do not hide uncertainty to make a feature look good or bad. Show the range.
- Energy and carbon are modelled: Anthropic publishes no energy figures. When you quote a
  carbon figure, give the report's lowest-to-highest range with it, and say the central
  estimate is a cautious one (`SOURCES.md`, "Where the central estimate sits").
- Build token cost is the API-equivalent price. On a subscription the marginal spend may
  be zero, but energy is used either way.
- Never edit `config.default.json` or `SOURCES.md` to change one result. Overrides go in
  user config, and new sources go into `SOURCES.md` with a citation.
