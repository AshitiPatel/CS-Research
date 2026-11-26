# Run summary: `2026-11-26_12-40-39_mock_seed42`

LLM **mock / mock**, temperature 0.7, seed 42. 10 agents, 5 rounds, 3 posters/round, 2 readers/post → 30 views, 31 LLM calls (mean 0.0s per uncached call, 0 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @hbrpoi | 60 → 65 (+5) [1] | 50 → 54 (+4) [1] | 60 → 61 (+1) [0] |
| A02 | @g8f1cb | 45 → 48 (+3) [1] | 55 → 56 (+1) [0] | 55 → 56 (+1) [0] |
| A03 | @fno6b9 | 25 → 42 (+17) [2] | 75 → 65 (-10) [1] | 50 → 52 (+2) [0] |
| A04 | @m80o2r | 50 → 52 (+2) [3] | 45 → 49 (+4) [2] | 35 → 36 (+1) [0] |
| A05 | @ak1vrj | 75 → 63 (-12) [2] | 60 → 54 (-6) [2] | 70 → 71 (+1) [0] |
| A06 | @nvgfyg | 65 → 59 (-6) [2] | 55 → 49 (-6) [1] | 35 → 34 (-1) [0] |
| A07 | @wwqc38 | 35 → 39 (+4) [1] | 40 → 43 (+3) [2] | 65 → 66 (+1) [0] |
| A08 | @hyf9sx | 55 → 49 (-6) [1] | 65 → 61 (-4) [1] | 65 → 55 (-10) [2] |
| A09 | @mecosf | 30 → 34 (+4) [1] | 30 → 31 (+1) [1] | 45 → 46 (+1) [0] |
| A10 | @ogyr3x | 70 → 68 (-2) [0] | 35 → 40 (+5) [1] | 30 → 38 (+8) [2] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.15 | -0.00 | -0.05 | 0.39 |
| 1 | 0.14 | 0.02 | -0.03 | 0.37 |
| 2 | 0.18 | 0.15 | 0.05 | 0.34 |
| 3 | 0.15 | 0.11 | 0.06 | 0.29 |
| 4 | 0.19 | 0.15 | -0.10 | 0.31 |
| 5 | 0.18 | 0.15 | -0.09 | 0.31 |

Random baseline for 10 agents with independent random scores: mean 0.27, 95th percentile 0.47. Values below ~0.47 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 51.0 / 16.2 | 51.0 / 13.2 | 51.0 / 13.6 |
| 1 | 52.3 / 14.4 | 50.3 / 12.4 | 51.1 / 13.7 |
| 2 | 51.7 / 13.8 | 49.2 / 10.4 | 51.0 / 12.0 |
| 3 | 51.4 / 13.8 | 49.8 / 10.2 | 51.1 / 12.0 |
| 4 | 53.1 / 11.5 | 49.8 / 10.6 | 51.7 / 12.1 |
| 5 | 51.9 / 11.0 | 50.2 / 9.6 | 51.5 / 12.1 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 2 | -1.50 | 3.50 | 0.33 | 0.50 |
| +0 | 22 | -1.18 | 3.82 | 0.32 | 0.52 |
| +1 | 6 | +5.83 | 5.83 | 0.27 | 0.75 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | 0.38 |
| r(|change|, other-topic distance) | -0.03 |
| r(|change|, all-topic distance) | 0.15 |
| r(uptake, same-topic distance) | -0.41 |
| r(uptake, other-topic distance) | -0.15 |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **0%**; no change on any question: 0%.
- Views where parsing failed after all retries (old scores kept): **0** of 30; views that needed a retry: 1.
- LLM calls that failed to parse: 1 of 31; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 5 views.
- Mean abs change on the post's question: 4.20; on the other two questions: 0.57.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BC06 | bluecress | +1 | 60 | 2 | +7.00 | 7.00 |
| BC04 | bluecress | +1 | 70 | 2 | +6.00 | 6.00 |
| BC08 | bluecress | +1 | 65 | 2 | +4.50 | 4.50 |
| BQ13 | quota | +0 | 45 | 4 | -0.50 | 4.50 |
| VE12 | veil | +0 | 50 | 6 | -0.33 | 4.00 |
| BC10 | bluecress | +0 | 55 | 4 | -1.75 | 3.75 |
| VE02 | veil | -1 | 35 | 2 | -1.50 | 3.50 |
| VE16 | veil | +0 | 55 | 4 | -0.50 | 3.50 |

## 8. Flags

- This is a MOCK run: scores come from a fake model (moves 30% toward the item's implied_position + noise). Only the pipeline is being tested.
