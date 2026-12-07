# Run summary: `2026-12-07_08-45-41_qwen3-4b_popular_r3_a12_seed11`

LLM **ollama / qwen3:4b**, temperature 0.0, seed 11. Recommender **popular** (A02 gets 30% of picks). 12 agents, 3 rounds → 36 tweets and 36 reads, 72 LLM calls (mean 34.7s per uncached call, 18 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @29326m | 35 → 35 (+0) [0] | 55 → 45 (-10) [1] | 30 → 60 (+30) [2] |
| A02 | @l64lg2 | 70 → 70 (+0) [2] | 50 → 50 (+0) [0] | 70 → 70 (+0) [1] |
| A03 | @tjf8cz | 60 → 70 (+10) [2] | 35 → 35 (+0) [0] | 60 → 75 (+15) [1] |
| A04 | @2ka7ed | 40 → 65 (+25) [2] | 75 → 65 (-10) [1] | 50 → 50 (+0) [0] |
| A05 | @cmpb3u | 50 → 65 (+15) [2] | 40 → 40 (+0) [0] | 50 → 35 (-15) [1] |
| A06 | @2m7os5 | 50 → 75 (+25) [1] | 30 → 30 (+0) [0] | 35 → 75 (+40) [2] |
| A07 | @af3r09 | 30 → 30 (+0) [0] | 60 → 45 (-15) [2] | 65 → 70 (+5) [1] |
| A08 | @fquo6s | 65 → 75 (+10) [2] | 65 → 65 (+0) [0] | 35 → 40 (+5) [1] |
| A09 | @begzgs | 25 → 50 (+25) [3] | 70 → 70 (+0) [0] | 65 → 65 (+0) [0] |
| A10 | @yebann | 55 → 55 (+0) [0] | 50 → 45 (-5) [1] | 45 → 50 (+5) [2] |
| A11 | @d4yz0e | 45 → 50 (+5) [1] | 25 → 20 (-5) [1] | 40 → 55 (+15) [1] |
| A12 | @mrvftv | 75 → 85 (+10) [2] | 45 → 45 (+0) [0] | 55 → 60 (+5) [1] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.19 | -0.35 | 0.02 | 0.22 |
| 1 | 0.02 | 0.01 | 0.01 | 0.04 |
| 2 | 0.05 | -0.09 | -0.03 | -0.02 |
| 3 | 0.13 | 0.03 | -0.10 | -0.25 |

Random baseline for 12 agents with independent random scores: mean 0.25, 95th percentile 0.43. Values below ~0.43 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 50.0 / 15.1 | 50.0 / 15.1 | 50.0 / 12.7 |
| 1 | 52.9 / 13.3 | 48.3 / 14.9 | 52.5 / 12.5 |
| 2 | 59.2 / 14.7 | 46.2 / 14.2 | 53.3 / 12.5 |
| 3 | 60.4 / 16.0 | 46.2 / 14.2 | 58.8 / 12.6 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 6 | -7.50 | 7.50 | 0.24 | 0.42 |
| +0 | 6 | -4.17 | 5.83 | 0.50 | 0.00 |
| +1 | 24 | +10.83 | 10.83 | 0.54 | 0.21 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | 0.24 |
| r(|change|, other-topic distance) | 0.25 |
| r(|change|, all-topic distance) | 0.31 |
| r(uptake, same-topic distance) | -0.08 |
| r(uptake, other-topic distance) | 0.01 |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **17%**; no change on any question: 17%.
- Views where parsing failed after all retries (old scores kept): **0** of 36; views that needed a retry: 0.
- LLM calls that failed to parse: 0 of 72; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 4 views.
- Mean abs change on the post's question: 9.44; on the other two questions: 0.21.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BQ13 | quota | +0 | 45 | 1 | -15.00 | 15.00 |
| BQ07 | quota | +1 | 65 | 5 | +14.00 | 14.00 |
| BQ01 | quota | +1 | 70 | 5 | +12.00 | 12.00 |
| BC04 | bluecress | +1 | 70 | 6 | +11.67 | 11.67 |
| BC06 | bluecress | +1 | 60 | 1 | +10.00 | 10.00 |
| BQ14 | quota | +0 | 55 | 1 | -10.00 | 10.00 |
| BC15 | bluecress | +1 | 75 | 5 | +9.00 | 9.00 |
| VE10 | veil | -1 | 25 | 6 | -7.50 | 7.50 |

## 8. What the recommender did

*What it shows:* whether the algorithm really changed who reads whom. Distance runs from 0 to about 173 (3D).

| measure | value |
|---|---|
| mean reader–poster distance of shown tweets | 33.6 |
| … if it had picked at random from the same candidates | 34.0 |
| different posters each agent read | 2.8 in 3 reads |
| share of all reads going to the most-read agent | 17% |
| agents nobody read | 1 |
| reads of an item already held | 11% |

| round | distance shown | distance if random | already held | different items tweeted | repeat tweets |
|---|---|---|---|---|---|
| 1 | 35.2 | 35.0 | 0% | 12 | 0% |
| 2 | 35.1 | 33.7 | 25% | 9 | 0% |
| 3 | 30.6 | 33.2 | 8% | 9 | 17% |

Plot: `plots/exposure.png`. Every candidate and its chance: `recommendations.jsonl`.

## 9. What agents chose to tweet

*What it shows:* whether agents pick evidence on their own side, and whether they just pick the first option. "If random" = what picking at random from the same lists would give.

| measure | value | if random |
|---|---|---|
| tweets on the agent's own side (of tweets that take a side) | 0.89 | 0.92 |
| picked the first option in the list | 0.44 | 0.27 |
| tweeted something it had tweeted before | 0.06 | |
| share of tweets per question | bluecress 47%, veil 25%, quota 28% | |
| unreadable choices (random item used) | 0 | |

## 10. Flags

- Nothing odd detected.
