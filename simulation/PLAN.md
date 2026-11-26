# Plan: round-based LLM-agent simulation (The Long Patience)

Status: **All questions answered (see DECISIONS.md). Bank edited; world text drafted. Waiting for user's "execute".** No code written yet. Where this file and DECISIONS.md disagree, DECISIONS.md wins.

## 0. Design as decided so far (overrides older text below)

- **World text** = `data/world.md` (Levels 1+2+3 with the approved fixes), identical for every agent.
- **Memory:** one running conversation per agent. It opens with the world + the 3 questions + the starting KB + the starting scores, then adds every post it reads (`@handle` + exact text), every reply it gave (3 scores + reason) and its own posts. A forgetting setting exists but is off.
- **Agent state** = that conversation + its KB (exact evidence lines, no question labels, no duplicates) + its current scores on all 3 questions.
- **Starting scores** = `implied_position` of the agent's starting item on each question. No LLM call at setup.
- **Round:** 3 random posters, each posting an exact line picked at random from its KB. Each post goes to 2 readers, 6 distinct readers in all (1 non-poster sees nothing). A reader sees only `@handle` + the exact text. The LLM returns **all 3 scores** + a reason. The exact line is added to the reader's KB (logged as `already_had` if they held it). No memory of past posts.
- **Logs:** `views.csv` stores all 3 reader scores before and after, plus all 3 poster scores. The evidence's question (from the bank) is used **only in analysis**, never shown to agents.
- LLM: Ollama Qwen3 4B by default, Hugging Face switchable. Temperature 0.7, max_tokens 200, thinking off. JSON output; 2 retries; seed 42; cache on.
- Live view: coloured terminal feed. Extra measures: uptake + random baseline. Python 3.9 in `.venv`.
- Defaults: 10 agents, 3 posters, 2 readers per post, 5 rounds. All changeable in the config.

---

## 1. My understanding (short)

- 10 identical LLM agents (no personas). Each has a 0–100 score on 3 unrelated questions (`bluecress`, `veil`, `quota`) and a knowledge bank (KB) of evidence items.
- Start: each agent gets 1 unused item per question from `evidence_bank.csv` (3 items each). Given-out items are marked **taken**.
- Each round (5 rounds by default): 3 random posters → each posts 1 random item from its own KB, as-is, no commentary → **each post is shown to 2 readers; the 6 readers are all different non-posters, so nobody sees more than 1 post per round** (1 of the 7 non-posters sees nothing) → each reader's LLM gets its state + the post and returns a new score → the item joins the reader's KB → scores stored in code → everything logged.
- Starting scores: each agent's score on a question = the score of the one starting item it got on that question (no LLM call).
- **New from you:** readers see the poster's handle (e.g. `@k7q2xa`, 6 chars, fixed per agent for the whole run).
- Goal now: study the **system design**, using a **free** model (Ollama local or Hugging Face). Mock LLM first, real model after.
- You want to **watch it live**: posts, who read them, score changes, as they happen.
- Point of the data: same-topic and cross-topic trust (RQ1/RQ2) and factionalization (mean |Pearson r| across question pairs).

---

## 2. Evidence bank check (cross-topic links). Nothing changed yet

Balance looks good for `bluecress` and `veil`: 16 items each, 5 for / 5 against / 6 mixed, mean `implied_position` = 50.0 exactly.

Possible cross-topic links I found, most important first:

| # | Items | Link | Why it matters | Suggested fix (needs your OK) |
|---|---|---|---|---|
| 1 | **BC16, BQ02, VE13, VE05, VE07** | Shared theme: **the ship's ageing machinery and thin safety margins** (deck heater failed; air recyclers near limit / "breakdown"; hull plating fatigue; old untested patches; not enough spare plates). | All five are **"against" (−1)** items. That's a hidden common cause: an agent that comes to believe "this ship is fragile" could become cautious on all three questions at once. That would make beliefs correlate for a real reason, which would look like factions. | Reword so each risk is specific to its own question and doesn't sound like general ship decay. E.g. BC16 → the algae is fussy about *light cycles* (a biology fact, not equipment); BQ02 → argument about *cabin space / food per person*, not "breakdown". I'd draft rewrites for you to approve. |
| 2 | BC09 ↔ BQ02 | "Water-recycling work" (Bluecress) vs "air recyclers" (quota): both are about the ship's recycling systems. | Weak, but same resource family as #1. | Replace with a cause that has nothing to do with ship systems, e.g. "a change in the cleaning solution used in those mess halls". |
| 3 | BQ01 ↔ Veil | "Wants her children to reach **Haven** with enough hands": the Veil decision is about reaching Haven sooner. | Weak: an LLM could reason "if we arrive sooner, fewer people are needed". | Optional: drop "reach Haven", e.g. "wants her children to grow up with enough hands to share the work". |
| 4 | BQ01, BQ03 | "Enough hands", "extra work shifts": a labour-shortage theme. | Labour shortage belongs to the **Early Waking** question (not in this sim). It only becomes a link if the world description we show mentions Early Waking. | Ties to Q6a: if we only describe the 3 questions in use, this is fine as is. |
| 5 | `quota` overall | Only 6 items: 3 for, 2 against, 1 mixed; mean 51.7 (a slight "for" tilt). | Not a cross-topic link, but an imbalance, plus the shortage (Q10). | Fix together with Q10. |

