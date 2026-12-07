"""The round loop.

setup : each agent gets a handle + 1 untaken item per question; starting score on a
        question = implied_position of that item.
round : 1. every agent chooses a line from its KB (LLM) and tweets it into this round's pool
        2. one agent at a time, in random order: the recommender shows it ONE tweet from
           the pool -> its LLM returns all 3 scores -> the exact line joins its KB.
"""
from __future__ import annotations

import hashlib
import json
import random
import string
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from . import prompts, selectors, versions
from .agent import Agent, MemoryEvent
from .bank import EvidenceBank
from .config import QUESTIONS, Config
from .llm import LLMClient, parse_choice, parse_reply
from .logger import RunLogger, c, BOLD

Q = list(QUESTIONS)


def side(score: int, direction: int) -> str:
    """Does an item with this direction agree with an agent holding this score?"""
    if direction == 0 or score == 50:
        return "neutral"
    return "own" if (score > 50) == (direction > 0) else "opposite"


def make_handles(n: int, length: int, rng: random.Random) -> List[str]:
    alphabet = string.ascii_lowercase + string.digits
    out: List[str] = []   # a list, not a set: set order changes between Python runs
    while len(out) < n:
        h = "".join(rng.choice(alphabet) for _ in range(length))
        if h not in out:
            out.append(h)
    return out


