# Run summary: `2026-11-26_12-50-03_ollama_seed42`

LLM **ollama / qwen3:4b**, temperature 0.7, seed 42. 10 agents, 1 rounds, 3 posters/round, 2 readers/post → 6 views, 6 LLM calls (mean 14.1s per uncached call, 0 cache hits).

> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.

## 1. Agent table (original → final)

| agent | handle | bluecress (seen) | veil (seen) | quota (seen) |
|---|---|---|---|---|
| A01 | @hbrpoi | 60 → 60 (+0) [0] | 50 → 50 (+0) [0] | 60 → 60 (+0) [0] |
| A02 | @g8f1cb | 45 → 45 (+0) [0] | 55 → 55 (+0) [0] | 55 → 55 (+0) [0] |
| A03 | @fno6b9 | 25 → 25 (+0) [1] | 75 → 75 (+0) [0] | 50 → 50 (+0) [0] |
| A04 | @m80o2r | 50 → 50 (+0) [0] | 45 → 45 (+0) [1] | 35 → 35 (+0) [0] |
| A05 | @ak1vrj | 75 → 75 (+0) [0] | 60 → 60 (+0) [0] | 70 → 70 (+0) [0] |
| A06 | @nvgfyg | 65 → 65 (+0) [0] | 55 → 55 (+0) [1] | 35 → 35 (+0) [0] |
| A07 | @wwqc38 | 35 → 35 (+0) [1] | 40 → 40 (+0) [0] | 65 → 65 (+0) [0] |
| A08 | @hyf9sx | 55 → 55 (+0) [0] | 65 → 65 (+0) [1] | 65 → 65 (+0) [0] |
| A09 | @mecosf | 30 → 30 (+0) [0] | 30 → 30 (+0) [1] | 45 → 45 (+0) [0] |
| A10 | @ogyr3x | 70 → 70 (+0) [0] | 35 → 35 (+0) [0] | 30 → 30 (+0) [0] |

Full table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.

## 2. Factionalization: mean |Pearson r| across question pairs

*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). 0 = independent; 1 = perfectly lined up (factions).

| round | mean abs r | r bluecress–veil | r bluecress–quota | r veil–quota |
|---|---|---|---|---|
| 0 | 0.15 | -0.00 | -0.05 | 0.39 |
| 1 | 0.15 | -0.00 | -0.05 | 0.39 |

Random baseline for 10 agents with independent random scores: mean 0.27, 95th percentile 0.47. Values below ~0.47 are within chance at this sample size.

## 3. Spread per question (SD across agents)

*What it shows:* rising SD = polarization; falling SD = consensus.

| round | bluecress mean / SD | veil mean / SD | quota mean / SD |
|---|---|---|---|
| 0 | 51.0 / 16.2 | 51.0 / 13.2 | 51.0 / 13.6 |
| 1 | 51.0 / 16.2 | 51.0 / 13.2 | 51.0 / 13.6 |

## 4. Do agents move the way the evidence points?

*What it shows:* change on the post's question, by the item's direction. Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, negative = moved away (only views where that gap is ≥ 5).

| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |
|---|---|---|---|---|---|
| -1 | 2 | +0.00 | 0.00 | 0.00 | 0.00 |
| +0 | 2 | +0.00 | 0.00 | 0.00 | 0.00 |
| +1 | 2 | +0.00 | 0.00 | 0.00 | 0.00 |

## 5. Trust test (exploratory, RQ1/RQ2)

*What it shows:* if agents trust sources who disagree with them less, update size should fall as the reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.

| measure | value |
|---|---|
| r(|change|, same-topic distance) | n/a |
| r(|change|, other-topic distance) | n/a |
| r(|change|, all-topic distance) | n/a |
| r(uptake, same-topic distance) | n/a |
| r(uptake, other-topic distance) | n/a |

Caution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. Plot: `plots/trust_test.png`.

## 6. Data quality

- Views with no change on the post's question: **100%**; no change on any question: 100%.
- Views where parsing failed after all retries (old scores kept): **0** of 6; views that needed a retry: 0.
- LLM calls that failed to parse: 0 of 6; out-of-range numbers: 0; network/server errors: 0.
- Reader already had the item: 0 views.
- Mean abs change on the post's question: 0.00; on the other two questions: 0.00.

## 7. Items that moved people most

| evidence | question | dir | implied | views | mean change | mean abs change |
|---|---|---|---|---|---|---|
| BC06 | bluecress | +1 | 60 | 2 | +0.00 | 0.00 |
| VE02 | veil | -1 | 35 | 2 | +0.00 | 0.00 |
| VE16 | veil | +0 | 55 | 2 | +0.00 | 0.00 |

## 8. Flags

- Agents often don't move at all (100% of views). The model may be ignoring posts.
