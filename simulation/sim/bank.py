"""Evidence bank: load the CSV, hand out starting items without replacement."""
from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class Evidence:
    id: str
    decision: str            # which question it belongs to (never shown to agents)
    implied_position: int
    direction: int
    kind: str
    hedge: str
    voice: str
    text: str                # the exact line agents see, post and store


class EvidenceBank:
    def __init__(self, path: str):
        self.items: Dict[str, Evidence] = {}
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                e = Evidence(
                    id=r["id"].strip(),
                    decision=r["decision"].strip(),
                    implied_position=int(r["implied_position"]),
                    direction=int(r["direction"]),
                    kind=r["kind"].strip(),
                    hedge=r["hedge"].strip(),
                    voice=r["voice"].strip(),
                    text=r["text"].strip(),
                )
                self.items[e.id] = e
        self.taken: set = set()

    def __getitem__(self, eid: str) -> Evidence:
        return self.items[eid]

    def ids_for(self, decision: str) -> List[str]:
        return [e.id for e in self.items.values() if e.decision == decision]

    def draw(self, decision: str, rng: random.Random) -> Evidence:
        """Draw one untaken item for this question and mark it taken."""
        free = [i for i in self.ids_for(decision) if i not in self.taken]
        if not free:
            raise RuntimeError(f"No untaken evidence left for '{decision}'.")
        eid = rng.choice(sorted(free))
        self.taken.add(eid)
        return self.items[eid]
