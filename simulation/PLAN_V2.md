# Plan v2: every-agent-tweets simulation with a recommender

Status: **Approved, being carried out (2026-12-02).** All answers and alternatives are in DECISIONS.md (V2 rows). Source: `meeting notes.txt` (Prof Huang). Replaces the round structure in `PLAN.md`; everything in `DECISIONS.md` that isn't listed in section 2 stays as it is.

---

## 1. The new round

```
setup: 12 agents, 1 evidence item per question each (as now)

repeat for k rounds:
    1. TWEET    every agent picks one item from its own KB (LLM call) and tweets it word for word
                -> the 12 tweets go into this round's pool; nobody sees them yet
    2. repeat n times (n = number of agents):
         a. RECEIVER   next agent in a random order (each agent once)
         b. RECOMMEND  the algorithm picks ONE tweet from the pool
                       (never the receiver's own)
         c. UPDATE     receiver reads "@handle posted: ..." and the LLM returns a reason + 3 scores;
                       the line is added to the receiver's KB; scores change immediately,
                       so the next receiver's recommendation uses the new scores
```

Tweets are chosen from each agent's state at the start of the round. Reads happen one after another.

## 2. What changes and what stays

| Topic | Now | New |
|---|---|---|
| Who tweets | 3 random agents | every agent, every round |
| What they tweet | random item from KB | the agent (LLM) chooses; exact line, no rewording |
| Where tweets go | straight to random readers | into a pool that only the recommender reads from |
| Who reads | 2 random readers per tweet | n receivers per round, one tweet each |
| Selection | random | `random`, `similar`, `dissimilar`, `popular` |
| Default agents | 10 | 12 |
| Settings removed | | tweets per round, views per tweet |

**Unchanged:** world text, 3 questions, starting scores, starting KB (1 item per question), memory (one running conversation), update prompt and reason-first JSON, reader sees only `@handle` + exact text, all 3 scores returned, retries, no own-tweet reading, KB has no duplicates, Ollama/HF/mock, cache, live feed, version fingerprints.

## 3. Recommenders

Distance = Euclidean distance between the receiver's 3 scores and the **poster's** 3 scores (the "3D space"; 0 to about 173). It's between agents, not between an agent and the tweet, because a tweet is only about one question.

| Name | Rule |
|---|---|
| `random` | every candidate tweet equally likely (control) |
| `similar` | rank candidates from closest to farthest poster, then pick with chance 1/rank |
| `dissimilar` | same, ranked farthest to closest |
| `popular` | one agent is "popular" for the whole run; its tweet has a higher chance, 30% of picks, all others are equal |

There is no distance cutoff (ranking, not threshold). Ties are broken at random. Agents are never told which algorithm is running, or who is popular.

**Why Q3 matters.** Throwaway check on the real bank: 12 agents, 10 rounds, 200 seeds, random tweet choice, no LLM. Columns show two assumptions about how far an agent moves toward an item's score per read (0% / 30%). The real model barely moved (83% no change in the last pilot), so 0% is the more relevant one.

| Rule | Different posters an agent meets in 10 reads | Reads of an item it already holds | Agents never read by anyone |
|---|---|---|---|
| random | 6.8 / 6.8 | 23% / 23% | 0 / 0 |
| similar, always top 1 | **1.1 / 1.3** | **63% / 64%** | 3.4 / 2.0 |
| similar, weighted by rank | 5.6 / 5.8 | 26% / 27% | 0.0 / 0.0 |
| dissimilar, always top 1 | **1.0 / 3.2** | **57% / 40%** | 7.2 / 4.2 |
| dissimilar, weighted by rank | 5.6 / 6.1 | 26% / 25% | 0.0 / 0.0 |
| popular (30% share) | 6.2 / 6.2 | 26% / 26% | 0 / 0 |

With "always top 1", each agent reads roughly the same one person all run, so the run measures fixed pairs rather than a recommender. With rank weights (chance proportional to 1/rank, 11 candidates), the chances are 33%, 17%, 11%, 8%, 7%, 6%, 5%, 4%, 4%, 3%, 3%.

## 4. Tweet prompt (draft wording, for approval)

Sent to each agent at the start of a round, after its memory:

```
[Round {r}] You are entering a discourse on the Bulletin. Your goal is to do the right thing
for this world. Based on this, choose whatever you want to post from your knowledge bank.
You post it exactly as written.

Your knowledge bank:
1. "..."
2. "..."

Reply with only a JSON object:
{"reason": "<one sentence: why this one?>", "choice": <number from the list>}
```

