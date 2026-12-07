# The Long Patience: LLM agent simulation

A round-based simulation for a CS4490 thesis on **belief-dependent trust and factionalization in LLM agents**. Identical LLM agents live on a fictional generation starship (*The Long Patience*) and score 3 unrelated questions from 0 (against) to 100 (for). Each round, every agent tweets a line of evidence it chooses from its knowledge bank; then a recommender shows each agent one tweet, and the LLM decides how that reader's scores change. Everything is logged so we can measure:

- whether agents trust evidence less from sources who disagree with them (same topic and other topics);
- whether beliefs on unrelated topics become correlated (factions), as in Weatherall & O'Connor's factionalization model.

| | |
|---|---|
| Design decisions (every choice, with the date) | [`DECISIONS.md`](DECISIONS.md) |
| Design choices and their alternatives (v2) | [`DECISIONS.md`](DECISIONS.md), second half |
| Plan for this version (v2) | [`PLAN_V2.md`](PLAN_V2.md) |
| Pilot (v1) plan; code in git tag `v1-pilot` | [`PLAN.md`](PLAN.md) |
| Evidence bank edits and why | [`PROPOSED_BANK_CHANGES.md`](PROPOSED_BANK_CHANGES.md) |
| Pilot (v1) results | [`reports/pilot_results_2026-11-26.html`](reports/pilot_results_2026-11-26.html) |

---

## 1. How it works

### 1.1 One run, start to finish

```mermaid
flowchart TD
    A["You run <b>run.py</b><br/>(answer the questions or pass flags)"] --> B
    subgraph SETUP["Setup"]
        B["Create 12 identical agents<br/>each gets a random @handle"] --> C["Hand out evidence:<br/>1 unused item per question per agent<br/>(never given twice)"]
        C --> D["Starting score on each question =<br/>that item's implied_position"]
        D --> E["Memory starts: world text + goal + 3 questions<br/>+ starting evidence + starting scores"]
    end
    E --> T
    subgraph ROUND["Each round (repeated k times)"]
        T["<b>1. Everyone tweets.</b> Each agent (LLM) chooses<br/>one exact line from its knowledge bank"] --> POOL["This round's pool of 12 tweets<br/>(on nobody's feed yet)"]
        POOL --> V["<b>2. Next receiver</b><br/>(each agent once, random order)"]
        V --> REC["<b>3. Recommender</b> picks ONE tweet<br/>(never the receiver's own)"]
        REC --> U["<b>4. Receiver updates</b>: LLM returns a reason + 3 scores;<br/>the line joins its knowledge bank"]
        U -->|next receiver, with the new scores| V
    end
    U -->|next round| T
    U --> Z["Analysis: tables, charts, metrics, summary.md<br/>+ a row in runs/index.csv"]
```

### 1.2 The four recommenders

Distance = Euclidean distance between the receiver's and the poster's 3 current scores (3D).

| `--reco` | Which tweet a receiver is shown |
|---|---|
| `random` | Any tweet, equal chance (baseline) |
| `popular` | One random agent, fixed for the run, gets 30% of picks; the rest are equal. Agents aren't told |
| `similar` | Posters ranked closest first; chance proportional to 1/rank (33%, 17%, 11%, … 3%) |
| `dissimilar` | Same, farthest first |

There's no distance cutoff. A receiver can be shown an item it already holds (logged). Every candidate and its chance is saved, so any pick can be checked.

### 1.3 What an agent is

```mermaid
flowchart LR
    subgraph AGENT["Agent (all identical, no personas)"]
        H["@handle<br/>e.g. k7q2xa"]
        SC["Scores 0–100<br/>bluecress · veil · quota"]
        KB["Knowledge bank<br/>exact evidence lines<br/>(no topic labels, no duplicates)"]
        MEM["Memory = one running conversation<br/>setup → posts read → own replies → own posts"]
    end
    KB -->|the agent chooses one| TW["Tweets"]
    TW -->|lines read are added to| KB
```

What an agent's prompt looks like (built fresh for each call from its memory):

```
SYSTEM   You are an ordinary adult member of the crew … [world description: Levels 1–3]
         You are entering a discourse on the Bulletin. Your goal is to do the right thing for this world.
         The 3 questions … score 0 = strongly against, 100 = strongly for …
USER     Your username is @p3m9zt. Before the Moot, this is the evidence you have come across:
           - "…"  - "…"  - "…"
         Your current scores are: bluecress 45, veil 60, quota 35.
         [Round 1] You (@p3m9zt) posted on the Bulletin: "…"
         [Round 1] @k7q2xa posted on the Bulletin: "…"   Give your scores now.
ASSISTANT {"reason": "…", "bluecress": 45, "veil": 55, "quota": 35}

then one of two requests (the request itself isn't kept in memory):
TWEET    [Round 2] You are entering a discourse … do the right thing … choose whatever you want to post.
         Your knowledge bank: 1. "…"  2. "…"  3. "…"  (shuffled every time)
         → {"reason": "…", "choice": 2}
READ     [Round 2] @x1b8rr posted on the Bulletin: "…"   Give your scores now.
         → {"reason": "…", "bluecress": n, "veil": n, "quota": n}
```

