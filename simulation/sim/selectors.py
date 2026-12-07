"""Recommenders: which ONE tweet from this round's pool a receiver is shown.

Distance = Euclidean distance between the receiver's and the poster's 3 current scores.
To add an algorithm: write a function that takes the candidates (sorted closest first),
the popular agent's id and the popular share, and returns one chance per candidate.
Then add it to RECOMMENDERS.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .agent import Agent
from .bank import Evidence


@dataclass
class Tweet:
    post_id: str
    poster: Agent
    ev: Optional[Evidence]


@dataclass
class Candidate:
    tweet: Tweet
    distance: float
    distance_rank: int = 0    # 1 = closest poster, whatever the algorithm
    prob: float = 0.0         # chance this tweet had of being shown


@dataclass
class Pick:
    chosen: Candidate
    candidates: List[Candidate] = field(default_factory=list)


def distance(a: Agent, b: Agent) -> float:
    return math.sqrt(sum((a.scores[q] - b.scores[q]) ** 2 for q in a.scores))


def rank_weights(n: int) -> List[float]:
    """Chances for ranks 1..n, proportional to 1/rank (DECISIONS V2-Q3)."""
    w = [1 / k for k in range(1, n + 1)]
    return [x / sum(w) for x in w]


# ---------- algorithms: candidates are sorted closest first ----------
def random_(cands: List[Candidate], popular_id, share) -> List[float]:
    return [1 / len(cands)] * len(cands)


def similar(cands, popular_id, share) -> List[float]:
    return rank_weights(len(cands))


def dissimilar(cands, popular_id, share) -> List[float]:
    return rank_weights(len(cands))[::-1]


def popular(cands, popular_id, share) -> List[float]:
    """The popular agent's tweet gets `share`; the others split the rest equally.
    If the popular agent isn't a candidate (it's the receiver), all are equal."""
    is_pop = [c.tweet.poster.id == popular_id for c in cands]
    if not any(is_pop) or len(cands) == 1:
        return random_(cands, popular_id, share)
    return [share if p else (1 - share) / (len(cands) - 1) for p in is_pop]


RECOMMENDERS: Dict[str, object] = {"random": random_, "popular": popular,
                                   "similar": similar, "dissimilar": dissimilar}


def recommend(name: str, receiver: Agent, pool: List[Tweet], rng: random.Random,
              popular_id: Optional[str], popular_share: float) -> Pick:
    cands = [Candidate(t, distance(receiver, t.poster)) for t in pool if t.poster is not receiver]
    rng.shuffle(cands)                          # so equal distances end up in random order
    cands.sort(key=lambda c: c.distance)
    for i, c in enumerate(cands):
        c.distance_rank = i + 1
    for c, p in zip(cands, RECOMMENDERS[name](cands, popular_id, popular_share)):
        c.prob = p
    chosen = rng.choices(cands, weights=[c.prob for c in cands])[0]
    return Pick(chosen, cands)
