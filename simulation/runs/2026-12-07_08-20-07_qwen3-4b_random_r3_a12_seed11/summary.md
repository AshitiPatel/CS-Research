# Run summary: `2026-12-07_08-20-07_qwen3-4b_random_r3_a12_seed11`

LLM **ollama / qwen3:4b**, temperature 0.0, seed 11. Recommender **random**. 12 agents, 3 rounds → 36 tweets and 36 reads, 72 LLM calls (mean 20.9s per uncached call, 0 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @29326m | 35 → 35 (+0) [1] | 55 → 50 (-5) [1] | 30 → 40 (+10) [1] |
| A02 | @l64lg2 | 70 → 80 (+10) [1] | 50 → 40 (-10) [1] | 70 → 80 (+10) [1] |
| A03 | @tjf8cz | 60 → 60 (+0) [1] | 35 → 30 (-5) [1] | 60 → 70 (+10) [1] |
| A04 | @2ka7ed | 40 → 60 (+20) [1] | 75 → 65 (-10) [1] | 50 → 70 (+20) [1] |
| A05 | @cmpb3u | 50 → 50 (+0) [1] | 40 → 40 (+0) [0] | 50 → 55 (+5) [2] |
| A06 | @2m7os5 | 50 → 50 (+0) [0] | 30 → 30 (+0) [1] | 35 → 40 (+5) [2] |
| A07 | @af3r09 | 30 → 30 (+0) [0] | 60 → 50 (-10) [2] | 65 → 65 (+0) [1] |
| A08 | @fquo6s | 65 → 70 (+5) [1] | 65 → 60 (-5) [2] | 35 → 30 (-5) [0] |
| A09 | @begzgs | 25 → 35 (+10) [1] | 70 → 65 (-5) [1] | 65 → 55 (-10) [1] |
| A10 | @yebann | 55 → 60 (+5) [1] | 50 → 50 (+0) [0] | 45 → 55 (+10) [2] |
| A11 | @d4yz0e | 45 → 50 (+5) [1] | 25 → 20 (-5) [2] | 40 → 40 (+0) [0] |
| A12 | @mrvftv | 75 → 75 (+0) [3] | 45 → 45 (+0) [0] | 55 → 55 (+0) [0] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.19 | -0.35 | 0.02 | 0.22 |
| 1 | 0.14 | -0.12 | 0.06 | 0.23 |
| 2 | 0.10 | -0.07 | 0.20 | 0.04 |
| 3 | 0.13 | -0.10 | 0.23 | 0.06 |

Random baseline for 12 agents with independent random scores: mean 0.25, 95th percentile 0.43. Values below ~0.43 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 50.0 / 15.1 | 50.0 / 15.1 | 50.0 / 12.7 |
| 1 | 52.5 / 15.1 | 48.3 / 13.9 | 50.8 / 14.3 |
| 2 | 53.8 / 16.6 | 46.2 / 13.6 | 50.0 / 13.7 |
| 3 | 54.6 / 15.3 | 45.4 / 13.6 | 54.6 / 14.4 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 11 | -5.00 | 5.00 | 0.03 | 0.00 |
| +0 | 13 | +1.92 | 5.00 | -0.07 | 0.19 |
| +1 | 12 | +7.50 | 7.50 | 0.27 | 0.00 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | 0.15 |
| r(|change|, other-topic distance) | 0.23 |
| r(|change|, all-topic distance) | 0.25 |
| r(uptake, same-topic distance) | 0.21 |
| r(uptake, other-topic distance) | -0.14 |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **31%**; no change on any question: 31%.
- Views where parsing failed after all retries (old scores kept): **0** of 36; views that needed a retry: 0.
- LLM calls that failed to parse: 0 of 72; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 4 views.
- Mean abs change on the post's question: 5.83; on the other two questions: 0.07.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BC15 | bluecress | +1 | 75 | 1 | +20.00 | 20.00 |
| BQ07 | quota | +1 | 65 | 6 | +11.67 | 11.67 |
| VE10 | veil | -1 | 25 | 4 | -6.25 | 6.25 |
| BC03 | bluecress | +0 | 50 | 1 | +5.00 | 5.00 |
| BC12 | bluecress | +0 | 55 | 6 | +5.00 | 5.00 |
| BQ03 | quota | +0 | 50 | 2 | +5.00 | 5.00 |
| BQ13 | quota | +0 | 45 | 1 | -5.00 | 5.00 |
| BQ14 | quota | +0 | 55 | 3 | -5.00 | 5.00 |

## 8. What the recommender did

*What it shows:* whether the algorithm really changed who reads whom. Distance runs from 0 to about 173 (3D).

| measure | value |
|---|---|
| mean reader–poster distance of shown tweets | 35.1 |
| … if it had picked at random from the same candidates | 35.3 |
| different posters each agent read | 2.8 in 3 reads |
| share of all reads going to the most-read agent | 14% |
| agents nobody read | 0 |
| reads of an item already held | 11% |

| round | distance shown | distance if random | already held | different items tweeted | repeat tweets |
|---|---|---|---|---|---|
| 1 | 36.0 | 35.1 | 0% | 12 | 0% |
| 2 | 35.4 | 35.3 | 17% | 10 | 0% |
| 3 | 34.0 | 35.6 | 17% | 8 | 42% |

Plot: `plots/exposure.png`. Every candidate and its chance: `recommendations.jsonl`.

## 9. What agents chose to tweet

*What it shows:* whether agents pick evidence on their own side, and whether they just pick the first option. "If random" = what picking at random from the same lists would give.

| measure | value | if random |
|---|---|---|
| tweets on the agent's own side (of tweets that take a side) | 0.79 | 0.89 |
| picked the first option in the list | 0.36 | 0.26 |
| tweeted something it had tweeted before | 0.14 | |
| share of tweets per question | bluecress 39%, veil 36%, quota 25% | |
| unreadable choices (random item used) | 0 | |

## 10. Flags

- Nothing odd detected.
