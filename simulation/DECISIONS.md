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