class Simulation:
    def __init__(self, cfg: Config, run_dir: Path = None, quiet: bool = False):
        self.cfg = cfg
        # Separate random streams, so every algorithm with the same seed gets the same
        # agents and receiver order. The LLM uses none of them.
        self.rng = random.Random(cfg.seed)                            # setup
        self.rng_receivers = random.Random(f"{cfg.seed}-receivers")   # reading order
        self.rng_reco = random.Random(f"{cfg.seed}-recommender")      # recommender picks
        self.rng_list = random.Random(f"{cfg.seed}-list")             # KB list order shown
        self.rng_fallback = random.Random(f"{cfg.seed}-fallback")     # unreadable tweet choices
        self.bank = EvidenceBank(cfg.bank_path)
        self.world = Path(cfg.world_path).read_text(encoding="utf-8")
        self.system = prompts.system_prompt(self.world)
        self._check_config()          # before any folder is created
        self.llm = LLMClient(cfg)
        self.t_start = datetime.now()
        stamp = self.t_start.strftime("%Y-%m-%d_%H-%M-%S")
        model_short = cfg.model.split("/")[-1].replace(":", "-")   # qwen3:4b -> qwen3-4b
        name = (f"{stamp}_{model_short}_{cfg.recommender}_r{cfg.n_rounds}_a{cfg.n_agents}"
                f"_seed{cfg.seed}")
        self.run_dir = run_dir or Path(cfg.runs_dir) / name
        self.log = RunLogger(self.run_dir, quiet=quiet)
        self.call_no = 0
        self.agents = self._make_agents()
        # chosen in every run (same for a seed), used only by the "popular" recommender
        self.popular_id = random.Random(f"{cfg.seed}-popular").choice(self.agents).id
        self._save_config()

    # ------------------------------------------------------------ setup
    def _check_config(self):
        cfg = self.cfg
        max_agents = min(len(self.bank.ids_for(q)) for q in Q)
        if not 2 <= cfg.n_agents <= max_agents:
            raise ValueError(f"Number of agents must be 2–{max_agents} (each agent needs a unique "
                             f"starting item per question; the smallest question has {max_agents} items).")
        if cfg.recommender not in selectors.RECOMMENDERS:
            raise ValueError(f"Unknown recommender '{cfg.recommender}'. "
                             f"Choose from: {', '.join(selectors.RECOMMENDERS)}.")
        if not 0 <= cfg.popular_share <= 1:
            raise ValueError("Popular share must be between 0 and 1.")
        if cfg.n_rounds < 1:
            raise ValueError("Rounds must be at least 1.")

    def _make_agents(self) -> List[Agent]:
        handles = make_handles(self.cfg.n_agents, self.cfg.handle_len, self.rng)
        agents = []
        for i in range(self.cfg.n_agents):
            kb, scores = [], {}
            for q in Q:
                ev = self.bank.draw(q, self.rng)
                kb.append(ev.id)
                scores[q] = ev.implied_position
            self.rng.shuffle(kb)  # so the order doesn't reveal which item is which question
            a = Agent(id=f"A{i + 1:02d}", handle=handles[i], scores=dict(scores),
                      initial_scores=dict(scores), kb=kb)
            a.memory.append(MemoryEvent(
                kind="setup",
                user=prompts.setup_text(a.handle, [self.bank[e].text for e in kb], scores)))
            agents.append(a)
        return agents

    def _save_config(self):
        d = self.cfg.to_dict()
        d["run_dir"] = str(self.run_dir)
        d["popular_agent"] = self.popular_id if self.cfg.recommender == "popular" else None
        d["started"] = self.t_start.isoformat(timespec="seconds")
        d["finished"] = None          # filled in when the run ends
        d["duration_s"] = None
        d.update(versions.collect(self.cfg))
        self.config_record = d
        (self.run_dir / "config.json").write_text(json.dumps(d, indent=2))
        (self.run_dir / "system_prompt.txt").write_text(self.system, encoding="utf-8")
        (self.run_dir / "prompt_templates.txt").write_text(versions.prompt_templates_text(),
                                                          encoding="utf-8")
        with open(self.run_dir / "agents.csv", "w", encoding="utf-8") as f:
            f.write("agent_id,handle,initial_kb," + ",".join(f"initial_{q}" for q in Q) + "\n")
            for a in self.agents:
                f.write(f"{a.id},{a.handle},{' '.join(a.kb)},"
                        + ",".join(str(a.initial_scores[q]) for q in Q) + "\n")

    # ------------------------------------------------------------ logging helpers
    def _snapshot(self, r: int, when: str):
        for a in self.agents:
            self.log.row("snapshots", {"round": r, "when": when, "agent_id": a.id,
                                       "handle": a.handle, **a.scores, "kb_size": len(a.kb)})
            self.log.kb_snapshot({"round": r, "when": when, "agent_id": a.id, "kb": list(a.kb)})

    # ------------------------------------------------------------ LLM calls
    def _llm_seed(self, r: int, kind: str, agent_id: str, attempt: int) -> int:
        """Depends only on the run seed and what the call is for, so a retry in one place
        doesn't change the seeds of later calls."""
        key = f"{self.cfg.seed}-{r}-{kind}-{agent_id}-{attempt}"
        return int(hashlib.sha256(key.encode()).hexdigest()[:7], 16)

    def _ask(self, agent: Agent, r: int, kind: str, post_id: str, user_text: str,
             suffix: str, retry_suffix: str, parse, hint: dict) -> dict:
        """Call the LLM (with retries). kind is "tweet" or "update"; parse(raw) returns
        (value or None, reason, error). `suffix` (reply format) isn't kept in memory."""
        call_ids, raw = [], ""
        for attempt in range(1, self.cfg.max_retries + 2):
            text = user_text + suffix + (retry_suffix if attempt > 1 else "")
            msgs = prompts.build_messages(self.system, agent, text, self.cfg.forget_after)
            self.call_no += 1
            call_id = f"C{self.call_no:05d}"
            seed = self._llm_seed(r, kind, agent.id, attempt)
            err = ""
            try:
                raw, hit, secs = self.llm.chat(msgs, seed, hint)
                value, reason, err = parse(raw)
            except Exception as e:  # network / server problems
                if type(e).__name__ == "ConnectionError":
                    where = self.cfg.ollama_url if self.cfg.llm == "ollama" else "Hugging Face"
                    raise RuntimeError(f"Can't connect to {where}. "
                                       + ("Is the Ollama app running?" if self.cfg.llm == "ollama"
                                          else "Check your internet connection.")) from e
                raw, hit, secs, value, reason, err = "", False, 0.0, None, "", f"call failed: {e}"
            call_ids.append(call_id)
            ptok = self.llm.last_prompt_tokens
            if ptok and self.cfg.llm == "ollama" and ptok >= self.cfg.num_ctx - self.cfg.max_tokens:
                self.log.say(c(f"   WARNING: prompt is {ptok} tokens, at the num_ctx limit "
                               f"({self.cfg.num_ctx}); the start of memory may be cut. Raise num_ctx.", "31"))
            self.log.llm_call({"prompt_tokens": ptok, "call_id": call_id, "kind": kind, "round": r,
                               "post_id": post_id, "agent_id": agent.id, "attempt": attempt,
                               "model": self.cfg.model, "seed": seed, "messages": msgs,
                               "raw": raw, "parsed": value, "reason": reason,
                               "ok": value is not None, "error": err,
                               "cache_hit": hit, "seconds": round(secs, 3)})
            if value is not None:
                return {"ok": True, "value": value, "reason": reason, "attempts": attempt,
                        "call_ids": call_ids}
        return {"ok": False, "value": None, "reason": "", "attempts": attempt, "call_ids": call_ids}

    # ------------------------------------------------------------ step 1: one agent tweets
    def _tweet(self, a: Agent, r: int, post_id: str) -> selectors.Tweet:
        options = list(a.kb)
        self.rng_list.shuffle(options)       # models favour the first option
        n = len(options)
        res = self._ask(a, r, "tweet", post_id,
                        prompts.tweet_text(r, [self.bank[e].text for e in options]),
                        "", prompts.TWEET_RETRY_SUFFIX,
                        lambda raw: parse_choice(raw, n), {"n_options": n})
        position = res["value"]
        ev = self.bank[options[position - 1] if res["ok"] else self.rng_fallback.choice(options)]
        sides = [side(a.scores[self.bank[e].decision], self.bank[e].direction) for e in options]
        signed = [x for x in sides if x != "neutral"]
        self.log.row("posts", {
            "round": r, "post_id": post_id, "poster_id": a.id, "poster_handle": a.handle,
            "evidence_id": ev.id, "question": ev.decision, "direction": ev.direction,
            "implied_position": ev.implied_position,
            **{f"poster_{q}": a.scores[q] for q in Q},
            "kb_options": " ".join(options), "n_options": n,
            "list_position": position if res["ok"] else "",   # blank = random fallback
            "tweeted_before": int(ev.id in a.tweeted),
            "side": side(a.scores[ev.decision], ev.direction),
            "kb_own_side_share": round(signed.count("own") / len(signed), 3) if signed else "",
            "parse_ok": int(res["ok"]), "n_attempts": res["attempts"],
            "llm_call_ids": " ".join(res["call_ids"]), "reason": res["reason"], "text": ev.text})
        self.log.post(post_id, a, ev, position, n, res["ok"], res["reason"])
        a.tweeted.append(ev.id)
        a.memory.append(MemoryEvent(kind="posted", user=prompts.posted_text(r, a.handle, ev.text)))
        return selectors.Tweet(post_id, a, ev)

    # ------------------------------------------------------------ step 2: one agent reads
    def _read(self, reader: Agent, r: int, view_order: int, pool: List[selectors.Tweet]):
        cfg = self.cfg
        pick = selectors.recommend(cfg.recommender, reader, pool, self.rng_reco,
                                   self.popular_id, cfg.popular_share)
        ch = pick.chosen
        p, ev, post_id = ch.tweet.poster, ch.tweet.ev, ch.tweet.post_id
        self.log.recommendation({
            "round": r, "view_order": view_order, "reader_id": reader.id, "picked": post_id,
            "candidates": [{"post_id": x.tweet.post_id, "poster_id": x.tweet.poster.id,
                            "distance": round(x.distance, 3), "distance_rank": x.distance_rank,
                            "prob": round(x.prob, 4)} for x in pick.candidates]})
        self.log.shown(reader, pick)

        before = dict(reader.scores)
        user_text = prompts.read_text(r, p.handle, ev.text, reader.scores)
        res = self._ask(reader, r, "update", post_id, user_text, prompts.SCORE_FORMAT,
                        prompts.RETRY_SUFFIX, parse_reply, {"scores": before, "evidence": ev})
        if res["ok"]:
            reader.scores = dict(res["value"])
        # reply kept in memory with the reason first, as asked
        clean = json.dumps({"reason": res["reason"], **res["value"]}) if res["ok"] else None
        reader.memory.append(MemoryEvent(kind="read", user=user_text, assistant=clean))
        already_had = reader.add_to_kb(ev.id)
        reader.posts_read += 1
        self.log.row("views", {
            "round": r, "post_id": post_id, "view_order": view_order,
            "poster_id": p.id, "poster_handle": p.handle,
            "reader_id": reader.id, "reader_handle": reader.handle,
            "evidence_id": ev.id, "question": ev.decision,
            "direction": ev.direction, "implied_position": ev.implied_position,
            "already_had": int(already_had),
            "recommender": cfg.recommender, "distance": round(ch.distance, 3),
            "distance_rank": ch.distance_rank, "n_candidates": len(pick.candidates),
            "pick_prob": round(ch.prob, 4),
            "poster_is_popular": int(cfg.recommender == "popular" and p.id == self.popular_id),
            **{f"reader_{q}_before": before[q] for q in Q},
            **{f"reader_{q}_after": reader.scores[q] for q in Q},
            # poster's scores at the moment of the view (it may have read earlier this round)
            **{f"poster_{q}": p.scores[q] for q in Q},
            "parse_ok": int(res["ok"]), "n_attempts": res["attempts"],
            "llm_call_ids": " ".join(res["call_ids"]), "reason": res["reason"]})
        self.log.view(reader, before, reader.scores, ev.decision, res["ok"],
                      res["attempts"], res["reason"], already_had)

    # ------------------------------------------------------------ main loop
    def run(self):
        cfg, log = self.cfg, self.log
        log.say(c(f"Run folder: {self.run_dir}", BOLD))
        log.say(f"LLM: {cfg.llm} / {cfg.model}   recommender {cfg.recommender}   seed {cfg.seed}   "
                f"agents {cfg.n_agents}   rounds {cfg.n_rounds}")
        if cfg.recommender == "popular":
            log.say(f"Popular agent: {self.popular_id}, {cfg.popular_share:.0%} of picks")
        start = {a.id: dict(a.scores) for a in self.agents}
        log.score_table(self.agents, start, "Starting scores (= implied_position of starting items)",
                        show_change=False)

        post_no = 0
        for r in range(1, cfg.n_rounds + 1):
            log.round_header(r, cfg.n_rounds)
            self._snapshot(r, "start")
            round_start = {a.id: dict(a.scores) for a in self.agents}

            log.phase("1. everyone tweets (nobody sees these yet)")
            pool = []
            for a in self.agents:
                post_no += 1
                pool.append(self._tweet(a, r, f"P{post_no:03d}"))

            log.phase("2. each agent is shown one tweet")
            order = self.rng_receivers.sample(self.agents, len(self.agents))
            for view_order, reader in enumerate(order, start=1):
                self._read(reader, r, view_order, pool)

            self._snapshot(r, "end")
            log.score_table(self.agents, round_start, f"End of round {r}")

        # final memory dump: the full conversation each agent would send next
        with open(self.run_dir / "agent_memories.jsonl", "w", encoding="utf-8") as f:
            for a in self.agents:
                f.write(json.dumps({"agent_id": a.id, "handle": a.handle,
                                    "memory": [e.__dict__ for e in a.memory]},
                                   ensure_ascii=False) + "\n")
        log.close()
        end = datetime.now()
        self.config_record["finished"] = end.isoformat(timespec="seconds")
        self.config_record["duration_s"] = round((end - self.t_start).total_seconds(), 1)
        (self.run_dir / "config.json").write_text(json.dumps(self.config_record, indent=2))
        return self.run_dir
