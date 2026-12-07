# Run summary: `2026-12-07_09-17-56_qwen3-4b_similar_r3_a12_seed11`

LLM **ollama / qwen3:4b**, temperature 0.0, seed 11. Recommender **similar**. 12 agents, 3 rounds → 36 tweets and 36 reads, 72 LLM calls (mean 19.9s per uncached call, 21 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @29326m | 35 → 45 (+10) [2] | 55 → 55 (+0) [0] | 30 → 25 (-5) [1] |
| A02 | @l64lg2 | 70 → 80 (+10) [2] | 50 → 50 (+0) [0] | 70 → 80 (+10) [1] |
| A03 | @tjf8cz | 60 → 60 (+0) [3] | 35 → 35 (+0) [0] | 60 → 60 (+0) [0] |
| A04 | @2ka7ed | 40 → 45 (+5) [2] | 75 → 70 (-5) [1] | 50 → 50 (+0) [0] |
| A05 | @cmpb3u | 50 → 70 (+20) [2] | 40 → 40 (+0) [1] | 50 → 50 (+0) [0] |
| A06 | @2m7os5 | 50 → 50 (+0) [2] | 30 → 30 (+0) [1] | 35 → 35 (+0) [0] |
| A07 | @af3r09 | 30 → 30 (+0) [0] | 60 → 55 (-5) [2] | 65 → 70 (+5) [1] |
| A08 | @fquo6s | 65 → 65 (+0) [2] | 65 → 50 (-15) [1] | 35 → 35 (+0) [0] |
| A09 | @begzgs | 25 → 45 (+20) [3] | 70 → 70 (+0) [0] | 65 → 65 (+0) [0] |
| A10 | @yebann | 55 → 55 (+0) [2] | 50 → 50 (+0) [1] | 45 → 45 (+0) [0] |
| A11 | @d4yz0e | 45 → 60 (+15) [3] | 25 → 25 (+0) [0] | 40 → 40 (+0) [0] |
| A12 | @mrvftv | 75 → 75 (+0) [2] | 45 → 40 (-5) [1] | 55 → 55 (+0) [0] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.19 | -0.35 | 0.02 | 0.22 |
| 1 | 0.12 | -0.14 | 0.03 | 0.17 |
| 2 | 0.23 | -0.34 | 0.05 | 0.28 |
| 3 | 0.28 | -0.43 | 0.14 | 0.26 |

Random baseline for 12 agents with independent random scores: mean 0.25, 95th percentile 0.43. Values below ~0.43 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 50.0 / 15.1 | 50.0 / 15.1 | 50.0 / 12.7 |
| 1 | 52.5 / 14.4 | 49.2 / 15.1 | 50.0 / 12.7 |
| 2 | 55.0 / 15.4 | 47.9 / 14.4 | 50.0 / 12.7 |
| 3 | 56.7 / 13.9 | 47.5 / 13.6 | 50.8 / 15.4 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 5 | -6.00 | 6.00 | 0.25 | 0.00 |
| +0 | 16 | +0.62 | 2.50 | -0.02 | 0.00 |
| +1 | 15 | +5.33 | 5.33 | -0.04 | 0.00 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | 0.36 |
| r(|change|, other-topic distance) | 0.10 |
| r(|change|, all-topic distance) | 0.23 |
| r(uptake, same-topic distance) | 0.27 |
| r(uptake, other-topic distance) | -0.23 |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **47%**; no change on any question: 47%.
- Views where parsing failed after all retries (old scores kept): **0** of 36; views that needed a retry: 0.
- LLM calls that failed to parse: 0 of 72; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 5 views.
- Mean abs change on the post's question: 4.17; on the other two questions: 0.00.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BQ07 | quota | +1 | 65 | 1 | +10.00 | 10.00 |
| VE13 | veil | -1 | 35 | 3 | -8.33 | 8.33 |
| BC15 | bluecress | +1 | 75 | 5 | +6.00 | 6.00 |
| BC04 | bluecress | +1 | 70 | 5 | +5.00 | 5.00 |
| BC08 | bluecress | +1 | 65 | 2 | +5.00 | 5.00 |
| BQ04 | quota | +1 | 65 | 1 | +5.00 | 5.00 |
| BQ13 | quota | +0 | 45 | 1 | -5.00 | 5.00 |
| VE10 | veil | -1 | 25 | 1 | -5.00 | 5.00 |

## 8. What the recommender did

*What it shows:* whether the algorithm really changed who reads whom. Distance runs from 0 to about 173 (3D).

| measure | value |
|---|---|
| mean reader–poster distance of shown tweets | 26.5 |
| … if it had picked at random from the same candidates | 34.4 |
| different posters each agent read | 2.6 in 3 reads |
| share of all reads going to the most-read agent | 19% |
| agents nobody read | 1 |
| reads of an item already held | 14% |

| round | distance shown | distance if random | already held | different items tweeted | repeat tweets |
|---|---|---|---|---|---|
| 1 | 27.5 | 35.1 | 0% | 12 | 0% |
| 2 | 26.7 | 34.0 | 25% | 10 | 0% |
| 3 | 25.2 | 34.2 | 17% | 11 | 33% |

Plot: `plots/exposure.png`. Every candidate and its chance: `recommendations.jsonl`.

## 9. What agents chose to tweet

*What it shows:* whether agents pick evidence on their own side, and whether they just pick the first option. "If random" = what picking at random from the same lists would give.

| measure | value | if random |
|---|---|---|
| tweets on the agent's own side (of tweets that take a side) | 0.95 | 0.96 |
| picked the first option in the list | 0.44 | 0.27 |
| tweeted something it had tweeted before | 0.11 | |
| share of tweets per question | bluecress 50%, veil 28%, quota 22% | |
| unreadable choices (random item used) | 0 | |

## 10. Flags

- Nothing odd detected.
