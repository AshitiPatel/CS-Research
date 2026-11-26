# The Long Patience: LLM agent simulation

A round-based simulation for a CS4490 thesis on **belief-dependent trust and factionalization in LLM agents**. Identical LLM agents live on a fictional generation starship (*The Long Patience*) and score 3 unrelated questions from 0 (against) to 100 (for). Each round, some agents "tweet" a line of evidence from their knowledge bank, other agents read it, and the LLM decides how each reader's scores change. Everything is logged so we can measure:

- whether agents trust evidence less from sources who disagree with them (same topic and other topics);
- whether beliefs on unrelated topics become correlated (factions), as in Weatherall & O'Connor's factionalization model.

| | |
|---|---|
| Design decisions (every choice, with the date) | [`DECISIONS.md`](DECISIONS.md) |
| Original plan | [`PLAN.md`](PLAN.md) |
| Evidence bank edits and why | [`PROPOSED_BANK_CHANGES.md`](PROPOSED_BANK_CHANGES.md) |
| First results (pilot) | [`reports/pilot_results_2026-11-26.html`](reports/pilot_results_2026-11-26.html) |

---

## 1. How it works

### 1.1 One run, start to finish

```mermaid
flowchart TD
    A["You run <b>run.py</b><br/>(answer the questions or pass flags)"] --> B
    subgraph SETUP["Setup"]
        B["Create N identical agents<br/>each gets a random @handle"] --> C["Hand out evidence:<br/>1 unused item per question per agent<br/>(never given twice)"]
        C --> D["Starting score on each question =<br/>that item's implied_position"]
        D --> E["Memory starts: world text + 3 questions<br/>+ starting evidence + starting scores"]
    end
    E --> R
    subgraph ROUND["Each round (repeated R times)"]
        R["Pick T different posters at random"] --> P["Each poster tweets 1 exact line<br/>picked at random from its knowledge bank"]
        P --> V["Each tweet gets V random readers<br/>(anyone except its poster)"]
        V --> L["For each read: the LLM sees the reader's memory<br/>+ '@handle posted: …' and returns<br/>a reason + all 3 new scores"]
        L --> U["Store new scores in code;<br/>add the line to the reader's knowledge bank;<br/>log everything; print the live feed"]
    end
    U -->|next round| R
    U --> Z["Analysis: tables, charts, metrics, summary.md<br/>+ a row in runs/index.csv"]
```

### 1.2 One round in detail

Example with 3 tweets and 2 views per tweet:

```mermaid
sequenceDiagram
    autonumber
    participant S as Simulation
    participant P as Poster @k7q2xa
    participant R as Reader @p3m9zt
    participant M as LLM (qwen3:4b)
    S->>P: you're posting this round
    P->>S: exact line from its knowledge bank (e.g. VE04)
    S->>S: pick 2 random readers (not the poster)
    S->>M: reader's memory + "[Round 2] @k7q2xa posted: '…'"<br/>+ "your current scores are …"
    M-->>S: {"reason": "…", "bluecress": 60, "veil": 55, "quota": 40}
    S->>R: scores updated; VE04 added to knowledge bank;<br/>this read + reply added to memory
    S->>S: log the read (scores before/after, poster's scores, prompt, raw reply)
```

### 1.3 What an agent is

```mermaid
flowchart LR
    subgraph AGENT["Agent (all identical, no personas)"]
        H["@handle<br/>e.g. k7q2xa"]
        SC["Scores 0–100<br/>bluecress · veil · quota"]
        KB["Knowledge bank<br/>exact evidence lines<br/>(no topic labels, no duplicates)"]
        MEM["Memory = one running conversation<br/>setup → posts read → own replies → own posts"]
    end
    KB -->|posts from| TW["Tweets"]
    TW -->|lines read are added to| KB
```

What an agent's prompt looks like (built fresh for each call from its memory):

```
SYSTEM   You are an ordinary adult member of the crew … [world description: Levels 1–3]
         The 3 questions … score 0 = strongly against, 100 = strongly for …
         Reply with JSON: {"reason": "...", "bluecress": n, "veil": n, "quota": n}
USER     Your username is @p3m9zt. Before the Moot, this is the evidence you have come across:
           - "…"  - "…"  - "…"
         Your current scores are: bluecress 45, veil 60, quota 35.
         [Round 1] @k7q2xa posted on the Bulletin: "…"   Give your scores now.
ASSISTANT {"reason": "…", "bluecress": 45, "veil": 55, "quota": 35}
USER     [Round 3] You (@p3m9zt) posted on the Bulletin: "…"
         [Round 4] @x1b8rr posted on the Bulletin: "…"   Give your scores now.
```

Agents never see the evidence's topic label, its scores (`implied_position`, `direction`), or anyone else's scores. A reader sees only the poster's `@handle` and the exact line.

### 1.4 How the code fits together

