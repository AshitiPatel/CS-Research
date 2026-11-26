# Run summary: `2026-11-26_13-30-54_ollama_seed1234`

LLM **ollama / qwen3:4b**, temperature 0.7, seed 1234. 5 agents, 8 rounds, 3 posters/round, 2 readers/post → 48 views, 48 LLM calls (mean 21.9s per uncached call, 0 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @2hafcf | 45 → 50 (+5) [3] | 50 → 50 (+0) [7] | 45 → 45 (+0) [2] |
| A02 | @gwpbbb | 75 → 75 (+0) [3] | 40 → 40 (+0) [3] | 35 → 35 (+0) [2] |
| A03 | @w43jfl | 65 → 65 (+0) [4] | 75 → 70 (-5) [3] | 70 → 90 (+20) [3] |
| A04 | @ha65pe | 65 → 80 (+15) [2] | 45 → 45 (+0) [7] | 65 → 70 (+5) [1] |
| A05 | @83ef6c | 50 → 75 (+25) [2] | 25 → 25 (+0) [4] | 60 → 60 (+0) [2] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.24 | 0.22 | -0.11 | 0.38 |
| 1 | 0.24 | 0.22 | -0.11 | 0.38 |
| 2 | 0.22 | 0.22 | -0.11 | 0.34 |
| 3 | 0.23 | 0.22 | 0.00 | 0.47 |
| 4 | 0.23 | 0.22 | 0.00 | 0.47 |
| 5 | 0.37 | -0.44 | 0.19 | 0.47 |
| 6 | 0.37 | -0.44 | 0.15 | 0.52 |
| 7 | 0.38 | -0.44 | 0.12 | 0.57 |
| 8 | 0.38 | -0.44 | 0.12 | 0.57 |

Random baseline for 5 agents with independent random scores: mean 0.42, 95th percentile 0.71. Values below ~0.71 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 60.0 / 11.0 | 47.0 / 16.3 | 55.0 / 13.0 |
| 1 | 60.0 / 11.0 | 47.0 / 16.3 | 55.0 / 13.0 |
| 2 | 60.0 / 11.0 | 46.0 / 14.6 | 55.0 / 13.0 |
| 3 | 60.0 / 11.0 | 46.0 / 14.6 | 58.0 / 16.3 |
| 4 | 60.0 / 11.0 | 46.0 / 14.6 | 58.0 / 16.3 |
| 5 | 69.0 / 10.7 | 46.0 / 14.6 | 58.0 / 16.3 |
| 6 | 69.0 / 10.7 | 46.0 / 14.6 | 59.0 / 17.7 |
| 7 | 69.0 / 10.7 | 46.0 / 14.6 | 60.0 / 19.2 |
| 8 | 69.0 / 10.7 | 46.0 / 14.6 | 60.0 / 19.2 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 12 | +0.00 | 0.00 | 0.00 | 0.00 |
| +0 | 18 | -0.28 | 0.28 | 0.01 | 0.00 |
| +1 | 18 | +3.89 | 3.89 | 0.01 | 0.00 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | 0.08 |
| r(|change|, other-topic distance) | 0.03 |
| r(|change|, all-topic distance) | 0.06 |
| r(uptake, same-topic distance) | 0.10 |
| r(uptake, other-topic distance) | -0.03 |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **83%**; no change on any question: 83%.
- Views where parsing failed after all retries (old scores kept): **0** of 48; views that needed a retry: 0.
- LLM calls that failed to parse: 0 of 48; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 18 views.
- Mean abs change on the post's question: 1.56; on the other two questions: 0.00.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BC15 | bluecress | +1 | 75 | 2 | +20.00 | 20.00 |
| BQ06 | quota | +1 | 60 | 2 | +7.50 | 7.50 |
| BQ04 | quota | +1 | 65 | 6 | +1.67 | 1.67 |
| BC08 | bluecress | +1 | 65 | 4 | +1.25 | 1.25 |
| VE08 | veil | +0 | 45 | 4 | -1.25 | 1.25 |
| BC01 | bluecress | +1 | 65 | 2 | +0.00 | 0.00 |
| BC09 | bluecress | +0 | 45 | 4 | +0.00 | 0.00 |
| BC14 | bluecress | +0 | 50 | 2 | +0.00 | 0.00 |

## 8. Flags

- Agents often don't move at all (83% of views). The model may be ignoring posts.
