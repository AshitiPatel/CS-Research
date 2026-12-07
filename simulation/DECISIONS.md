# Decisions log

Every design question asked, the answer, and the date. The code should match this file.

| # | Date asked | Question | Answer | Date answered |
|---|---|---|---|---|
| 0 | 2026-11-26 | Should posts show the poster's identity? | Yes: readers see the poster's username/handle (5–6 chars) | 2026-11-26 |
| 0b | 2026-11-26 | Model type | Must be free (Hugging Face, Ollama, etc.) | 2026-11-26 |
| 0c | 2026-11-26 | Live visibility | User must see posts and score updates live while the sim runs | 2026-11-26 |
| Q1 | 2026-11-26 | Model / provider | **A**: both backends (Ollama + Hugging Face), switchable in config; default Ollama Qwen3 4B | 2026-11-26 |
| Q1b | 2026-11-26 | Temperature / max tokens / thinking | User: "do whatever's best; models and settings get tested in the next phase". Set: temperature 0.7, max_tokens 200, Qwen3 thinking off. All are config settings | 2026-11-26 |
| Q1c | 2026-11-26 | HF default model | `Qwen/Qwen3-8B` isn't offered on the HF router (checked 2026-11-26), so the default is `Qwen/Qwen3-14B` (same family). Under Q1b's "do whatever's best"; change with `--model` | 2026-11-26 |
| Impl | 2026-11-26 | Small implementation choices (no user question needed) | Starting KB order is shuffled per agent so it doesn't reveal question grouping. The agent is told its own @handle. Readers for all 3 posts are chosen before anyone updates. Structure randomness (posters, items, readers) uses its own seeded RNG, independent of LLM output, so the same seed gives the same schedule across models | 2026-11-26 |
| Impl2 | 2026-11-26 | Ollama context window | Ollama's default 4096 tokens silently cuts the start of long prompts (the world text). Set `num_ctx = 8192`, log prompt tokens per call, warn live if near the limit | 2026-11-26 |
| R1 | 2026-11-26 | qwen3:4b never changed scores (30/30 views, run `2026-11-26_12-51-50_ollama_seed42`). Side test: reason-first format moved veil 55→45–50 on VE02; thinking mode moved more but was ~10× slower with failures; dropping the current-scores line did nothing. Fix? | **A**: reason first. Format is now `{"reason": "<how does this post change your view?>", "bluecress", "veil", "quota"}`; memory replies stored in the same order | 2026-11-26 |
| S1 | 2026-11-26 | User-set run size; reader rules | **Replaces Q4/Q4b.** User enters rounds, agents, tweets per round, views per tweet (asked in the terminal, or as flags). No reader restriction: each tweet's readers are random agents, posters can read other tweets, an agent can read several tweets per round (updates one after another, in random tweet order) | 2026-11-26 |
| S2 | 2026-11-26 | Can an agent read its own tweet? | **No**: readers come from everyone except the poster | 2026-11-26 |
| S3 | 2026-11-26 | More than one tweet per agent per round? | **No**: N tweets = N different posters (so tweets ≤ agents) | 2026-11-26 |
| S4 | 2026-11-26 | More than 12 agents? | **Error, max 12** (quota has 12 starting items). Add quota items later if needed | 2026-11-26 |
| Impl3 | 2026-11-26 | Small implementation choices | `views.csv` poster scores = poster's scores at the moment of the view (they can change mid-round now); `posts.csv` keeps them at posting time. Default rounds = 10, default model = ollama | 2026-11-26 |
| S5 | 2026-11-26 | Run records for comparing runs | **Yes** to a master table `runs/index.csv` (rebuilt from all run folders after each run) and **yes** to version info in config.json (finish time, duration, Ollama/Python version, fingerprints of prompt templates, bank, world, code). **No** to a per-run note and **no** to a combine-all-runs command (for now) | 2026-11-26 |
| S6 | 2026-11-26 | Folder names | **Yes**: `<date_time>_<model>_r<rounds>_a<agents>_t<tweets>_v<views>_seed<seed>` | 2026-11-26 |
| G1 | 2026-11-26 | GitHub | Push to https://github.com/AshitiPatel/CS-Research (**public**) under `simulation/`. Local folder renamed `research simulation` → `simulation`; git root = `cs research` with a whitelist `.gitignore` (only `simulation/` tracked). Pushed: code, data, docs, reports, **runs/** (run data). Not pushed: `.env`, `.venv`, `cache/`, original bank, research plan/world docx, handoff/prompt md, PDF | 2026-11-26 |
| Q2 | 2026-11-26 | Starting scores | Score of the agent's starting evidence on each question | 2026-11-26 |
| Q2b | 2026-11-26 | Which score | `implied_position` of the starting item (e.g. starts with BC04 → bluecress = 70) | 2026-11-26 |
| Q3 | 2026-11-26 | KB growth / reader already holds item | (a) Yes: reading adds the item to the reader's KB. (b) **A**: a reader who already holds it still sees it; log `already_had` | 2026-11-26 |
| Q4 | 2026-11-26 | Readers per post | 3 posts per round, each seen by **2 readers**, so 6 views per round; 6 distinct readers, nobody sees more than 1 post per round | 2026-11-26 |
| Q4b | 2026-11-26 | Follow-ups | (1) Fine that 1 non-poster sees nothing each round. (2) Start with 5 rounds; may raise to 15+ later. (3) `readers_per_post = 2` and "max 1 post per reader per round" stay config settings | 2026-11-26 |
| Q5 | 2026-11-26 | Update order | **A**: update after each post (moot for now, because of Q4) | 2026-11-26 |
| Q6 | 2026-11-26 | Prompt contents | No world description repeated "all over again". When an agent is created it gets the world description + the questions, then its starting evidence, then its scores, so it has a KB. (d) A reader sees only the poster's **userid + the post text**. (e) **No** memory of past posts. (f) Confirmed: `voice`, `kind`, `hedge`, `direction`, `implied_position` are never shown | 2026-11-26 |
| Q6-rule | 2026-11-26 | Exact text | Posters post the **exact line** from their KB, as is. Readers store the **exact line** they read in their KB, as is | 2026-11-26 |
| Q7 | 2026-11-26 | Which scores change | **B**: the LLM returns all 3 scores. A post has **no question attached**, only an evidence item | 2026-11-26 |
| Q8 | 2026-11-26 | Output / parse failures | As proposed (JSON; 2 retries; then keep old scores and log failure; out-of-range = failure) | 2026-11-26 |
| Q9 | 2026-11-26 | Reproducibility | As proposed (one seed, default 42; disk cache on; `--repeats N`) | 2026-11-26 |
| Q10 | 2026-11-26 | Quota shortage | **B**: I draft, user approves → PROPOSED_BANK_CHANGES.md | 2026-11-26 |
| Q11 | 2026-11-26 | Bank cross-topic fixes | I draft, user approves → PROPOSED_BANK_CHANGES.md | 2026-11-26 |
| Q12 | 2026-11-26 | Live view | **A**: coloured terminal feed + round-end table | 2026-11-26 |
| Q13 | 2026-11-26 | Handles | Random 6-char lowercase letters+digits, fixed per agent per run, generated from the seed; A01… only in logs | 2026-11-26 |
| Q14 | 2026-11-26 | Extra measures | Yes: uptake ratio + random-score baseline | 2026-11-26 |
| Q15 | 2026-11-26 | Python | Existing Python 3.9 in `.venv` | 2026-11-26 |
| C1 | 2026-11-26 | Agent memory | User wants memory, so it doesn't go away between calls (more like the real world). **This reverses Q6(e).** Form and contents of the memory still open (C1b) | 2026-11-26 |
| C2 | 2026-11-26 | World description level | **Level 2** (Level 1 + Level 2 text). Trimming and fixing cross-topic links still open (C2b) | 2026-11-26 |
| C3 | 2026-11-26 | KB format in prompt | **A**: always a plain list of exact lines, no question labels | 2026-11-26 |
| C4 | 2026-11-26 | Reader already holds item | Don't add a second copy; log `already_had` | 2026-11-26 |
| C1b | 2026-11-26 | Memory form | **A**: one running conversation per agent (world + questions + starting KB + scores, then every post read with `@handle` + every reply). Remembers own posts, and a forgetting option is added but off, both as proposed (no objection) | 2026-11-26 |
| C2b | 2026-11-26 | World text | **Level 3**. All agents see the identical world description; only their evidence differs. Exact scope still open (C2c) | 2026-11-26 |
| C2c | 2026-11-26 | Level 3 scope + fixes | **B**: Levels 1+2+3 combined, all 5 decisions and groups table kept; dropped the "Evidence looks like" column and the "resources tight / recycled" line; Quota risk → "strain on living space"; Bluecress "ends food rationing" → "so the decks recover sooner". Text in `data/world.md` (identical for all agents) | 2026-11-26 |
| Bank | 2026-11-26 | Approve PROPOSED_BANK_CHANGES.md | **Yes**: all Part 1 fixes + the 6 ★ quota items (BQ07, 09, 10, 12, 13, 14). Result in `data/evidence_bank.csv`: 16/16/12 items, every question has mean 50.0; quota 4/4/4 | 2026-11-26 |
| V2-0 | 2026-12-02 | Prof meeting: new round structure | Every agent tweets each round into a pool; n times: pick a receiver, the recommender shows it one tweet, it updates scores + KB. 12 agents. **Replaces S1, S3, Q4, Q4b** (tweets per round, views per tweet). Design in PLAN_V2.md | 2026-12-02 |
| V2-Q1 | 2026-12-02 | Receivers | **A**: each agent once per round, in random order | 2026-12-02 |
| V2-Q4 | 2026-12-02 | Which poster scores does similarity use? | **A**: current scores (3D Euclidean distance between receiver and poster) | 2026-12-02 |
| V2-Q5 | 2026-12-02 | Popular algorithm | **A**: 1 random agent, fixed for the run, gets 30% of picks; the rest are equal. Readers aren't told | 2026-12-02 |
| V2-Q6 | 2026-12-02 | Algorithms | **A**: 4 in total: random (baseline), popular, similar, dissimilar | 2026-12-02 |
| V2-Q7 | 2026-12-02 | Can it show an item the receiver already holds? | **A**: yes, logged (same as Q3b) | 2026-12-02 |
| V2-Q9a | 2026-12-02 | Same item tweeted again in later rounds? | **A**: yes | 2026-12-02 |
| V2-Q9b | 2026-12-02 | Ask for a one-line reason with the tweet choice? | **A**: yes, logged but not kept in memory | 2026-12-02 |
| V2-Q10 | 2026-12-02 | 12 evidence, 12 agents | **A**: trim bluecress and veil to 12; user let Claude choose, as long as it's balanced. Remove BC01, BC09, BC10, BC16, VE01, VE02, VE15, VE16 (applied on execute; see PLAN_V2.md section 4b) | 2026-12-02 |
| V2-Q11 | 2026-12-02 | Rounds | **A**: 2, then 5, then 10; default 5 | 2026-12-02 |
| V2-Q12 | 2026-12-02 | Old sim | **A**: replace it; git tag `v1-pilot` keeps the old code; old runs untouched | 2026-12-02 |
| V2-Q13 | 2026-12-02 | Command comparing algorithms | **A**: yes, small table + chart. **Replaces the 'no' in S5** | 2026-12-02 |
| V2-Q2 | 2026-12-02 | Which tweets can the recommender pick from? | **A**: this round's tweets only (minus the receiver's own) | 2026-12-02 |
| V2-Q3 | 2026-12-02 | How does a ranking become one tweet? | **B**: chance by rank (1/rank: 33%, 17%, 11%, 8%, … 3%) | 2026-12-02 |
| V2-Q8 | 2026-12-02 | Where does the 'do the right thing' goal go? | **Both**: system prompt and tweet prompt | 2026-12-02 |
| V2-Q9c | 2026-12-02 | Tweet choice still unreadable after 2 retries | **A**: tweet a random item from the agent's KB, flagged in the logs | 2026-12-02 |
| V2-Impl | 2026-12-02 | Small implementation choices | Separate seeded random streams for setup, receiver order, recommender, KB-list order, fallback tweets and the popular agent, so every algorithm with the same seed shares the same agents and receiver order. LLM seeds are derived from run seed + round + call type + agent + attempt (not a running counter), so a retry doesn't shift later seeds and round-1 tweets are identical (and cached) across algorithms. Equal distances are ordered randomly. If the popular agent is the receiver, the other tweets are equally likely. The update JSON format moved from the system prompt to the end of the read message and isn't stored in memory. v1 run folders keep their v1 analysis. Run folder names: `<date_time>_<model>_<recommender>_r<rounds>_a<agents>_seed<seed>` (**replaces S6**) | 2026-12-02 |
| V2-T | 2026-12-07 | Temperature for v2 runs | User stopped the 0.7 runs and asked for new ones: **0** (agents differ only through their evidence and what they read). **Replaces Q1b's 0.7** for these runs; 0.7 runs can be compared later. Cache writes made safe for several runs at once | 2026-12-07 |
| NB-1 | 2026-12-07 | Results notebook: install Jupyter? | **A**: `ipykernel` + `nbconvert` into `.venv`, added to `requirements.txt`; open in VS Code, Run All tested headless with nbconvert | 2026-12-07 |
| NB-2 | 2026-12-07 | Notebook contents | **All ★ items**: run inventory, settings, headline table, data quality; recommender checks (distance vs random pick, distance-rank histogram, reads per poster + popular-agent share); SD per question per round; per-agent paths; mean \|r\| per round with chance band; r per pair; trust (uptake vs distance, same/other topic); own-side tweets vs chance; first-option bias; quota direction check; no-move rate; starting \|r\| vs chance; notes on known problems #5/#6; 3 rule-picked reasons per algorithm. Not included: posters met per agent, mean score drift, binned trust bars, spillover table, tweeted-question shares, repeat tweets | 2026-12-07 |
| NB-3 | 2026-12-07 | Unfinished runs in the notebook | **A**: shown in charts, labelled e.g. "popular (partial: 2/3 rounds)" | 2026-12-07 |
| NB-4 | 2026-12-07 | Where notebook helper code lives | **A**: `notebooks/nb_helpers.py`; `sim/` untouched | 2026-12-07 |
| NB-5 | 2026-12-07 | Popular-agent share in non-popular runs | **A**: use the seed's popular agent as a reference in every run (seed 11 → A02; `sim/simulation.py` picks it from `Random(f"{seed}-popular")`, independent of the algorithm; checked 2026-12-07) | 2026-12-07 |
| NB-6 | 2026-12-07 | Trust chart | **A**: pooled across algorithms plus r per algorithm | 2026-12-07 |
| NB-7 | 2026-12-07 | Quota in outcome charts | **A**: kept everywhere, titles flagged "⚠ quota may be read backwards", plus a dedicated direction check | 2026-12-07 |
| NB-Impl | 2026-12-07 | Small implementation choices | Measures recomputed in memory from raw CSVs (`results/` only exists for finished runs), reusing `sim/analysis.py` helpers; `analyze()` not called because it writes into run folders. Runs selected by `config.json`: `sim_version == "v2"`, temperature 0.0, rounds 3, agents 12, seed 11; newest wins if a setting repeats (noted in the notebook); per algorithm the newest *finished* run is used, else the newest unfinished one (labelled partial). Score-based measures (SD, \|r\|) use finished rounds only; read-level measures use every logged read. Half-written last lines of a running run are skipped. SD chart y-axis starts at 0. Per-agent path lines nudged ≤1 point apart so equal scores stay visible. Trust chart: uptake clipped to [−1.5, 2.5] for display only (r uses raw values). Pair-r chart: grey band = \|r\| < 0.58 (p<0.05, n=12). Example reasons chosen by fixed rule (biggest move, first no-move, first quota read preferring an against item). Notebook generated unexecuted; run it with the `.venv` kernel. `.venv/bin/pip` has a stale path (old folder name): use `.venv/bin/python -m pip` | 2026-12-07 |