```mermaid
flowchart LR
    RUN["run.py<br/>asks settings / reads flags"] --> SIM["sim/simulation.py<br/>the round loop"]
    CFG["sim/config.py<br/>all settings + questions"] --> SIM
    BANK["sim/bank.py<br/>data/evidence_bank.csv"] --> SIM
    WORLD["data/world.md"] --> PR
    SIM --> SEL["sim/selectors.py<br/>who posts · what · who reads<br/><i>add recommenders here</i>"]
    SIM --> PR["sim/prompts.py<br/>all prompt wording<br/><i>edit wording here</i>"]
    SIM --> LLM["sim/llm.py<br/>mock · Ollama · Hugging Face<br/>parse JSON · retry · cache"]
    SIM --> LOG["sim/logger.py<br/>CSV/JSONL logs + live feed"]
    SIM --> VER["sim/versions.py<br/>fingerprints of prompt/bank/world/code"]
    LOG --> FILES[("runs/&lt;run&gt;/")]
    RUN --> AN["sim/analysis.py<br/>tables · charts · summary.md"]
    FILES --> AN
    AN --> IDX["sim/index.py<br/>runs/index.csv (all runs)"]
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
  Number of rounds [1-1000, Enter = 10]:
  Number of agents [2-12, Enter = 10]:
  Tweets per round (each by a different agent) [1-10, Enter = 3]:
  Views per tweet (random agents, not the poster) [1-9, Enter = 2]:
  Random seed (same seed = same run) [0-1000000000, Enter = 42]:
```

Rules: each tweet's readers are random agents other than the poster. Posters can read other tweets, and one agent can read several tweets in a round (it updates after each one). Max 12 agents, because the quota question has 12 starting items.

**Or skip the questions:**

| What | Command |
|---|---|
| Everything at once | `.venv/bin/python run.py --llm ollama --rounds 10 --agents 10 --tweets 3 --views 2` |
| Fake model (free, instant test of the pipeline) | `.venv/bin/python run.py --llm mock` |
| Hugging Face | `.venv/bin/python run.py --llm hf` (default `Qwen/Qwen3-14B`) |
| Repeat with seeds 42, 43, 44 | `... --repeats 3` |
| Different model | `--model qwen3:8b` (Ollama) or `--model google/gemma-3-12b-it` (HF) |
| Other settings | `--seed --temperature --max-tokens --forget-after N --no-cache --quiet` |

While it runs, the terminal shows each tweet, who read it, how each reader's 3 scores moved (with the reason), and a score table after every round. Stop with Ctrl+C. Rough time with Ollama on a laptop: rounds × tweets × views × ~15 s.

All defaults are in `sim/config.py`. The same seed gives the same schedule of posters, items and readers whatever the model, so models and prompts can be compared head to head.

---

## 4. Outputs

Nothing is overwritten. Each run gets its own folder, and `runs/index.csv` lists all runs.

**`runs/index.csv`**: one row per run with its settings (date, duration, model, rounds, agents, tweets, views, seed, reader rule, version fingerprints) and headline results (% no change, mean change, uptake, factions |r| start/end, SD per question, trust r's, parse failures). Rebuilt after every run. To rebuild by hand: `.venv/bin/python -m sim.index`.

**One folder per run:** `runs/<date_time>_<model>_r<rounds>_a<agents>_t<tweets>_v<views>_seed<seed>/`

| File | What's in it |
|---|---|
| `summary.md` | **Start here.** Key numbers, what each means, flags for anything odd |
| `config.json` | Every setting, model, start/finish time, duration, Ollama/Python version, version fingerprints |
| `system_prompt.txt`, `prompt_templates.txt` | The exact wording agents got |
| `agents.csv` | Agent id, @handle, starting knowledge bank and scores |
| `posts.csv` | One row per tweet: round, poster, evidence id, topic (hidden from agents), text, poster's scores |
| `views.csv` | One row per read: reader's 3 scores before/after, poster's 3 scores at that moment, already-had flag, parse status, reason |
| `llm_calls.jsonl` | Every LLM call: exact messages, raw reply, parsed scores, errors, prompt length, time |
| `snapshots.csv`, `kb_snapshots.jsonl` | Every agent's scores / knowledge bank at the start and end of every round |
| `agent_memories.jsonl` | Each agent's full memory at the end |
| `results/*.csv`, `plots/*.png` | The measures in section 1.5 |

**Version fingerprints** (`prompt_templates_hash`, `bank_hash`, `world_hash`, `code_hash`) are short codes that change whenever that text changes, so you can tell which runs are comparable.

Re-analyse an old run: `.venv/bin/python -m sim.analysis runs/<folder>`. LLM replies are cached in `cache/`, so re-running the same seed and settings is free. Use `--no-cache` for fresh calls.

---

## 5. Files

| File | What it does |
|---|---|
| `run.py` | Entry point: asks for settings, runs, analyses, updates the index |
| `sim/config.py` | All settings + the 3 question texts |
| `sim/bank.py` | Loads the evidence bank; hands out starting items without replacement |
| `sim/agent.py` | Agent: handle, scores, knowledge bank, memory |
| `sim/selectors.py` | Who posts, what they post, who reads. **Add recommenders here** |
| `sim/prompts.py` | All prompt wording. **Edit wording here** |
| `sim/llm.py` | Mock / Ollama / Hugging Face backends, JSON parsing, retries, cache |
| `sim/simulation.py` | The round loop |
| `sim/logger.py` | Log files + live terminal feed |
| `sim/analysis.py` | Per-run tables, charts, metrics, `summary.md` |
| `sim/index.py` | `runs/index.csv` across all runs |
| `sim/versions.py` | Version fingerprints |
| `data/evidence_bank.csv` | Evidence bank: 16 bluecress, 16 veil, 12 quota items; each with `implied_position` (0–100), `direction` (−1/0/+1), kind, hedge, voice, text |
| `data/world.md` | World description shown to every agent |
| `reports/` | Write-ups of results |
