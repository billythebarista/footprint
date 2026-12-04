# footprint

**Is this feature worth the AI it takes to build and run?**

`footprint` is a thought experiment you can run. It is a skill for Claude Code: after
you plan a feature, type `/footprint` and it gives the plan one score out of 100.

- **50 points for return.** Does the value to customers repay the AI spent building and
  running the feature?
- **50 points for the environment.** How much carbon does that AI emit, and how much value do
  you get for each kilogram?

Here is the same search box, planned two ways. Both are assumed to be worth the same to
customers. One calls a model on every search and the other does not:

```text
     ····█████
   ······███████      Natural language
 ·····       █████
 ····         ██▒▒    45 out of 100: Weak
····    45     ▒▒▒▒   ✗ below the target of 60
 ····  /100   ▒▒▒▒
 ·····       ▒▒▒▒▒    █ ROI          20 of 50
   ········▒▒▒▒▒      ▒ Environment  25 of 50
     ·······▒▒          35 to 45 across energy estimates

     ▒▒▒▒█████
   ▒▒▒▒▒▒███████      OpenSearch
 ▒▒▒▒▒       █████
 ▒▒▒▒         ████    100 out of 100: Great
▒▒▒▒    100    ████   ✓ meets the target of 60
 ▒▒▒▒  /100   ████
 ▒▒▒▒▒       █████    █ ROI          50 of 50
   ▒▒▒▒▒▒▒██████      ▒ Environment  50 of 50
     ▒▒▒▒▒████          95 to 100 across energy estimates
```

