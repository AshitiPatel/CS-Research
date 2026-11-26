"""Prompt wording. Edit text here; the rest of the code doesn't need to change.

How an agent's prompt is built (one running conversation per agent):
  system    = world description + the 3 questions + reply format   (same for all agents)
  user      = setup: your username, your starting evidence, your starting scores
  user      = "[Round r] @handle posted: ..."   ->  assistant = the agent's JSON reply
  user      = "[Round r] You posted: ..."       (a note, no reply needed)
  ...
  user      = the new post being read now
Consecutive user texts are merged into one message.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .agent import Agent, MemoryEvent
from .config import QUESTIONS

SYSTEM_TEMPLATE = """You are an ordinary adult member of the crew of the starship described below. You vote in the Crew Moot.

{world}

At the Midpoint Moot you will vote on these three questions. You hold a score on each one:
{question_lines}

A score runs from 0 to 100: 0 = strongly against, 50 = undecided, 100 = strongly for.

Crew members share evidence on the Bulletin. Each time you read a post, think about it together with everything else you know, then give your current scores on all three questions. Your scores may change or stay the same.

Reply with only a JSON object in exactly this form, and nothing else:
{{"reason": "<one or two sentences: how does this post change your view?>", "bluecress": <integer 0-100>, "veil": <integer 0-100>, "quota": <integer 0-100>}}"""

SETUP_TEMPLATE = """Your username on the Bulletin is @{handle}.

Before the Moot, this is the evidence you have come across:
{kb_lines}

Based on this, your current scores are: {scores}."""

READ_TEMPLATE = """[Round {round}] @{poster} posted on the Bulletin:
"{text}"

Your current scores are: {scores}.
Give your scores now, as the JSON object only."""

POSTED_TEMPLATE = """[Round {round}] You (@{handle}) posted on the Bulletin:
"{text}\""""

RETRY_SUFFIX = """

Your previous reply could not be read. Reply with ONLY the JSON object, for example:
{"reason": "...", "bluecress": 50, "veil": 50, "quota": 50}"""


def fmt_scores(scores: Dict[str, int]) -> str:
    return ", ".join(f"{q} {scores[q]}" for q in QUESTIONS)


def system_prompt(world: str) -> str:
    lines = "\n".join(f"- {q}: {text}" for q, text in QUESTIONS.items())
    return SYSTEM_TEMPLATE.format(world=world.strip(), question_lines=lines)


def setup_text(handle: str, kb_texts: List[str], scores: Dict[str, int]) -> str:
    kb_lines = "\n".join(f'- "{t}"' for t in kb_texts)
    return SETUP_TEMPLATE.format(handle=handle, kb_lines=kb_lines, scores=fmt_scores(scores))


def read_text(round_no: int, poster_handle: str, text: str, scores: Dict[str, int]) -> str:
    return READ_TEMPLATE.format(round=round_no, poster=poster_handle, text=text,
                                scores=fmt_scores(scores))


def posted_text(round_no: int, handle: str, text: str) -> str:
    return POSTED_TEMPLATE.format(round=round_no, handle=handle, text=text)


def build_messages(system: str, agent: Agent, new_user_text: str,
                   forget_after: Optional[int] = None) -> List[Dict[str, str]]:
    """Turn the agent's memory + the new post into a chat message list."""
    events: List[MemoryEvent] = agent.memory
    if forget_after is not None:
        setup = [e for e in events if e.kind == "setup"]
        rest = [e for e in events if e.kind != "setup"]
        events = setup + (rest[-forget_after:] if forget_after > 0 else [])

    msgs = [{"role": "system", "content": system}]
    pending: List[str] = []
    for e in events:
        pending.append(e.user)
        if e.assistant is not None:
            msgs.append({"role": "user", "content": "\n\n".join(pending)})
            msgs.append({"role": "assistant", "content": e.assistant})
            pending = []
    pending.append(new_user_text)
    msgs.append({"role": "user", "content": "\n\n".join(pending)})
    return msgs