Not a problem: the `voice` column (e.g. "technician" appears in both BC07 and BQ02), as long as `voice` is **not shown to agents**. It isn't in the item text. (Q6e)

---

## 3. Architecture

Plain Python, few dependencies: `requests`, `pandas`, `matplotlib`, `python-dotenv`, plus `rich` only if you pick the nicer live terminal view (Q12). Works on your Python 3.9, inside a virtual environment (`.venv`).

```
simulation/
  PLAN.md               this file
  DECISIONS.md          every question, your answer and the date
  README.md             how to run, change parameters, where outputs go (written last)
  requirements.txt
  .env.example          template for HF_TOKEN etc. (the real .env is git-ignored)
  .gitignore            .env, .venv, runs/, cache/
  run.py                entry point, e.g.  python run.py --llm mock --rounds 5 --seed 42
  data/
    evidence_bank.csv   copy of your bank (+ approved edits); your original stays untouched
    world.md            world text shown to agents (level picked in Q6a)
  sim/
    config.py           all parameters in one dataclass, with defaults; overridable from the command line
    bank.py             load bank, track "taken" items, initial handout without replacement
    agent.py            Agent: id, handle, scores, initial scores, KB, view counts
    selectors.py        pluggable: choose posters, choose item to post, choose readers (random for now)
    prompts.py          prompt templates (only file you need to edit to change wording)
    llm.py              MockLLM, OllamaLLM, HuggingFaceLLM + disk cache + JSON parsing + retries
    simulation.py       the round loop
    logger.py           writes CSV/JSONL rows + prints the live feed
    analysis.py         agent table, charts, metrics, summary.md (also runnable on an old run folder)
  runs/<YYYY-MM-DD_HH-MM-SS>/   one folder per run (Section 3.3)
```

### 3.1 Round loop (pseudo-code)

```
setup: agents get handles + 1 untaken item per question; starting scores (Q2)
for r in 1..R:
    snapshot(start of round r)
    posters = choose_posters(agents, k=3)                 # pluggable
    posts   = [Post(p, choose_item(p.kb)) for p in posters]  # pluggable, random for now
    pool = shuffle(non_posters)                            # 7 agents
    for post in posts:
        post.readers = take 2 from pool (no repeats)       # pluggable; 6 distinct readers
    for post in posts (random order), for reader in post.readers:
        prompt -> LLM -> parse -> store new score -> log view -> print live line
        add item to reader's KB (log already_had if they held it)
    snapshot(end of round r)
analysis(run folder)
```

### 3.2 Pluggable parts