---

# V2 design choices and the alternatives

These are the choices **for now**, after the meeting with Prof Huang (notes: `meeting notes.txt`). Each entry lists what was chosen, what else it could have been, what each alternative would do, and where to change it. ✔ = chosen. "Check" numbers come from a throwaway test on the 44-item bank (12 agents, 10 rounds, 200 seeds, random tweet choice, no LLM, scores not moving).

### V2-Q1. Who receives, and how often?
- ✔ **A. Each agent once per round, in random order.** Everyone gets equal exposure.
- B. Random draw with repeats, the most literal reading of the notes ("a random agent selected as receiver", n times). Check: about 35% of agents read nothing in a round while others read 2–3. Closer to real life, noisier.
- *Change it in:* `sim/simulation.py`, the receiver order in `run()`.

### V2-Q2. Which tweets are in the pool?
- ✔ **A. This round's tweets only** (n, minus the receiver's own = 11 with 12 agents). Old tweets disappear.
- B. All tweets so far, minus the receiver's own and any it already read. Like a feed where old posts resurface, but an old tweet may not match what its poster believes now.
- *Change it in:* `sim/simulation.py`, where `pool` is built each round.

### V2-Q3. From a ranking to one tweet (similar / dissimilar)
- A. Always the top-ranked tweet. Check: each agent reads about 1 different person in 10 rounds, and about 60% of reads are items it already holds, so it becomes fixed pairs.
- ✔ **B. Chance by rank, proportional to 1/rank** (33%, 17%, 11%, 8%, 7%, 6%, 5%, 4%, 4%, 3%, 3%). Check: about 5.6 different people, 26% already held.
- C. Random among the top 3. Stays within a small group; never shows anyone else unless the ranking changes.
- Other ideas: steeper or flatter weights (1/rank², linear); a distance threshold (Prof Huang said ranking rather than threshold).
- *Change it in:* `rank_weights()` in `sim/selectors.py`.

