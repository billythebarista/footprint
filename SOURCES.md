# Sources and assumptions

Every default in `config.default.json` cites an id below. Each source was re-read on
2026-12-02, and the figures quoted here were checked against the source text unless the
entry says otherwise.

## Read this first

- **Anthropic publishes no energy figures for its models**, per prompt or per token. Google
  (S1) and Mistral (S13) have published per-prompt figures for their own products. Every
  per-token number here is a modelled estimate.
- **The estimates disagree by more than 10×.** The tool reports a low, central and high
  estimate built from three published sets of factors, scores the central one, and shows the
  range.
- **The central estimate is cautious, not neutral.** It sits above the estimates that are
  measured or calibrated to production serving (S1, S6, S8) and below the ones built from
  public benchmarks (S7). See [Where the central estimate sits](#where-the-central-estimate-sits).
- Treat the output as an order-of-magnitude guide for comparing features, not as an
  emissions inventory. The rubric scores carbon in steps of 10× for that reason.

## How energy is calculated

```text
kWh    = tokens × Wh per million tokens × model multiplier × (PUE ÷ overhead already in the factors)
kg CO2e = kWh × (grid intensity + embodied carbon per kWh)
litres  = kWh × off-site water + (kWh ÷ PUE) × on-site water
```

This is the "Activity Tier" equation of the Watershed framework (S5), with two additions the
framework itself calls for: a lower factor for cached input, and model-specific values.

### The three sets of factors

Wh per million tokens, as published:

| | Fresh input | Output | Cache read | Cache write | Overhead inside | Where it comes from |
|---|---|---|---|---|---|---|
| **low** | 290 | 870 | 1% of input | 125% of input | none | S5 "hyperscaler" defaults, back-solved from Google's measured median Gemini prompt (S1) |
| **central** | 390 | 1,950 | 10% of input | 125% of input | about 1.18 | S3, back-solved from Epoch AI's 100k-token GPT-4o estimate (S2) |
| **high** | 700 | 2,100 | 25% of input | 125% of input | none | S5 "unknown provider" defaults, for a less optimised serving stack |

After the default PUE of 1.14 is applied once, the central set is 377 / 1,884 / 38 / 471 Wh
per million input / output / cache-read / cache-write tokens (`scripts/crosscheck.py` prints
all three).

Things to know about these numbers:

- **The central set is a price ratio in disguise.** S3 splits Epoch's estimate across token
  types by Anthropic's prices, so every token type works out at 78 Wh per dollar of Opus 4.5
  list price. Its author calls it "napkin math" and says of the cache factors "I have no idea
  if these are reasonable guesses". It is the default because it is the only published set
  made for Claude Code's token types, and S4 reaches a consistent total from measured logs.
- **It uses the pessimistic of Epoch's cases.** S3 takes the 100k-token case. Epoch's
  10k-token case gives about 200 / 990, which is close to the low set here. Two independent
  routes (Epoch's GPT-4o estimate and Google's measurement) therefore agree on roughly
  200–330 input and 900–1,000 output for shorter contexts.
- **Cache reads are the weakest number, and they dominate agentic work.** In Claude Code
  logs, 96–97% of tokens are cache reads (S4, and the authoring machine's own logs). The 1%,
  10% and 25% ratios are the bounds S4 uses; 10% is a price ratio, not a measurement. The
  physics says the cost is real but not constant: a cached token skips the prefill pass, but
  the model still attends over it for every token it generates (S10). So the true ratio
  rises with the length of the reply.
- **A constant factor per token is an approximation.** Energy per output token grows with
  context length (S10, S11), which is why factors derived from long-context cases are higher.
  S5 notes that constant factors "will tend to undercount long-context and agentic workloads".
- **Output to input is 3:1 in the low and high sets and 5:1 in the central set.** 3:1 is
  the decode-to-prefill ratio S5 takes from the serving literature; 5:1 is Anthropic's price ratio.
- **Cache writes at 125% of input is also a price ratio.** Physically a cache write is an
  ordinary prefill pass whose result is kept.

### Data-centre overhead (PUE)

Default **1.14**, the upper end for the clouds that serve Claude: AWS 1.14 (S7), Anthropic
1.09–1.14 (S9), Google 1.09 (S1), hyperscaler default 1.10 (S5). S5 gives 1.45 as the US
average (LBNL, 2024) and 1.56 as the global average (Uptime Institute, 2024); use one of
those if you self-host.

Epoch's figures (S2), and so the central factors, already count 1,500 W per GPU against
1,275 W of server power. That is about 1.18 of overhead, which the tool divides out before
applying PUE. An earlier version of this tool multiplied by PUE on top and overstated the
central estimate by 14%.

### Model multipliers

| Family | Default | S8 CLEER (per session, Opus 5 = 1) | S9 EcoLogits sizes through its formula | S15 claude-carbon (from prices) |
|---|---|---|---|---|
| Fable | 1.5 | 1.7–1.8 (Fable 5) | 1.4 (5.2), 1.6 (5.1) | not covered |
| Opus | 1.0 | 1.0 | 1.0 | 1.0 |
| Sonnet | 0.6 | 0.45–0.7 (4.6 and 5) | 0.63 | 0.5 |
| Haiku | 0.15 | 0.05–0.2 (4.5 and 3.5) | 0.45 | 0.15 |

No source measures these. S8 infers them from open models of similar capability, S9 from
guessed parameter counts, S15 from prices. S7 contradicts all three for one older pair: it
puts Claude 3.5 Haiku no lower than Claude 3.7 Sonnet. S11 measured the general shape on
open models: a 70× larger model used 7.3× the energy per token.

### Carbon

- **Grid: 384 gCO2e/kWh**, the US average for 2025 (S16). Every study that models Claude
  inference places it in US data centres (S4, S7, S9, S15). The figure is location-based:
  renewable-energy contracts are not counted, because a decision about new load is about the
  grid that load lands on.

  | Alternative | gCO2e/kWh | Source |
  |---|---|---|
  | US, EPA eGRID 2023 | 350 | S17 |
  | US, eGRID 2024 as rebuilt by Cornerstone | 341 | S17, as cited by S4 and S5 |
  | US Mid-Atlantic (RFCE) | 272–282 | S17, S5 |
  | World | 458 | S16 |
  | EU | 210 | S16 |
  | China | 525 | S16 |
  | India | 670 | S16 |
  | On-site gas generation | 640 | S8's default scenario |

- **Embodied: 45 gCO2e/kWh** for hardware manufacture and data-centre construction. Four
  sources land between 36 and 50:
  - Google's Scope 1 and 3 emissions are 0.010 g for a 0.24 Wh prompt, which is 42 g/kWh (S1).
  - S8 uses 38 g/kWh for hardware and 7 for construction.
  - S5's default of 0.017 kg per million tokens covers the accelerator card only. At S5's own
    energy factors that is about 36 g/kWh, and S5 says hosts, racks and buildings add 25–40%.
  - S9's hardware constants give about 42 g/kWh amortised over three years at 70% load (our
    arithmetic).

  An earlier version added 17% to operational carbon, from a split in a Mistral infographic
  (S13) that could not be found in the page text.
- **Training is not counted.** S5 recommends reporting it separately because it "carries the
  highest uncertainty of any term". Its illustrative figure is 0.1 kg CO2e per million tokens,
  from a guessed 10,000 t per model spread over a guessed 100 trillion lifetime tokens. That
  denominator does not count cache reads, so it cannot be applied to Claude Code token totals.

### Water (reported, not scored)

- **Off-site: 3.14 L per kWh**, the US average water consumed in generating electricity
  (S18, v5). Other published values are 4.35 and 5.11 (S18, S7).
- **On-site: 0.55 L per kWh of IT energy**, the US average (S18). Published values for the
  clouds that serve Claude run from 0.13 to 1.15 (S9: 0.13–0.99 for Anthropic; S7: 0.18 for
  AWS; S1: 1.15 for Google).

## Where the central estimate sits

`python3 scripts/crosscheck.py` runs the tokens behind each published figure through all
three sets:

| Published figure | Published | low | central | high |
|---|---|---|---|---|
| Median Gemini text prompt, measured (S1). Tokens assumed by S5: 375 in, 125 out | 0.24 Wh | 0.25 Wh | 0.38 Wh | 0.60 Wh |
| Claude 3.7 Sonnet, 100 in / 300 out, modelled (S7) | 0.95 Wh | 0.20 Wh | 0.36 Wh | 0.48 Wh |
| Claude 3.7 Sonnet, 1k in / 1k out (S7) | 2.99 Wh | 0.79 Wh | 1.36 Wh | 1.92 Wh |
| Claude 3.7 Sonnet, 10k in / 1.5k out (S7) | 5.67 Wh | 2.88 Wh | 3.96 Wh | 6.94 Wh |
| 8 weeks of Claude Code, 3.2B tokens (S4; published range 70–330 kWh) | 170 kWh | 70 kWh | 194 kWh | 758 kWh |

Three further checks that cannot be put in that table:

- **A real build.** A 141M-token, 795-call Claude Code build measured with `calibrate.py`
  comes to 7.9 kWh on the central estimate (2.6 to 32), or 10 Wh per model call. S5 puts an
  agentic workflow at 50–500 Wh for 5–50 frontier calls, which is also about 10 Wh per call.
- **CLEER is much lower (S8).** CLEER publishes energy and list-price cost per session on the
  same tokens, for Claude Opus 5 among others: 4.4–4.6 Wh per dollar for agentic sessions and
  11.6–12.6 Wh per dollar for chat, at a PUE of 1.45. On the same basis the central set here
  is about 96 Wh per dollar and the low set 50–84 for fresh tokens. So CLEER is roughly 8×
  below the central estimate for chat and 20× below it for agentic work, and below the low
  estimate too. CLEER does not publish per-token factors, so it cannot be used as a
  scenario. Its confidence rating for Opus 5 is 0.47 ("weaker") and for Fable 5 0.13
  ("extrapolated").
- **Benchmarks overstate production (S6).** Oviedo et al. estimate a median of 0.31 Wh per
  query (interquartile range 0.16–0.60) for frontier-scale models under realistic serving, and
  conclude that widely cited estimates are overstated by 4–20×. S5 makes the same point
  about S7 specifically: its estimate for a medium Gemini prompt is "an order of magnitude
  above" Google's measured 0.24 Wh.

What this means: the central estimate is higher than every estimate that is measured or
calibrated to production serving, and lower than the benchmark-based estimates for Claude.
If CLEER and S6 are right, real footprints are several times lower than this tool reports,
perhaps ten times. The central set is kept as the default because it errs towards
over-counting, and because it is the only published per-token set built for this workload.
Change `scenario` to `"low"` in your config if you would rather score on the lower set.

## Sources

### Energy per prompt, token or session

| Id | Source | What it says, and how it is used |
|---|---|---|
| S1 | Elsworth et al. (Google), [*Measuring the environmental impact of delivering AI at Google scale*](https://arxiv.org/abs/2508.15734) (Aug 2025) | Measured, first-party, not externally verified. Median Gemini Apps text prompt: **0.24 Wh, 0.03 gCO2e, 0.26 mL** of water, counting accelerators, host, idle capacity and overhead (PUE 1.09). The carbon figure is market-based; Scope 1 and 3 are 0.010 g of it. On-site water 1.15 L/kWh. No token count is given. Basis of the low factor set (through S5) and of the embodied figure. |
| S2 | Epoch AI, [*How much energy does ChatGPT use?*](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use) (Feb 2025) | Modelled. GPT-4o: about **0.3 Wh** for a typical query, about 2.5 Wh with a 10k-token input, about 40 Wh with 100k. Counts 1,500 W per GPU, including server and data-centre overhead. The root of the central factor set. |
| S3 | Simon Couch, [*Electricity use of AI coding agents*](https://www.simonpcouch.com/blog/2026-01-20-cc-impact/) (Jan 2026) | **The central factors: 390 input, 490 cache write, 39 cache read, 1,950 output**, Wh per million tokens. Back-solved from S2's 100k-token case and split by Anthropic's price ratios, with no adjustment for model size and no separate PUE. Median Claude Code session: 41 Wh, 592k tokens. |
| S4 | Zeke Hausfather, [*The real energy use of agentic AI*](https://skepticalscience.com/print.php?n=6600) (Aug 2026) | Eight weeks of his own Claude Code logs: 3.2B tokens, **96% cache reads, 0.4% output**, about **170 kWh (70–330)**, median session about 0.6 kWh. Cache reads at 10% of input, with 1% and 25% as bounds: the source of the cache-read ratios here. States the uncertainty as "a factor of ~2 in either direction". Logs must be deduplicated by message id (a naive sum is about 2.2× too high), which `calibrate.py` does. |
| S5 | Watershed, [*Estimating GHG emissions from AI use: framework for corporate-level measurement*](https://watershed.com/en-GB/blog/ai-emissions-framework) (white paper, Jul 2026) | The closest thing to a standard method. Electricity = (input × EI_in + output × EI_out) × PUE. Defaults: **hyperscaler 0.29 / 0.87 Wh per 1,000 tokens, PUE 1.10; unknown provider 0.70 / 2.1, PUE 1.56**; grid 341 g/kWh; embodied 0.017 kg per million tokens; training 0.1 kg per million tokens, reported separately. Source of the low and high factor sets. Says that per-token constants undercount long-context work and that cached input should be given a lower factor. |
| S6 | Oviedo et al. (Microsoft), [*Energy use of AI inference, efficiency pathways, and test-time scaling*](https://arxiv.org/abs/2509.20241), *Joule* (2026), [doi:10.1016/j.joule.2026.102430](https://doi.org/10.1016/j.joule.2026.102430) | Modelled, production-realistic. Frontier models over 200B parameters on H100s: median **0.31 Wh per query (IQR 0.16–0.60)**; 3.91 Wh (2.15–7.05) for queries 15× longer. "Widely cited estimates are overstated by 4-20x." Cross-check only. Only the abstract was read. |
| S7 | Jegham et al., [*How hungry is AI?*](https://arxiv.org/abs/2505.09598) (v6, Nov 2025) | Modelled from public API speeds and assumed hardware, for 30 models. Claude 3.7 Sonnet: 0.95 / 2.99 / 5.67 Wh for short, medium and long prompts; Claude 3.5 Haiku is no lower. AWS: PUE 1.14, on-site water 0.18 L/kWh, off-site 5.11. Cross-check, and the upper end of the published range. |
| S8 | Sustainable AI Group, [CLEER dataset](https://github.com/sustainableaigroup/CLEER), version CLEER-Text-0926 (data of 29 Sep 2026); [dashboard](https://cleerdash.sustainableaigroup.com/), [technical report](https://reports.sustainableaigroup.com/CLEER-Tech-Report) | Modelled: closed models are matched to open models of similar capability, measured on known hardware. Per-session energy for 15 Claude models, counting accelerator, host, idle capacity and cooling (PUE 1.45), plus embodied and construction carbon. Claude Opus 5: 0.46 Wh for a single question, 43 Wh for a typical agentic session. Used for the model multipliers, the embodied figure and the cross-check. The data is licensed CC BY-NC 4.0; nothing from it is redistributed here beyond the cited figures. |
| S9 | EcoLogits, [LLM inference methodology](https://ecologits.ai/latest/methodology/llm_inference/) and [model registry](https://github.com/genai-impact/ecologits/blob/main/ecologits/data/models.json) | Open-source bottom-up tool. Energy per output token is a linear function of active parameters. Its registry guesses the sizes of Claude models (every entry is flagged "model-arch-not-released"). Anthropic: PUE **1.09–1.14**, on-site water 0.13–0.99 L/kWh. Used for PUE, model multipliers and the embodied cross-check. |
| S10 | Pizzini Cavagna et al., [*The SIMPLE law for energy cost of LLM inference*](https://arxiv.org/abs/2611.03330) (Nov 2026) | A physical model fitted to GPU measurements of 1B–9B models. Finds that "prefix caching removes most of the prefill cost (−93%)" but "the KV-cache term is unaffected": the cached context "must still be read and attended to at every decoding step". Its long-context figures are extrapolations of the fit. Supports a non-zero cache-read factor; no number is taken from it. |
| S11 | Niu et al., [*TokenPowerBench*](https://arxiv.org/abs/2512.03024) (Dec 2025, AAAI 2026) | Measured at node level on H100s. "For LLaMA-3, moving from 1 B to 70 B parameters increases energy per token by 7.3×"; going from a 2k to a 10k prompt roughly triples energy per token on a 70B model. Supports sub-linear model multipliers. |
| S12 | Caravaca et al., [*From prompts to power*](https://arxiv.org/abs/2511.05597) (Nov 2025) | Measured, GPU only, 155 open models. Finds that "output tokens have a much stronger impact than input tokens". Context only. |
| S13 | Mistral AI, [*Our contribution to a global environmental standard for AI*](https://mistral.ai/news/our-contribution-to-a-global-environmental-standard-for-ai) (Jul 2025) | Lifecycle assessment of Mistral Large 2: **1.14 gCO2e and 45 mL of water per 400-token response**, training included. Context only. |
| S14 | Sam Altman, [*The gentle singularity*](https://blog.samaltman.com/the-gentle-singularity) (Jun 2025) | About 0.34 Wh and 0.000085 gallons of water per average ChatGPT query. No method published. Context only. |
| S15 | claude-carbon, [METHODOLOGY.md](https://github.com/metztim/claude-carbon/blob/main/METHODOLOGY.md) | Open-source Claude Code tracker. Haiku 0.3, Sonnet 1.0, Opus 2.0 J per token; the Haiku and Opus figures are inferred from price ratios and marked low confidence. Used as one input to the model multipliers. |

### Grid, water and data centres

| Id | Source | What it says, and how it is used |
|---|---|---|
| S16 | Ember, [Global Electricity Review 2026](https://ember-energy.org/latest-insights/global-electricity-review-2026/major-countries-and-regions) | Carbon intensity of electricity in 2025: **US 384**, world 458, EU 210, China 525, India 670 gCO2e/kWh. Source of the default grid figure. |
| S17 | US EPA, [eGRID summary data](https://www.epa.gov/egrid/summary-data) (2023 data, released Jan 2025); Cornerstone, [*Making eGRID 2024 data easily accessible*](https://www.cornerstonedata.org/blog/egrid2024) (Mar 2026) | EPA: US average 770.9 lb CO2e/MWh, i.e. **350 g/kWh**; subregions from 243 (upstate New York) to 1,549 lb/MWh. The EPA has not published 2024 data. Cornerstone rebuilt it from the EPA's code; S4 and S5 cite its US average as **341 g/kWh**. That figure was seen only as cited. |
| S18 | Li, Yang, Islam & Ren, [*Making AI less "thirsty"*](https://arxiv.org/abs/2304.03271) (v5, Mar 2025) | US averages: **3.14 L consumed per kWh** generated; on-site 0.55 L per kWh of IT energy. Source of both water defaults. |

### Money

| Id | Source | What it says, and how it is used |
|---|---|---|
| S19 | World Bank, [GDP (current US$)](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD), read from the [API](https://api.worldbank.org/v2/country/WLD/indicator/NY.GDP.MKTP.CD?format=json&date=2022:2025) | World GDP: $111.67 trillion in 2024, **$118.35 trillion in 2025**. |
| S20 | Global Carbon Project, [*Fossil fuel CO2 emissions hit record high in 2025*](https://globalcarbonbudget.org/fossil-fuel-co2-emissions-hit-record-high-in-2025/) (13 Nov 2025) | Fossil CO2 emissions projected at **38.1 billion tonnes** for 2025. With S19: about **$3 of output per kg of CO2**. The lowest value-per-kg step in the rubric (10 per kg) is about 3× that. |
| S21 | Anthropic, [pricing](https://platform.claude.com/docs/en/about-claude/pricing) | Token prices per model, checked 2026-12-02 against the API reference bundled with Claude Code. Cache writes cost 1.25× input (5-minute) or 2× (1-hour). |

### Also read, not used

- [muxup, *Per-query energy consumption of LLMs*](https://muxup.com/2026q1/per-query-energy-consumption-of-llms): modelled Wh per query from SemiAnalysis InferenceMAX data. No caching and no per-token figures.
- [ML.ENERGY benchmark](https://arxiv.org/abs/2505.06371): measured, GPU only, per generation. Finds that estimates from rated power overstate by up to 4.1×.

## What could not be verified

- **Uptime Institute's industry-average PUE** is behind a sign-up form. The 1.56 used here is
  the 2024 survey figure as cited by S5.
- **IEA pages** refuse automated reading, so the IEA figures in an earlier version were
  dropped. S20 replaces them.
- **The 341 g/kWh eGRID 2024 figure** was seen only as cited by S4 and S5, not in
  Cornerstone's own data.
- **S6** was read as an abstract only, and **S11**'s per-model figures are in charts, so only
  its stated ratios are quoted.
- **Mistral's lifecycle split** (S13) is in an image, not the page text, so it is no longer
  used.

## Assumptions without a direct source

Replace these if you have better data:

- **Factors from other providers' models apply to Claude.** The low set comes from Gemini,
  the central set from a GPT-4o estimate.
- **Model multipliers.** Every published value is an inference from prices, guessed sizes or
  proxy models.
- **Cache reads cost 1–25% of fresh input, and cache writes 125%.** Price ratios used as
  energy ratios.
- **Inference runs on the US grid in a hyperscale data centre.** Set `carbon.grid_g_co2e_per_kwh`
  and `energy.pue` if you know better.
- **Embodied carbon scales with energy.** It really scales with hardware time, which energy
  tracks only roughly.