The numbers behind these two rings are in
[the worked example](#a-worked-example-two-ways-to-build-search).

## Why this exists

A team now spends AI twice on every feature. It spends it once to build the feature, when
coding agents read and write millions of tokens. It spends it again every time the shipped
feature calls a model. The token bill arrives on an invoice. The electricity, carbon and water
behind those tokens appear nowhere a product team looks.

The plan is the cheapest place to ask whether a feature needs the AI it is about to use. Most
teams never ask, because there is no number to ask about. This tool puts a rough number in
front of you at that moment, so the conversation happens.

These are the questions it is meant to start:

- Does this call need a model, or would a rule do the job?
- Does it need the largest model?
- Two designs give the customer the same thing. Which one uses less?
- How sure are we about the value, and what happens to the score if we are wrong?
- Would we still build this if the carbon were printed on the invoice?

## Read this before you trust a number

This is a thought experiment. It is not a measurement, and it is not settled science.

- **Anthropic publishes no energy figures for its models.** Every energy number here is
  modelled from studies of other companies' models.
- **Those studies disagree by more than ten times.** The tool runs three published sets of
  factors, scores the middle one and shows the range.
- **The default errs high.** Two studies calibrated to production serving suggest that true
  footprints are several times lower than this tool reports, perhaps ten times.
- **Customer value is a guess.** It is the weakest input, and it moves three of the four parts
  of the score.
- **The thresholds are opinions.** That 10 kg of CO2e scores 20 points and 100 kg scores 15 is
  a judgement we made. Change it.

So please do not use this for carbon accounting, sustainability reports, offset claims or
marketing, or to compare one AI provider with another. It is not a commercial product, and
nothing here is for sale.

Two things do hold up. The first is the order of magnitude: "does this feature use ten times
more than that one?" has an answer, even when "how many grams exactly?" does not. The second
is a comparison between two versions of the same feature, because both go through the same
assumptions.

The uncertainty is about how large the footprint is. Nobody disputes that there is one. We
think that is reason enough to look at it while a feature is still only a plan.

## What you get

By default you get a ring: one score, where the points came from, and the range across the
energy estimates. This one is `estimate.example.json`:

```text
     ····█████
   ······███████      example
 ▒▒▒··       █████
 ▒▒▒▒         ████    85 out of 100: Great
▒▒▒▒    85     ████   ✓ meets the target of 60
 ▒▒▒▒  /100   ████
 ▒▒▒▒▒       █████    █ ROI          45 of 50
   ▒▒▒▒▒▒▒▒█████      ▒ Environment  40 of 50
     ▒▒▒▒▒▒▒██          80 to 90 across energy estimates
```

Ask for the breakdown and you get the four parts behind it, each worth 25 points, with the
facts and what would earn the next points:

```text
ROI
  Return on AI spend   25/25 █████████████████████████  227× ($12,000 value / $52.95 of AI)
  Running cost         20/25 ████████████████████·····  $20.40/yr of AI = 0.34% of the value
ENVIRONMENT
  Carbon footprint     15/25 ███████████████··········  10.5 kg CO2e (24.5 kWh, 88.6 L water)
  Value per kg CO2e    25/25 █████████████████████████  $1,143 per kg
Next points:
  Carbon footprint +5: get under 10 kg CO2e (about 95% of the planned AI tokens)
```

After the feature ships, you can measure what the build really used and put it beside the
estimate:

```text
     ····█████                                                   ····█████
   ······███████      estimate                                 ······███████      actual
 ·····       █████                                           ·····       █████
 ····         ████    75 out of 100: Good                    ····         ████    65 out of 100: Good
····    75     ████   ✓ meets the target of 60              ····    65     ████   ✓ meets the target of 60
 ▒▒▒▒  /100   ████                                           ····  /100   ████
 ▒▒▒▒▒       █████    █ ROI          40 of 50                ···▒▒       ▒▒███    █ ROI          35 of 50
   ▒▒▒▒▒▒▒▒▒▒▒██      ▒ Environment  35 of 50                  ▒▒▒▒▒▒▒▒▒▒▒▒▒      ▒ Environment  30 of 50
     ▒▒▒▒▒▒▒▒▒          70 to 85 across energy estimates         ▒▒▒▒▒▒▒▒▒          55 to 75 across energy estimates
```

### The rubric

| Part | Measures | 25 | 20 | 15 | 10 | 5 |
|---|---|---|---|---|---|---|
| **ROI**: Return on AI spend | customer value ÷ AI cost (build + running) | ≥100× | ≥30× | ≥10× | ≥3× | ≥1× |
| **ROI**: Running cost | AI cost per year as % of value per year | no AI | ≤1% | ≤5% | ≤20% | ≤50% |
| **Environment**: Carbon footprint | total kg CO2e, build + running | ≤1 kg | ≤10 kg | ≤100 kg | ≤1 t | ≤10 t |
| **Environment**: Value per kg CO2e | customer value ÷ kg CO2e | ≥1,000 | ≥300 | ≥100 | ≥30 | ≥10 |

Anything below the last column scores 0. The bands are 80+ Great, 60+ Good (the default
target), 40+ Weak, and below 40 Rethink.

Two reference points for the environment thresholds:

- The lowest value-per-kg step, 10 per kg, is about 3× the world economy's average of about
  $3 of GDP per kg of CO2 ([S19](#money), [S20](#money)).
- A median Claude Code session on the authoring machine emits about 0.2 kg CO2e (0.07 to 0.8
  across the energy estimates).

The carbon thresholds are a factor of 10 apart because the energy estimates are that
uncertain.

## A worked example: two ways to build search

A product needs a search box and expects 100,000 searches a month. There are two plans:

- **Natural language.** People type a question in plain English and a model turns it into a
  search. Each search costs about $0.008 in tokens: 3,000 input and 200 output tokens on
  Sonnet 5.5.
- **OpenSearch.** Keyword search with filters. No model runs when someone searches.

To isolate the AI, we assume that both are worth the same to customers, $50,000 a year, and
that both take the same six sessions to build. The $50,000 is invented.

| Over two years | Natural language | OpenSearch |
|---|---|---|
| AI spend | $19,218 | $18 |
| Return on AI spend | 5.2× | 5,488× |
| Running cost | $9,600 a year, 19.2% of the value | none |
| Electricity | 2,172 kWh | 2 kWh |
| Carbon, central estimate | 932 kg CO2e | 0.9 kg CO2e |
| Carbon, low to high | 736 to 1,778 kg | 0.3 to 3.5 kg |
| Value per kg CO2e | $107 | $110,013 |
| **Score** | **45** (35 to 45) | **100** (95 to 100) |

What the example shows:

- **The running matters far more than the build.** Building either version costs about $18 of
  AI and emits under 1 kg of CO2e. The 2.4 million searches cost $19,200 and emit about
  930 kg.
- **The score depends on the value.** At $25,000 a year the natural language version scores
  30, at $100,000 it scores 50, and it reaches the target of 60 at $250,000. OpenSearch
  scores 100 at every one of these.
- **A smaller model changes the answer.** The same call on Haiku 5.5 costs $0.0004 a search,
  or $480 a year, and emits 234 kg (184 to 447). That version scores 75. It only counts if the
  smaller model understands the questions as well as the larger one, which you would have to
  test.

```text
                         ROI   Running    Carbon  Value/kg   Score
Natural language       10/25     10/25     10/25     15/25      45
OpenSearch             25/25     25/25     25/25     25/25     100
Smaller model          25/25     20/25     10/25     20/25      75
```

What the example leaves out:

- **OpenSearch is not free of carbon.** The tool counts AI tokens and nothing else. It ignores
  the electricity and hosting of the search cluster, so 100 means "no AI when it runs" and
  does not mean "no footprint". A natural language search usually needs the same cluster
  underneath.
- **The two may not be worth the same.** If natural language search finds what keyword search
  misses, its value is higher and the gap narrows. The tool cannot tell you that. Your
  customers can.

To run it yourself:

```zsh
python3 scripts/score.py examples/search-natural-language.json examples/search-opensearch.json examples/search-natural-language-small-model.json --chart --detail
```

## Install and run

Clone or copy this folder to `~/.claude/skills/footprint` (for you) or to
`.claude/skills/footprint` inside a repo (for a team). It needs Python 3.10 or later
and nothing else.

```zsh
git clone https://github.com/billythebarista/footprint ~/.claude/skills/footprint
```

In Claude Code, after you have a plan:

```zsh
/footprint docs/plans/my-feature.md
```

Claude reads the plan, estimates the value and the tokens, measures your typical build session
from your own Claude Code logs, and saves a report next to the plan. `SKILL.md` has the steps.

The scripts also run on their own:

```zsh
python3 scripts/score.py estimate.example.json      # full report: ring, breakdown, facts
python3 scripts/score.py est.json --chart           # just the ring
python3 scripts/score.py est.json --chart --detail  # ring plus breakdown
python3 scripts/score.py a.json b.json --chart      # compare variants side by side
python3 scripts/calibrate.py --since 2026-09-01     # your typical session, in tokens
python3 scripts/calibrate.py --session <id-prefix>  # what one past build really used
python3 scripts/crosscheck.py                       # the energy model against published figures
```

## How the numbers are worked out

- **Customer value** = customers × value per customer per year × adoption × confidence ×
  years. Claude estimates these from the plan and asks you if it cannot.
- **AI cost** = tokens × list price, by model and by token type.
- **Energy** = tokens × Wh per million tokens (by token type) × a model multiplier ×
  data-centre overhead. There are three sets of factors:

  | Wh per million tokens | Fresh input | Output | Cache read | Built from |
  |---|---|---|---|---|
  | low | 290 | 870 | 1% of input | Google's measured median Gemini prompt ([S1](#energy), [S5](#energy)) |
  | central (scored) | 390 | 1,950 | 10% of input | Epoch AI's GPT-4o estimate, long-context case ([S2](#energy), [S3](#energy)) |
  | high | 700 | 2,100 | 25% of input | defaults for a less optimised provider ([S5](#energy)) |

- **Model multiplier**: Fable 1.5, Opus 1.0, Sonnet 0.6, Haiku 0.15.
- **Carbon** = energy × (the US grid average of 384 g CO2e/kWh, plus 45 g/kWh for making the
  hardware and building the data centre).
- **Water** = the water used to generate the electricity plus cooling water. It is reported
  but not scored.

Every constant is in `config.default.json`. [`SOURCES.md`](SOURCES.md) gives the source of
each one, the alternatives, what could not be verified, and the assumptions that have no
source at all.

`scripts/crosscheck.py` runs the tokens behind published figures through all three sets, so
you can see where the model sits:

```text
Published figure                      Source   Published        low    central       high
Median Gemini text prompt             S1         0.24 Wh    0.25 Wh    0.38 Wh    0.60 Wh
Claude 3.7 Sonnet, 100 in / 300 out   S7         0.95 Wh    0.20 Wh    0.36 Wh    0.48 Wh
Claude 3.7 Sonnet, 1k in / 1k out     S7         2.99 Wh    0.79 Wh    1.36 Wh    1.92 Wh
Claude 3.7 Sonnet, 10k in / 1.5k out  S7         5.67 Wh    2.88 Wh    3.96 Wh    6.94 Wh
8 weeks of Claude Code, 3.2B tokens   S4         170 kWh     70 kWh    194 kWh    758 kWh
```

## The research behind it

None of the research is ours. The tool applies other people's published work, and they are
not responsible for how it is used here. The ids match [`SOURCES.md`](SOURCES.md), which says
what each source found and how far we checked it.

### Energy

- **S1** Elsworth et al. (Google), [*Measuring the environmental impact of delivering AI at Google scale*](https://arxiv.org/abs/2508.15734), 2025. A measured figure for a median Gemini prompt. Basis of the low estimate.
- **S2** Epoch AI, [*How much energy does ChatGPT use?*](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use), 2025. A modelled estimate for GPT-4o. The root of the central estimate.
- **S3** Simon Couch, [*Electricity use of AI coding agents*](https://www.simonpcouch.com/blog/2026-01-20-cc-impact/), 2026. Per-token factors for Claude Code's token types. The central estimate.
- **S4** Zeke Hausfather, [*The real energy use of agentic AI*](https://skepticalscience.com/print.php?n=6600), 2026. Eight weeks of real Claude Code logs. Source of the cache-read ratios.
- **S5** Watershed, [*Estimating GHG emissions from AI use: framework for corporate-level measurement*](https://watershed.com/en-GB/blog/ai-emissions-framework), 2026. The method, and the low and high factors.
- **S6** Oviedo et al. (Microsoft), [*Energy use of AI inference, efficiency pathways, and test-time scaling*](https://arxiv.org/abs/2509.20241), *Joule*, 2026 ([doi](https://doi.org/10.1016/j.joule.2026.102430)). Finds that widely cited estimates are 4 to 20 times too high. Cross-check.
- **S7** Jegham et al., [*How hungry is AI?*](https://arxiv.org/abs/2505.09598), 2025. Estimates for 30 models from public benchmarks. Cross-check, and the top of the published range.
- **S8** Sustainable AI Group, [CLEER dataset](https://github.com/sustainableaigroup/CLEER) ([dashboard](https://cleerdash.sustainableaigroup.com/), [technical report](https://reports.sustainableaigroup.com/CLEER-Tech-Report)), 2026. Per-session estimates for Claude models, 8 to 20 times lower than our central estimate. Used for the model multipliers and as a cross-check.
- **S9** EcoLogits, [LLM inference methodology](https://ecologits.ai/latest/methodology/llm_inference/) and [model registry](https://github.com/genai-impact/ecologits/blob/main/ecologits/data/models.json). An open bottom-up model. Used for data-centre overhead and the model multipliers.
- **S10** Pizzini Cavagna et al., [*The SIMPLE law for energy cost of LLM inference*](https://arxiv.org/abs/2611.03330), 2026. Shows why cached tokens still cost energy.
- **S11** Niu et al., [*TokenPowerBench*](https://arxiv.org/abs/2512.03024), 2025. Measures how energy per token grows with model size and prompt length.
- **S12** Caravaca et al., [*From prompts to power*](https://arxiv.org/abs/2511.05597), 2025. Measurements across 155 open models. Context.
- **S13** Mistral AI, [*Our contribution to a global environmental standard for AI*](https://mistral.ai/news/our-contribution-to-a-global-environmental-standard-for-ai), 2025. A lifecycle assessment of one model. Context.
- **S14** Sam Altman, [*The gentle singularity*](https://blog.samaltman.com/the-gentle-singularity), 2025. A per-query figure for ChatGPT, with no method. Context.
- **S15** claude-carbon, [METHODOLOGY.md](https://github.com/metztim/claude-carbon/blob/main/METHODOLOGY.md). An open Claude Code tracker. One input to the model multipliers.

### Grid, water and data centres

- **S16** Ember, [Global Electricity Review 2026](https://ember-energy.org/latest-insights/global-electricity-review-2026/major-countries-and-regions). The carbon intensity of electricity by country. The default grid figure.
- **S17** US EPA, [eGRID summary data](https://www.epa.gov/egrid/summary-data), and Cornerstone, [*Making eGRID 2024 data easily accessible*](https://www.cornerstonedata.org/blog/egrid2024). Alternative US grid figures.
- **S18** Li, Yang, Islam and Ren, [*Making AI less "thirsty"*](https://arxiv.org/abs/2304.03271), 2025. Both water defaults.

### Money

- **S19** World Bank, [GDP (current US$)](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD). World output.
- **S20** Global Carbon Project, [*Fossil fuel CO2 emissions hit record high in 2025*](https://globalcarbonbudget.org/fossil-fuel-co2-emissions-hit-record-high-in-2025/). With S19, the world's value per kg of CO2.
- **S21** Anthropic, [pricing](https://platform.claude.com/docs/en/about-claude/pricing). Token prices.

### Also read, not used

- muxup, [*Per-query energy consumption of LLMs*](https://muxup.com/2026q1/per-query-energy-consumption-of-llms).
- Chung et al., [*The ML.ENERGY benchmark*](https://arxiv.org/abs/2505.06371), 2025.

### Citing

[`CITATION.cff`](CITATION.cff) lists every source above with its full author list, in a form
that GitHub and reference managers can read. If you quote a number from this tool, cite the
study it came from. Cite this tool only for the scoring method.

## Where it is weak

- The central estimate is cautious. It is higher than the estimates that are measured or
  calibrated to production serving (S1, S6, S8) and lower than the ones built from public
  benchmarks (S7).
- Cache reads are about 96% of the tokens in a Claude Code session, and their energy is the
  least certain factor: somewhere between 1% and 25% of a fresh input token.
- The energy factors come from other providers' models. The low set comes from Gemini and
  the central set from an estimate for GPT-4o.
- Customer value is a guess. The skill writes its reasoning into the estimate so that you can
  challenge it.
- Model training is not counted. Nobody outside the providers knows how to spread it over
  tokens.
- Carbon uses the average US grid. Renewable-energy contracts are not counted.
- Human time is not scored. The tool looks only at the AI a feature uses.

## Make it your own

Don't edit `config.default.json`. Put overrides in `~/.config/footprint/config.json`
(for you) or `.footprint.json` at the root of your repo (for a team). The layers are
merged in that order, then `--config`:

```json
{
  "currency": "GBP",
  "usd_to_currency": 0.79,
  "value": { "context": { "customers": 40, "notes": "paying customers" } },
  "scenario": "low",
  "carbon": { "grid_g_co2e_per_kwh": 210 },
  "scoring": {
    "target": 70,
    "parts": { "carbon": { "max": 35 } }
  }
}
```

- **Thresholds and weights**: in `scoring.parts`, each part has `steps` (`[threshold, points]`,
  best first) and a `max`. Raise a part's `max` and its steps' points to weight it more. The
  total is always rescaled to 100.
- **Currency**: token prices are in USD, and `usd_to_currency` converts them. Customer values
  and the value-per-kg thresholds are in your own currency.
- **Energy estimate**: `scenario` picks the set of factors that the headline score uses
  (`low`, `central` or `high`). Edit a set, or add your own, under `energy.scenarios`.
- **Where the models run**: set `carbon.grid_g_co2e_per_kwh` for your region and `energy.pue`
  for your data centre. `SOURCES.md` lists common values.
- **Other models**: add their prices under `pricing.models` and a multiplier under
  `energy.model_class`.

## Tell us where it is wrong

If you think a number here is wrong, you may well be right. Open an issue with a source, and
say which constant in `config.default.json` it should change. Measured figures from anyone
who runs these models would improve this more than anything else.

## Licence

The code and text are licensed under the [Apache License 2.0](LICENSE). You may use, change
and share them, at work or anywhere else, as long as you keep the licence and the notices.
They come with no warranty.

Whoever you are, please do not quote the tool's numbers in marketing or in formal reporting.
That is a request and not a term of the licence.

The research belongs to its authors. The CLEER dataset (S8) is licensed CC BY-NC 4.0, which
does not allow commercial use. This repository cites a few of its figures with attribution
and includes none of its data. If you use CLEER's data directly, its licence applies to you.
