"""The round loop.

setup : each agent gets a handle + 1 untaken item per question; starting score on a
        question = implied_position of that item.
round : posters post an exact line from their KB -> each post goes to readers ->
        each reader's LLM returns all 3 scores -> the exact line joins the reader's KB.
"""
from __future__ import annotations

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
from .llm import LLMClient, parse_reply
from .logger import RunLogger, c, BOLD

Q = list(QUESTIONS)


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
        self.rng = random.Random(cfg.seed)  # drives ALL structural choices (not the LLM)
        self.bank = EvidenceBank(cfg.bank_path)
        self.world = Path(cfg.world_path).read_text(encoding="utf-8")
        self.system = prompts.system_prompt(self.world)
        self._check_config()          # before any folder is created
        self.llm = LLMClient(cfg)
        self.t_start = datetime.now()
        stamp = self.t_start.strftime("%Y-%m-%d_%H-%M-%S")
        model_short = cfg.model.split("/")[-1].replace(":", "-")   # qwen3:4b -> qwen3-4b
        name = (f"{stamp}_{model_short}_r{cfg.n_rounds}_a{cfg.n_agents}"
                f"_t{cfg.n_posters}_v{cfg.readers_per_post}_seed{cfg.seed}")
        self.run_dir = run_dir or Path(cfg.runs_dir) / name
        self.log = RunLogger(self.run_dir, quiet=quiet)
        self.call_no = 0
        self.agents = self._make_agents()
        self._save_config()

    # ------------------------------------------------------------ setup
    def _check_config(self):
        cfg = self.cfg
        max_agents = min(len(self.bank.ids_for(q)) for q in Q)
        if not 2 <= cfg.n_agents <= max_agents:
            raise ValueError(f"Number of agents must be 2–{max_agents} (each agent needs a unique "
                             f"starting item per question; the smallest question has {max_agents} items).")
        if not 1 <= cfg.n_posters <= cfg.n_agents:
            raise ValueError(f"Tweets per round must be 1–{cfg.n_agents} (one tweet per agent per round).")
        if not 1 <= cfg.readers_per_post <= cfg.n_agents - 1:
            raise ValueError(f"Views per tweet must be 1–{cfg.n_agents - 1} (anyone except the poster).")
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

    # ------------------------------------------------------------ one LLM update
    def _ask(self, reader: Agent, r: int, post_id: str, user_text: str, ev) -> dict:
        """Call the LLM (with retries). Returns dict with scores/ok/attempts/raw/reason."""
        call_ids, raw = [], ""
        for attempt in range(1, self.cfg.max_retries + 2):
            text = user_text + (prompts.RETRY_SUFFIX if attempt > 1 else "")
            msgs = prompts.build_messages(self.system, reader, text, self.cfg.forget_after)
            self.call_no += 1
            call_id = f"C{self.call_no:05d}"
            seed = self.cfg.seed * 100_000 + self.call_no
            err = ""
            try:
                raw, hit, secs = self.llm.chat(msgs, seed, {"scores": reader.scores, "evidence": ev})
                scores, reason, err = parse_reply(raw)
            except Exception as e:  # network / server problems
                if type(e).__name__ == "ConnectionError":
                    where = self.cfg.ollama_url if self.cfg.llm == "ollama" else "Hugging Face"
                    raise RuntimeError(f"Can't connect to {where}. "
                                       + ("Is the Ollama app running?" if self.cfg.llm == "ollama"
                                          else "Check your internet connection.")) from e
                raw, hit, secs, scores, reason, err = "", False, 0.0, None, "", f"call failed: {e}"
            call_ids.append(call_id)
            ptok = self.llm.last_prompt_tokens
            if ptok and self.cfg.llm == "ollama" and ptok >= self.cfg.num_ctx - self.cfg.max_tokens:
                self.log.say(c(f"   WARNING: prompt is {ptok} tokens, at the num_ctx limit "
                               f"({self.cfg.num_ctx}); the start of memory may be cut. Raise num_ctx.", "31"))
            self.log.llm_call({"prompt_tokens": ptok,"call_id": call_id, "round": r, "post_id": post_id,
                               "agent_id": reader.id, "attempt": attempt,
                               "model": self.cfg.model, "seed": seed, "messages": msgs,
                               "raw": raw, "parsed": scores, "reason": reason,
                               "ok": scores is not None, "error": err,
                               "cache_hit": hit, "seconds": round(secs, 3)})
            if scores is not None:
                return {"ok": True, "scores": scores, "reason": reason, "attempts": attempt,
                        "call_ids": call_ids, "clean": json.dumps({"reason": reason, **scores})}  # reason first, as asked
        return {"ok": False, "scores": dict(reader.scores), "reason": "", "attempts": attempt,
                "call_ids": call_ids, "clean": None, "error": err}

    # ------------------------------------------------------------ main loop
    def run(self):
        cfg, log = self.cfg, self.log
        pick_posters = selectors.POSTER_SELECTORS[cfg.poster_selector]
        pick_item = selectors.POST_CHOOSERS[cfg.post_chooser]
        pick_readers = selectors.READER_SELECTORS[cfg.reader_selector]

        log.say(c(f"Run folder: {self.run_dir}", BOLD))
        log.say(f"LLM: {cfg.llm} / {cfg.model}   seed {cfg.seed}   agents {cfg.n_agents}   "
                f"rounds {cfg.n_rounds}   posters {cfg.n_posters}   readers/post {cfg.readers_per_post}")
        start = {a.id: dict(a.scores) for a in self.agents}
        log.score_table(self.agents, start, "Starting scores (= implied_position of starting items)",
                        show_change=False)

        post_no = 0
        for r in range(1, cfg.n_rounds + 1):
            log.round_header(r, cfg.n_rounds)
            self._snapshot(r, "start")
            round_start = {a.id: dict(a.scores) for a in self.agents}

            posters = pick_posters(self.agents, cfg.n_posters, self.rng)

            # 1. posts + 2. readers (chosen before anyone updates)
            posts = []
            for p in posters:
                post_no += 1
                eid = pick_item(p, self.rng)
                post = {"post_id": f"P{post_no:03d}", "poster": p, "ev": self.bank[eid],
                        "poster_scores": dict(p.scores)}
                post["readers"] = pick_readers(p, self.agents, cfg.readers_per_post, self.rng)
                posts.append(post)
                ev = post["ev"]
                log.row("posts", {"round": r, "post_id": post["post_id"], "poster_id": p.id,
                                  "poster_handle": p.handle, "evidence_id": ev.id,
                                  "question": ev.decision, "direction": ev.direction,
                                  "implied_position": ev.implied_position,
                                  **{f"poster_{q}": p.scores[q] for q in Q}, "text": ev.text})
                p.memory.append(MemoryEvent(kind="posted",
                                            user=prompts.posted_text(r, p.handle, ev.text)))

            # 3. readers update, posts in random order
            self.rng.shuffle(posts)
            view_order = 0
            for post in posts:
                p, ev = post["poster"], post["ev"]
                log.post(post["post_id"], p, ev, post["readers"])
                for reader in post["readers"]:
                    view_order += 1
                    before = dict(reader.scores)
                    user_text = prompts.read_text(r, p.handle, ev.text, reader.scores)
                    res = self._ask(reader, r, post["post_id"], user_text, ev)
                    reader.scores = dict(res["scores"])
                    reader.memory.append(MemoryEvent(kind="read", user=user_text,
                                                     assistant=res["clean"]))
                    already_had = reader.add_to_kb(ev.id)
                    reader.posts_read += 1
                    log.row("views", {
                        "round": r, "post_id": post["post_id"], "view_order": view_order,
                        "poster_id": p.id, "poster_handle": p.handle,
                        "reader_id": reader.id, "reader_handle": reader.handle,
                        "evidence_id": ev.id, "question": ev.decision,
                        "direction": ev.direction, "implied_position": ev.implied_position,
                        "already_had": int(already_had),
                        **{f"reader_{q}_before": before[q] for q in Q},
                        **{f"reader_{q}_after": reader.scores[q] for q in Q},
                        # poster's scores at the moment of the view (a poster may itself
                        # have read and updated earlier in this round)
                        **{f"poster_{q}": p.scores[q] for q in Q},
                        "parse_ok": int(res["ok"]), "n_attempts": res["attempts"],
                        "llm_call_ids": " ".join(res["call_ids"]), "reason": res["reason"]})
                    log.view(reader, before, reader.scores, ev.decision, res["ok"],
                             res["attempts"], res["reason"], already_had)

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