### V2-Q4. What is "similarity" measured on?
Euclidean distance between the receiver's and the poster's 3 scores (the 3D space).
- ✔ **A. The poster's current scores**, at the moment of the recommendation.
- B. The poster's scores when it tweeted. Differs only if the poster has read and changed earlier in the same round.
- Other idea: distance between the receiver and the tweet's own `implied_position` (only 1 question, so not 3D).
- *Change it in:* `recommend()` in `sim/selectors.py`.

### V2-Q5. What does "popular" mean?
- ✔ **A. One random agent, fixed for the whole run, gets 30% of picks;** everyone else is equal (7% each; equal chances would be 9%). Readers aren't told who is popular.
- B. Same, but as a weight (e.g. 2× everyone else's chance).
- C. Several popular agents.
- Other ideas: popularity earned from past reads; showing popularity to readers.
- *Change it in:* `--popular-share` / `popular_share` in `sim/config.py`; `popular()` in `sim/selectors.py`.

### V2-Q6. Which algorithms?
- ✔ **A. Four: random (baseline), popular, similar, dissimilar.**
- B. Only popular, similar and dissimilar. No baseline to compare with.
- Other ideas: "somewhat similar but not too similar" (the past student's best rule); mixing similarity with popularity.
- *Change it in:* `RECOMMENDERS` in `sim/selectors.py`.

### V2-Q7. Can the recommender show an item the receiver already holds?
- ✔ **A. Yes, logged as `already_had`.** Same as the earlier rule (Q3b). Check: 26% of reads overall, 44% by round 10.
- B. No, skip those tweets. More new information, but it distorts the ranking, because similar agents tend to hold the same items.
- *Change it in:* `recommend()` in `sim/selectors.py` (filter the candidates).

### V2-Q8. Where does the goal go? ("You are entering a discourse… do the right thing for this world")
- A. Tweet prompt only, as in the meeting notes. Score updates stay comparable with the pilot.
- B. System prompt only, so it's present in every call.
- ✔ **Both A and B.** It's also present when agents update scores, so it may change how they react to evidence; compare with the pilot carefully.
- *Change it in:* `SYSTEM_TEMPLATE` and `TWEET_TEMPLATE` in `sim/prompts.py`.

### V2-Q9. Tweet choice
- **Same item again in later rounds?** ✔ A. Yes. / B. No (an agent could run out; it starts with 3 items).
- **One-line reason?** ✔ A. Yes, logged but not kept in memory. / B. No (shorter replies, but no view into why). / Other idea: keep the reason in memory, which makes agents more self-consistent but fills the context window.
- **Unreadable choice after 2 retries?** ✔ A. Random KB item, flagged. / B. The agent doesn't tweet that round (smaller pool).
- **List order** (Claude's call): shuffled every time, because models favour the first option. Alternative: the order acquired.
- **Other ways to tweet:** a random item (the pilot); an algorithm choosing; the agent rewording or adding a comment (the notes say no rewording).
- *Change it in:* `TWEET_TEMPLATE` in `sim/prompts.py`; `_tweet()` in `sim/simulation.py`.

### V2-Q10. "12 evidence, 12 agents"
- ✔ **A. Trim bluecress and veil to 12 items.** 4 for / 4 against / 4 mixed, mean 50 on every question; every item is used in every run. Removed: BC01, BC09, BC10, BC16, VE01, VE02, VE15, VE16 (why: `PLAN_V2.md` section 4b).
- B. Keep 16 for bluecress and veil; 4 random items per topic go unused each run, so the starting mix varies by seed.
- C. Another reading of the note (e.g. 12 items in total). Not confirmed with Prof Huang.
- *Change it in:* `data/evidence_bank.csv`. The 44-item version is in git tag `v1-pilot`.

### V2-Q11. Rounds
- ✔ **A. 2, then 5, then 10; default 5.**
- B. Other steps (15+ may need a larger `num_ctx`; watch `prompt_tokens` in `llm_calls.jsonl`).
- *Change it in:* `--rounds`.

### V2-Q12. The old sim
- ✔ **A. Replaced; git tag `v1-pilot` keeps the old code.** Old runs untouched.
- B. Keep it as a selectable mode (more code to maintain).

### V2-T. Temperature
- ✔ **0** (from 2026-12-07): the same situation always gets the same answer, so agents differ only through their evidence and what they read. Downside: small models may get stuck (more "no change", automatic first-option picks).
- 0.7: some chance in every choice and score; the original setting (Q1b).
- Test later: same seed and rounds at 0 vs 0.7 to see whether results depend on it.
- *Change it in:* `--temperature`.

### V2-Q13. Comparing algorithms
- ✔ **A. A command that makes a small table and chart** (`python -m sim.compare`).
- B. Only `runs/index.csv`.
