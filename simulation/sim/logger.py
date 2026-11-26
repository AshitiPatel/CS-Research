"""Writes run files row by row (so you can open them mid-run) and prints the live feed."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Dict, List

from .config import QUESTIONS

Q = list(QUESTIONS)

POST_COLS = (["round", "post_id", "poster_id", "poster_handle", "evidence_id", "question",
              "direction", "implied_position"]
             + [f"poster_{q}" for q in Q] + ["text"])
VIEW_COLS = (["round", "post_id", "view_order", "poster_id", "poster_handle",
              "reader_id", "reader_handle", "evidence_id", "question", "direction",
              "implied_position", "already_had"]
             + [f"reader_{q}_before" for q in Q] + [f"reader_{q}_after" for q in Q]
             + [f"poster_{q}" for q in Q]
             + ["parse_ok", "n_attempts", "llm_call_ids", "reason"])
SNAP_COLS = ["round", "when", "agent_id", "handle"] + Q + ["kb_size"]

# ANSI colours (work in the VS Code terminal and macOS Terminal)
USE_COLOR = sys.stdout.isatty()


def c(text, code):
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else str(text)


BOLD, DIM, RED, GREEN, YELLOW, CYAN, MAGENTA = "1", "2", "31", "32", "33", "36", "35"


class RunLogger:
    def __init__(self, run_dir: Path, quiet: bool = False):
        self.dir = run_dir
        self.quiet = quiet
        run_dir.mkdir(parents=True, exist_ok=True)
        self._files = {}
        self._writers = {}
        for name, cols in [("posts", POST_COLS), ("views", VIEW_COLS),
                           ("snapshots", SNAP_COLS)]:
            f = open(run_dir / f"{name}.csv", "w", newline="", encoding="utf-8")
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            self._files[name], self._writers[name] = f, w
        self._calls = open(run_dir / "llm_calls.jsonl", "w", encoding="utf-8")
        self._kb = open(run_dir / "kb_snapshots.jsonl", "w", encoding="utf-8")

    # ---------------- files
    def row(self, name: str, row: Dict):
        self._writers[name].writerow(row)
        self._files[name].flush()

    def llm_call(self, rec: Dict):
        self._calls.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._calls.flush()

    def kb_snapshot(self, rec: Dict):
        self._kb.write(json.dumps(rec) + "\n")
        self._kb.flush()

    def close(self):
        for f in self._files.values():
            f.close()
        self._calls.close()
        self._kb.close()

    # ---------------- live feed
    def say(self, text=""):
        if not self.quiet:
            print(text, flush=True)

    def round_header(self, r: int, n_rounds: int):
        self.say()
        self.say(c(f"══ Round {r}/{n_rounds} " + "═" * 50, BOLD))

    def post(self, post_id, poster, ev, readers):
        snippet = ev.text if len(ev.text) <= 110 else ev.text[:107] + "..."
        tag = {1: c("+1", GREEN), -1: c("-1", RED), 0: c(" 0", YELLOW)}[ev.direction]
        self.say(f"{c('[POST ' + post_id + ']', CYAN)} @{poster.handle} ({poster.id}) → "
                 f"{c(ev.id, BOLD)} [{ev.decision}, {tag}, implied {ev.implied_position}]")
        self.say(c(f'      "{snippet}"', DIM))
        self.say(c(f"      readers: " + ", ".join(f"@{a.handle}" for a in readers), DIM))

    def view(self, reader, before, after, ev_q, ok, attempts, reason, already_had):
        parts = []
        for q in Q:
            d = after[q] - before[q]
            s = f"{q} {before[q]}→{after[q]}" if d else f"{q} {before[q]}"
            if d:
                s += c(f" ({d:+d})", GREEN if d > 0 else RED)
            parts.append(c(s, BOLD) if q == ev_q else s)
        flag = "" if ok else c(f"  PARSE FAILED after {attempts} tries, kept old scores", RED)
        had = c("  (already had it)", MAGENTA) if already_had else ""
        retry = c(f"  [{attempts} tries]", YELLOW) if ok and attempts > 1 else ""
        self.say(f"   @{reader.handle} ({reader.id}) reads:  " + " | ".join(parts) + flag + had + retry)
        if ok and reason:
            r = reason if len(reason) <= 120 else reason[:117] + "..."
            self.say(c(f"        “{r}”", DIM))

    def score_table(self, agents, start_scores: Dict[str, Dict[str, int]], title: str,
                    show_change: bool = True):
        self.say(c(f"── {title} ", BOLD) + (c("(change since round start)", DIM) if show_change else ""))
        self.say(f"   {'agent':<5} {'handle':<8}" + "".join(f"{q:>16}" for q in Q) + f"{'KB':>5}")
        for a in agents:
            cells = ""
            for q in Q:
                d = a.scores[q] - start_scores[a.id][q]
                txt = f"{a.scores[q]:>3}" + (f" ({d:+d})" if d else "")
                pad = " " * (16 - len(txt))
                cells += pad + (c(txt, GREEN if d > 0 else RED) if d else txt)
            self.say(f"   {a.id:<5} @{a.handle:<7}{cells}{len(a.kb):>5}")
