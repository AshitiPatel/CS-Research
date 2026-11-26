"""All simulation settings in one place.

Change defaults here, or override them from the command line (see run.py).
Every setting is saved to config.json in each run folder.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent

# The 3 questions agents score (0 = strongly against, 100 = strongly for).
# Keys must match the `decision` column of the evidence bank.
QUESTIONS = {
    "bluecress": "Replant the Garden Decks with Bluecress algae this season.",
    "veil": "Steer the ship through the Veil nebula (the Veil Shortcut).",
    "quota": "Relax the one-child-per-couple Birth Quota.",
}


@dataclass
class Config:
    # --- population and schedule ---
    n_agents: int = 10               # max 12 (quota has 12 starting items)
    n_posters: int = 3               # tweets per round (1 per poster, different posters)
    readers_per_post: int = 2        # views per tweet: random agents, anyone except the poster
    n_rounds: int = 10
    seed: int = 42

    # --- pluggable parts (names of functions in sim/selectors.py) ---
    poster_selector: str = "random"
    post_chooser: str = "random"
    reader_selector: str = "random"

    # --- memory ---
    # None = remember everything. A number N = keep only the last N events
    # (setup message is never forgotten). Off for now (DECISIONS C1b).
    forget_after: Optional[int] = None

    # --- LLM ---
    llm: str = "ollama"              # mock | ollama | hf
    model: str = ""                  # empty = default for the backend (see llm.py)
    temperature: float = 0.7
    max_tokens: int = 200
    think: bool = False              # Qwen3 "thinking" mode off
    max_retries: int = 2             # extra attempts after a parse failure
    use_cache: bool = True
    mock_fail_rate: float = 0.05     # mock only: share of garbage replies, to test retries
    ollama_url: str = "http://localhost:11434"
    # Context window (tokens) for Ollama. Its default (4096) can silently cut the
    # START of long prompts, i.e. the world description. 8192 fits 15+ rounds of memory.
    num_ctx: int = 8192
    request_timeout_s: int = 300

    # --- files ---
    bank_path: str = str(ROOT / "data" / "evidence_bank.csv")
    world_path: str = str(ROOT / "data" / "world.md")
    runs_dir: str = str(ROOT / "runs")
    cache_dir: str = str(ROOT / "cache")
    handle_len: int = 6

    def to_dict(self) -> dict:
        d = asdict(self)
        d["questions"] = QUESTIONS
        return d