Selectors are plain functions picked by name in the config (`reader_selector="random"`), so later you can add `"similar_scores"` without touching the loop. Same for `post_chooser` (random → later: agent's choice) and the LLM backend (`mock` / `ollama` / `hf`).

### 3.3 Log files per run (tidy, open in pandas or Excel)

| File | One row per | Columns |
|---|---|---|
| `config.json` | run | seed, model, provider, temperature, max_tokens, n_agents, n_posters, n_readers, n_rounds, all choices from DECISIONS.md, bank file hash, git-free code version (file hash) |
| `agents.csv` | agent | agent_id, handle, initial KB item ids |
| `posts.csv` | post | round, post_id, poster_id, poster_handle, evidence_id, question, text, poster score on each of the 3 questions at posting time |
| `views.csv` | view | round, post_id, view_order, poster_id, poster_handle, reader_id, evidence_id, question, direction, implied_position, reader score before / after (that question), reader's other two scores, poster's 3 scores at that moment, reader already had item (y/n), parse_ok, n_retries, llm_call_id |
| `llm_calls.jsonl` | LLM call | call_id, purpose (init / update), exact prompt, raw output, parsed number, reason text, latency, cache hit |
| `snapshots.csv` | agent × round × {start,end} | round, when, agent_id, score per question, KB size |
| `kb_snapshots.jsonl` | agent × round × {start,end} | full list of KB item ids |

### 3.4 Outputs at the end (in the run folder)

1. `agent_table.csv`: agent × question → original, final, change, posts seen on that question.
2. `plots/agent_A01.png` … `agent_A10.png`: score after every view, one line per question; `plots/all_agents_grid.png` (2×5 grid).
3. Metrics (CSVs + plots), each explained in `summary.md`:
   - **Factionalization:** mean |Pearson r| across the 3 question pairs, per round.
   - **Spread:** SD and variance per question per round (polarization vs consensus).
   - **Direction check:** mean update by evidence direction (−1/0/+1), and update vs (`implied_position` − score before).
   - **Trust test (exploratory):** update size vs reader–poster distance on the same question, and on the other questions (Euclidean). With ~90 views this is only a sanity check, not a result.
   - Share of views with no change; parse failures and out-of-range answers.
   - Items that moved people most (mean |change| per evidence id).
   - `summary.md`: numbers plus flags for anything odd (e.g. LLM always returns 50, or always jumps to `implied_position`).
4. Extra measures I suggest (small, will add only if you say yes, see Q14): **uptake** = actual change ÷ (implied_position − score before); and a **"null" baseline** = the same metrics on random scores, so you can tell whether a |r| value is above chance with n = 10.

### 3.5 Live view while running

Every LLM call prints a line as it happens, e.g.

```
── Round 2 ─────────────────────────────────────────
[POST] @k7q2xa (A03) → VE04 [veil, +1]  "Hull engineers point out that the forward shield…"
   @p3m9zt (A07) reads  veil 48 → 55 (+7)   "Long track record of the shield…"
   @x1b8rr (A01) reads  veil 62 → 62 ( 0)
   ...
[ROUND 2 END] scores table: 10 agents × 3 questions (changes highlighted)
```

Logs are written row by row as well, so you can open `views.csv` mid-run. Options for how fancy this is are in Q12.

### 3.6 Order of work after you OK this

1. Fill `DECISIONS.md` with your answers. 2. Apply approved bank edits (show you the diff first). 3. Build everything with the **mock LLM**, run 5 rounds, show you the logs, plots and summary. 4. Help you install Ollama and/or get the HF token. 5. Small real test (1 round), then a full run. 6. README.

Rough cost and time: a run = 3 posts × 2 readers × 5 rounds = **30 LLM calls** (starting scores need no calls). Ollama on your M2 with a ~4B model: probably ~3–8 s per call, so a few minutes per run (to be measured). Hugging Face: fast and very cheap at this size.

Note: with 6 views per round, each agent sees only about 3 posts across 5 rounds, so the per-agent charts will have about 3 points each and the trust analysis will have 30 data points per run. Repeats (Q9) or more rounds will matter.

---

## 4. Questions for you (answer like "Q1: A, Q2: C, …"; my recommendation is marked ★)

**Q1. Model / provider (free).** Your Mac has 8 GB RAM, which matters for local models.
- A ★ **Both backends, switchable in config.** Default = **Ollama + Qwen3 4B** (free, no key, offline, fully reproducible, fits in 8 GB). Use Hugging Face for an ~8B model when you want something closer to the research plan.
- B Ollama only, Qwen3 4B.
- C Ollama only, an 8B model (Qwen3 8B / Llama 3.1 8B). Closer to the plan's "~8B", but very tight on 8 GB RAM: slow, and may swap.
- D Hugging Face Inference Providers only (needs a free HF token). Free accounts get a **small monthly credit** (I believe about $0.10/month; I'll check the current number before relying on it). ~120 short calls per run is cheap, but you could run out after a few runs, and providers can change.

Sub-questions: **temperature** ★0.7 with a fixed seed (identical agents at temperature 0 tend to answer identically) or 0? **max tokens** ★150 (enough for `{"score", "reason"}`). For Qwen3, ★turn off its "thinking" mode (faster, and the output is just the JSON).

**Q2. Starting scores.**
- A All 50.
- B Random uniform 0–100 (seeded).
- C ★ The LLM reads the agent's starting item on each question and reports a score (starting from a neutral 50). Beliefs then come from the KB. Costs 30 extra calls.
- D Random, then C on top.

**Q3. KB growth.** (a) Does reading a post add that item to the reader's KB, so it can be re-posted later? ★Yes (matches the "2 evidences" note). (b) A reader who already holds the item:
- A ★ Still sees it; we log `already_had = yes` so you can filter it out later.
- B Skip them: pick readers only from agents who don't hold it (the pool may shrink below 6).

**Q4. Readers per post.**
- A ★ Each post gets its own random 6 (out of the 7 non-posters), so an agent may see 0–3 posts in a round.
- B One group of 6 sees all 3 posts.

**Q5. Update order (if a reader sees several posts in a round).**
- A ★ Update after each post, one at a time. Posts processed in a random (seeded) order each round, and the new score carries into the next post.
- B One update after seeing all of them together (harder to tell which post caused the change).

**Q6. What the reader's prompt contains.** (This matters most for the trust test.)
- (a) World description: ★Level 1, cut down to the 3 questions we use (keeps Early Waking/Archive out; see bank finding #4) / full Level 1 / Level 2 / Level 3.
- (b) Reader's own scores: ★all 3 / only the post's question.
- (c) Reader's own KB: ★full KB (all questions) / only items on the post's question / none.
- (d) **About the poster** (you asked for the handle, which conflicts a bit with the meeting note "don't want to attribute", so please confirm):
  - A Handle only. With no other info, a reader can't know where the poster stands, so trust-by-distance can only appear through memory (e)
  - B Handle + the poster's current scores on all 3 questions. The most direct test of RQ1/RQ2, but the most "attribution".
  - C Handle + the poster's last few posts (like a profile page). The reader infers the stance; more natural.
  - D ★ Make it a config switch (`poster_info = handle | handle+scores | handle+history`). Start with **A** for the first runs, then compare.
- (e) Memory: does the prompt list posts the reader saw in earlier rounds (with handles)? ★Yes, the last N = 5. Without memory, handles carry no information at all.
- (f) The `voice`, `kind`, `hedge`, `direction` and `implied_position` columns are **never shown** to agents. ★Confirm.

**Q7. Which scores can change in an update?**
- A ★ Only the post's question (cleaner; cross-topic *effects* are still measured through distances).
- B The LLM returns all 3 (shows spillover, but invites the LLM to link topics by itself).

**Q8. Output and parse failures.** Format ★`{"score": <int 0-100>, "reason": "<one sentence>"}`. On failure ★retry up to 2 times (same prompt + a "reply with JSON only" reminder), then keep the old score and log `parse_ok = no`. Out-of-range numbers: ★count as a failure (don't clip).

**Q9. Reproducibility.** Seed: ★one `--seed` (default 42) drives all random choices. LLM cache: ★on (same prompt + model + temperature + seed → reuse the saved answer, so reruns are free; turn off with `--no-cache`). Repeats per setting: ★1 for now, plus a `--repeats N` option that runs seeds 42, 43, …

**Q10. Quota shortage (6 items, 10 agents need one each).**
- A You write ≥4 more (better: 6, to reach 12 with a 3/3/… balance).
- B ★ I draft 8 candidates in the same style and you approve/edit 6 of them. Target: 12 items, balanced for/against/mixed, mean ≈ 50, no cross-topic links.
- C Drop quota for now (2 questions only: factionalization then has only 1 question pair, which is weak).
- D Allow quota duplicates at the start.

**Q11. Bank fixes from Section 2.** For each of #1–#3: ★I draft rewrites, you approve / edit / reject. Edited bank saved as `data/evidence_bank.csv`; your original file stays untouched.

**Q12. Live view.**
- A ★ Coloured terminal feed (as in 3.5) + a scores table at each round's end. Simple, no extra tools.
- B A local browser dashboard (Streamlit) with live charts. Prettier, but more code and one more dependency.
- C A now, B later.

**Q13. Handles.** ★Random 6-character lowercase letters+digits (e.g. `k7q2xa`), fixed per agent for a run, generated from the seed. Internal ids (`A01`…) are only used in logs, never shown to agents. OK?

**Q14. Extra measures** (Section 3.4 item 4): uptake ratio and random-score baseline. ★Yes, both (small).

**Q15. Python setup.** ★Use your existing Python 3.9 inside a `.venv` in this folder (it's enough here). Or install a newer Python (3.12) first?

---

## 5. What you'll need to get (after Q1)

**Ollama (no key needed):**
1. Download the Mac app from https://ollama.com/download and open it (or `brew install ollama`).
2. In Terminal: `ollama pull qwen3:4b` (~2.5 GB download).
3. Test: `ollama run qwen3:4b "say hi"`. Then you're done; the sim talks to it at `http://localhost:11434`.

**Hugging Face (only if Q1 = A or D):**
1. Make a free account at https://huggingface.co.
2. Settings → Access Tokens → **Create new token** → type **Fine-grained** → tick **"Make calls to Inference Providers"** → create and copy it (starts with `hf_`).
3. Don't paste it in chat. Put it in a file `simulation/.env` as `HF_TOKEN=hf_...` (I'll create `.env.example` to copy). The code reads it from there and never prints it.
4. Check your free credit at Settings → Billing.