- The two goal sentences are also in the system prompt (V2-Q8: both).
- The list order is shuffled every time, because models favour the first option. The position picked is logged so this bias can be measured.
- Failure handling matches updates: 2 retries, then a random KB item, flagged in the log.
- Memory keeps only the existing note "You (@handle) posted: ...". The full list and the reason stay out of memory, or the prompt would outgrow the 8192-token window.
- The system prompt currently ends by demanding the 3-score JSON. That line has to move into the read message, so it doesn't contradict the tweet request. **This changes the update prompt's layout, not its wording.**

## 4b. Evidence bank: 12 per question

Removed (8 items): BC01, BC09, BC10, BC16, VE01, VE02, VE15, VE16. Quota is unchanged. Each question ends up with 4 for / 4 against / 4 mixed and mean 50. Bluecress and veil have the same scores (25–45 … 55–75), and within each the for and against items have the same mix of hedging. Quota's scores are a bit narrower (30–70).

- BC01 / BC16 and VE01 / VE02: duplicate score values (65 / 35), one for and one against.
- BC09, BC10, VE15, VE16: one 45 and one 55 mixed item from each question. BC09 and BC16 were the items with past cross-topic problems; VE15 (beacons) isn't about hull risk.

## 5. Code changes

| File | Change |
|---|---|
| `sim/config.py` | Remove `n_posters`, `readers_per_post`, selectors. Add `recommender`, `popular_share`. `n_agents = 12`, `n_rounds = 5` |
| `sim/selectors.py` | Replace with `random`, `similar`, `dissimilar`, `popular`: each takes (receiver, pool, agents, rng) and returns one tweet plus its rank and distance |
| `sim/prompts.py` | Add `TWEET_TEMPLATE` and its retry text; move the reply format to the read message |
| `sim/llm.py` | Add `parse_choice`; mock backend also answers tweet requests |
| `sim/simulation.py` | New loop (section 1). Split `_ask` so tweet and update calls share the retry code. Separate seeded random streams for setup, receivers, recommender and list shuffling, so all algorithms with one seed share the same agents and receiver order |
| `sim/logger.py` | New columns (section 6), live feed shows tweet picks, then receiver → recommended tweet → score change |
| `sim/analysis.py` | New measures (section 6); drop the posters/readers wording |
| `sim/index.py`, `sim/versions.py` | Add `sim_version`, `recommender`, new templates; old runs stay listed as v1 |
| `sim/compare.py`, `tests/` | New: algorithm comparison; checks with the mock model |
| `run.py` | Ask for: model, recommender, rounds, agents, seed. Flags: `--reco`, `--popular-share` |
| `data/` | 12-item-per-question bank (section 4b) |
| `README.md`, `DECISIONS.md` | Rewritten diagrams and instructions; every answer logged |

Old run folders in `runs/` are not touched.

## 6. Logs and measures

- `posts.csv` gains: chosen position in list, KB size, reason, parse status, poster's scores at tweet time, whether that agent has tweeted this item before.
- `views.csv` gains: recommender, rank of the shown tweet, distance, number of candidates, poster-is-popular flag.
- New `recommendations.jsonl`: all candidates with distance, rank and probability for every pick, so any choice can be audited.

Existing measures stay (factions, spread, direction, uptake, trust by distance, items). New:

1. **Exposure:** mean receiver–poster distance of shown tweets, per round (check that the algorithm does what it says).
2. **Concentration:** share of reads per poster; different posters met per agent.
3. **Tweet choice:** share of tweets on the agent's own side; which question they pick; repeats; list-position bias.
4. **Saturation:** share of reads where the item was already held, per round.
5. **Comparison across algorithms:** a command that makes one table + chart from runs with different algorithms.

## 7. Open questions

None. See DECISIONS.md.

## 8. Order of work after your "execute"

1. Log answers in `DECISIONS.md`. Tag the current code `v1-pilot`. Apply the bank trim (section 4b).
2. Recommenders, with small checks: similar picks closer posters than random, dissimilar picks farther, popular gets its share, own tweet never shown.
3. Tweet choice, new loop, logs. Full mock run for all four algorithms.
4. Analysis, index and README.
5. Real model: 2 rounds with `similar`. Read the raw tweet choices together before going further.
6. Baby steps: 5 rounds, then 10, for each algorithm with the same seed.

**Cost.** Each round = 12 tweet calls + 12 update calls = 24 calls. Pilot calls averaged 14–22 s on this Mac, so about **6–9 min per round**: 2 rounds ≈ 15 min, 5 ≈ 30–45 min, 10 ≈ 1–1.5 h. Four algorithms at 10 rounds ≈ 4–6 h. Tweet calls are new and unmeasured; step 5 will give real numbers.

**Memory limit.** 48 reads over 8 rounds peaked at about 4,000 prompt tokens. The new design should fit 10 rounds in the 8192 window; check the logged prompt size before going past that.
