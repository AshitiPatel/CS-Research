"""Pluggable choices: who posts, what they post, who reads each post.

To add a new rule (e.g. a recommender that shows posts to agents with similar
scores), write a function with the same arguments and add it to the dict at
the bottom. Then pick it by name in the config (e.g. reader_selector="similar").
"""
from __future__ import annotations

import random
from typing import Dict, List

from .agent import Agent


# ---------- who posts ----------
def random_posters(agents: List[Agent], k: int, rng: random.Random) -> List[Agent]:
    return rng.sample(agents, k)


# ---------- what a poster posts (exact line from own KB) ----------
def random_item(poster: Agent, rng: random.Random) -> str:
    return rng.choice(poster.kb)


# ---------- who reads a post ----------
def random_readers(post_poster: Agent, agents: List[Agent], k: int,
                   rng: random.Random) -> List[Agent]:
    """Pick k different readers at random from everyone except the poster.
    Other posters can read, and one agent can read several tweets in a round."""
    candidates = [a for a in agents if a is not post_poster]
    return rng.sample(candidates, k)


POSTER_SELECTORS: Dict[str, object] = {"random": random_posters}
POST_CHOOSERS: Dict[str, object] = {"random": random_item}
READER_SELECTORS: Dict[str, object] = {"random": random_readers}