Agents never see the evidence's topic label, its scores (`implied_position`, `direction`), or anyone else's scores. A reader sees only the poster's `@handle` and the exact line.

### 1.4 How the code fits together

```mermaid
flowchart LR
    RUN["run.py<br/>asks settings / reads flags"] --> SIM["sim/simulation.py<br/>the round loop"]
    CFG["sim/config.py<br/>all settings + questions"] --> SIM
    BANK["sim/bank.py<br/>data/evidence_bank.csv"] --> SIM
    WORLD["data/world.md"] --> PR
    SIM --> SEL["sim/selectors.py<br/>the 4 recommenders<br/><i>add recommenders here</i>"]
    SIM --> PR["sim/prompts.py<br/>all prompt wording<br/><i>edit wording here</i>"]
    SIM --> LLM["sim/llm.py<br/>mock · Ollama · Hugging Face<br/>parse JSON · retry · cache"]
    SIM --> LOG["sim/logger.py<br/>CSV/JSONL logs + live feed"]
    SIM --> VER["sim/versions.py<br/>fingerprints of prompt/bank/world/code"]
    LOG --> FILES[("runs/&lt;run&gt;/")]
    RUN --> AN["sim/analysis.py<br/>tables · charts · summary.md"]
    FILES --> AN
    AN --> IDX["sim/index.py<br/>runs/index.csv (all runs)"]
    AN --> CMP["sim/compare.py<br/>algorithms side by side"]
```

### 1.5 What gets measured

| Measure | What it shows | Where |
|---|---|---|
| Score after every read, per agent | How each agent's beliefs move | `plots/agent_A01.png`, `plots/all_agents_grid.png` |
| Mean \|Pearson r\| across question pairs, per round | **Factions**: do unrelated beliefs line up? Compared with a random-score baseline | `results/per_round_metrics.csv`, `plots/factions_and_spread.png` |
| SD of scores per question, per round | Polarization (rising) vs consensus (falling) | same |
| Change by evidence direction (−1 / 0 / +1) | Do agents move the way the evidence points? | `results/update_by_direction.csv` |
| Uptake = change ÷ (implied_position − score before) | How far toward the item's score an agent moves | `results/views_with_measures.csv` |
| Uptake vs reader–poster distance (same topic / other topics) | **Trust test** (RQ1 / RQ2) | `results/trust_test.csv`, `plots/trust_test.png` |
| Change on the questions the post is *not* about | Spillover between topics | `summary.md` |
| Distance to the poster shown vs random; posters met; reads per poster | Did the recommender do what it says? | `results/exposure_per_round.csv`, `results/reads_per_poster.csv`, `plots/exposure.png` |
| Own-side tweets, first-option picks, repeats | What agents choose to tweet, and whether list position drives it | `summary.md`, `posts.csv` |
| No-change share, parse failures, already-had reads | Data quality | `summary.md` |

---

## 2. Setup (once)

Needs Python 3.9+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### Getting a free model

**Ollama (recommended: free, no key, runs locally).** Paste one line at a time:

```
brew install ollama
brew services start ollama
ollama pull qwen3:4b
ollama run qwen3:4b "say hi"
```

Type `/bye` to leave the test chat. Without Homebrew, download the app from https://ollama.com/download instead.

**Hugging Face (optional).**
1. Make a free account at https://huggingface.co.
2. Settings → Access Tokens → Create new token → **Fine-grained** → tick **"Make calls to Inference Providers"**.
3. Copy `.env.example` to `.env` and put the token in it: `HF_TOKEN=hf_...`. `.env` is git-ignored; never commit it.
4. Free accounts get a small monthly credit (Settings → Billing).

---

## 3. Run

From this folder:

```
.venv/bin/python run.py
```

It asks for each setting. Press Enter to keep the value in brackets:

```
  Model: mock = fake test model, ollama = local Qwen3, hf = Hugging Face [mock/ollama/hf, Enter = ollama]:
  Recommender: random = baseline [random/popular/similar/dissimilar, Enter = random]:
  Number of rounds [1-1000, Enter = 5]:
  Number of agents [2-12, Enter = 12]:
  Random seed (same seed = same run) [0-1000000000, Enter = 42]:
```

Max 12 agents, because each question has 12 starting items.

**Or skip the questions:**

