"""An agent: handle, scores, knowledge bank (KB) and memory (its running conversation).

Agents are identical except for their scores, KB and memory.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class MemoryEvent:
    """One thing that happened to the agent.

    user:      text the agent was shown (setup message, a post it read, or a note
               such as "you posted ...").
    assistant: the agent's own reply, if the event asked for one and the reply parsed.
    """
    kind: str                 # "setup" | "read" | "posted"
    user: str
    assistant: Optional[str] = None


@dataclass
class Agent:
    id: str                               # internal id, e.g. A01 (logs only, never shown)
    handle: str                           # public username, e.g. k7q2xa
    scores: Dict[str, int]
    initial_scores: Dict[str, int]
    kb: List[str] = field(default_factory=list)       # evidence ids, in order acquired
    memory: List[MemoryEvent] = field(default_factory=list)
    tweeted: List[str] = field(default_factory=list)  # evidence ids it has tweeted, in order
    posts_read: int = 0

    def add_to_kb(self, eid: str) -> bool:
        """Add an item. Returns True if the agent already had it (no duplicate added)."""
        if eid in self.kb:
            return True
        self.kb.append(eid)
        return False
