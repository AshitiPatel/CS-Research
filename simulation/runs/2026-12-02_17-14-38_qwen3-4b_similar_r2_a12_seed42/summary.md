# Run summary: `2026-12-02_17-14-38_qwen3-4b_similar_r2_a12_seed42`

LLM **ollama / qwen3:4b**, temperature 0.7, seed 42. Recommender **similar**. 12 agents, 2 rounds → 24 tweets and 24 reads, 48 LLM calls (mean 11.8s per uncached call, 0 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @hbrpoi | 60 → 55 (-5) [1] | 35 → 35 (+0) [1] | 55 → 55 (+0) [0] |
| A02 | @g8f1cb | 75 → 75 (+0) [2] | 45 → 45 (+0) [0] | 70 → 70 (+0) [0] |
| A03 | @fno6b9 | 65 → 75 (+10) [1] | 25 → 25 (+0) [0] | 60 → 65 (+5) [1] |
| A04 | @m80o2r | 25 → 25 (+0) [1] | 60 → 60 (+0) [0] | 50 → 50 (+0) [1] |
| A05 | @ak1vrj | 70 → 70 (+0) [1] | 55 → 55 (+0) [1] | 65 → 65 (+0) [0] |
| A06 | @nvgfyg | 45 → 45 (+0) [1] | 75 → 85 (+10) [1] | 65 → 65 (+0) [0] |
| A07 | @wwqc38 | 30 → 35 (+5) [2] | 70 → 85 (+15) [0] | 50 → 65 (+15) [0] |
| A08 | @hyf9sx | 35 → 35 (+0) [1] | 50 → 50 (+0) [1] | 30 → 30 (+0) [0] |
| A09 | @mecosf | 50 → 50 (+0) [1] | 30 → 25 (-5) [0] | 45 → 55 (+10) [1] |
| A10 | @ogyr3x | 55 → 55 (+0) [1] | 50 → 50 (+0) [0] | 35 → 45 (+10) [1] |
| A11 | @kxwnre | 40 → 40 (+0) [2] | 65 → 65 (+0) [0] | 35 → 35 (+0) [0] |
| A12 | @k8pk3y | 50 → 50 (+0) [0] | 40 → 35 (-5) [1] | 40 → 55 (+15) [1] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.37 | -0.54 | 0.56 | 0.00 |
| 1 | 0.40 | -0.58 | 0.54 | 0.07 |
| 2 | 0.37 | -0.51 | 0.56 | 0.03 |

Random baseline for 12 agents with independent random scores: mean 0.25, 95th percentile 0.43. Values below ~0.43 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 50.0 / 15.1 | 50.0 / 15.1 | 50.0 / 12.7 |
| 1 | 50.0 / 16.6 | 51.7 / 18.9 | 50.0 / 12.7 |
| 2 | 50.8 / 15.5 | 51.2 / 19.4 | 54.6 / 12.2 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 14 | +1.43 | 3.57 | -0.14 | 0.71 |
| +0 | 6 | +1.67 | 1.67 | 0.08 | 1.25 |
| +1 | 4 | +6.25 | 6.25 | -0.12 | 0.00 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | -0.36 |
| r(|change|, other-topic distance) | 0.45 |
| r(|change|, all-topic distance) | 0.20 |
| r(uptake, same-topic distance) | 0.09 |
| r(uptake, other-topic distance) | -0.31 |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **58%**; no change on any question: 58%.
- Views where parsing failed after all retries (old scores kept): **0** of 24; views that needed a retry: 0.
- LLM calls that failed to parse: 0 of 48; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 0 views.
- Mean abs change on the post's question: 3.54; on the other two questions: 0.73.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BC15 | bluecress | +1 | 75 | 1 | +10.00 | 10.00 |
| BQ05 | quota | -1 | 35 | 4 | +8.75 | 8.75 |
| BC11 | bluecress | -1 | 25 | 1 | -5.00 | 5.00 |
| BQ01 | quota | +1 | 70 | 1 | +5.00 | 5.00 |
| VE04 | veil | +1 | 70 | 2 | +5.00 | 5.00 |
| VE13 | veil | -1 | 35 | 1 | -5.00 | 5.00 |
| BC02 | bluecress | -1 | 35 | 3 | -1.67 | 1.67 |
| BC03 | bluecress | +0 | 50 | 6 | +1.67 | 1.67 |

## 8. What the recommender did

*What it shows:* whether the algorithm really changed who reads whom. Distance runs from 0 to about 173 (3D).

| measure | value |
|---|---|
| mean reader–poster distance of shown tweets | 26.0 |
| … if it had picked at random from the same candidates | 36.9 |
| different posters each agent read | 1.8 in 2 reads |
| share of all reads going to the most-read agent | 25% |
| agents nobody read | 2 |
| reads of an item already held | 0% |

| round | distance shown | distance if random | already held | different items tweeted | repeat tweets |
|---|---|---|---|---|---|
| 1 | 25.2 | 35.5 | 0% | 12 | 0% |
| 2 | 26.8 | 38.3 | 0% | 11 | 0% |

Plot: `plots/exposure.png`. Every candidate and its chance: `recommendations.jsonl`.

## 9. What agents chose to tweet

*What it shows:* whether agents pick evidence on their own side, and whether they just pick the first option. "If random" = what picking at random from the same lists would give.

| measure | value | if random |
|---|---|---|
| tweets on the agent's own side (of tweets that take a side) | 1.00 | 0.95 |
| picked the first option in the list | 0.50 | 0.29 |
| tweeted something it had tweeted before | 0.00 | |
| share of tweets per question | bluecress 50%, veil 25%, quota 25% | |
| unreadable choices (random item used) | 0 | |

## 10. Flags

- Agents often don't move at all (58% of views). The model may be ignoring posts.