| What | Command |
|---|---|
| Everything at once | `.venv/bin/python run.py --llm ollama --reco similar --rounds 5` |
| Fake model (free, instant test of the pipeline) | `.venv/bin/python run.py --llm mock --reco popular` |
| Compare algorithms (after running each one) | `.venv/bin/python -m sim.compare` |
| Hugging Face | `.venv/bin/python run.py --llm hf` (default `Qwen/Qwen3-14B`) |
| Repeat with seeds 42, 43, 44 | `... --repeats 3` |
| Different model | `--model qwen3:8b` (Ollama) or `--model google/gemma-3-12b-it` (HF) |
| Other settings | `--agents --popular-share --seed --temperature --max-tokens --forget-after N --no-cache --quiet` |
| Check the code | `.venv/bin/python -m unittest discover tests` |

All four algorithms, one after another:

```
for r in random popular similar dissimilar; do .venv/bin/python run.py --llm ollama --reco $r --rounds 5; done
```

While it runs, the terminal shows each tweet (with the agent's reason for choosing it), which tweet each reader was shown and why, how its 3 scores moved, and a score table after every round. Stop with Ctrl+C. Calls per run: rounds × agents × 2.

All defaults are in `sim/config.py`. The same seed gives the same agents, starting evidence, reading order and popular agent for every algorithm and model, so they can be compared head to head.

---

## 4. Outputs

Nothing is overwritten. Each run gets its own folder, and `runs/index.csv` lists all runs.

**`runs/index.csv`**: one row per run with its settings (date, duration, version, recommender, model, rounds, agents, seed, version fingerprints) and headline results (% no change, mean change, uptake, factions |r| start/end, SD per question, trust r's, parse failures). Rebuilt after every run. To rebuild by hand: `.venv/bin/python -m sim.index`.

**One folder per run:** `runs/<date_time>_<model>_<recommender>_r<rounds>_a<agents>_seed<seed>/`. `python -m sim.compare` writes to `runs/comparisons/`.

| File | What's in it |
|---|---|
| `summary.md` | **Start here.** Key numbers, what each means, flags for anything odd |
| `config.json` | Every setting, model, start/finish time, duration, Ollama/Python version, version fingerprints |
| `system_prompt.txt`, `prompt_templates.txt` | The exact wording agents got |
| `agents.csv` | Agent id, @handle, starting knowledge bank and scores |
| `posts.csv` | One row per tweet: round, poster, evidence id, topic (hidden from agents), text, poster's scores, the list it chose from, position picked, own side or not, reason |
| `views.csv` | One row per read: reader's 3 scores before/after, poster's 3 scores at that moment, recommender, distance, closeness rank, chance, already-had flag, parse status, reason |
| `recommendations.jsonl` | Every pick: all candidate tweets with distance, rank and chance |
| `llm_calls.jsonl` | Every LLM call (`kind` = tweet or update): exact messages, raw reply, parsed scores, errors, prompt length, time |
| `snapshots.csv`, `kb_snapshots.jsonl` | Every agent's scores / knowledge bank at the start and end of every round |
| `agent_memories.jsonl` | Each agent's full memory at the end |
| `results/*.csv`, `plots/*.png` | The measures in section 1.5 |

**Version fingerprints** (`prompt_templates_hash`, `bank_hash`, `world_hash`, `code_hash`) are short codes that change whenever that text changes, so you can tell which runs are comparable.

Re-analyse a v2 run: `.venv/bin/python -m sim.analysis runs/<folder>` (pilot runs need the code in tag `v1-pilot`). LLM replies are cached in `cache/`, so re-running the same seed and settings is free. Use `--no-cache` for fresh calls.

---

## 5. Files

| File | What it does |
|---|---|
| `run.py` | Entry point: asks for settings, runs, analyses, updates the index |
| `sim/config.py` | All settings + the 3 question texts |
| `sim/bank.py` | Loads the evidence bank; hands out starting items without replacement |
| `sim/agent.py` | Agent: handle, scores, knowledge bank, memory |
| `sim/selectors.py` | The four recommenders. **Add recommenders here** |
| `sim/prompts.py` | All prompt wording. **Edit wording here** |
| `sim/llm.py` | Mock / Ollama / Hugging Face backends, JSON parsing, retries, cache |
| `sim/simulation.py` | The round loop |
| `sim/logger.py` | Log files + live terminal feed |
| `sim/analysis.py` | Per-run tables, charts, metrics, `summary.md` |
| `sim/index.py` | `runs/index.csv` across all runs |
| `sim/compare.py` | Table + chart comparing algorithms |
| `tests/` | Checks that run with the fake model |
| `sim/versions.py` | Version fingerprints |
| `data/evidence_bank.csv` | Evidence bank: 12 items per question (4 for, 4 against, 4 mixed, mean 50); each with `implied_position` (0–100), `direction` (−1/0/+1), kind, hedge, voice, text |
| `data/world.md` | World description shown to every agent |
| `reports/` | Write-ups of results |
