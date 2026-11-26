"""Run the simulation.

Easiest: run with no options and it asks you for the numbers:
    .venv/bin/python run.py

Or give everything on one line (no questions asked):
    .venv/bin/python run.py --llm ollama --rounds 10 --agents 10 --tweets 3 --views 2
    .venv/bin/python run.py --llm ollama --rounds 15 --repeats 3   # seeds 42, 43, 44
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace

from sim.analysis import analyze
from sim.config import Config
from sim.index import update_index
from sim.simulation import Simulation

MAX_AGENTS = 12  # quota has 12 starting items (DECISIONS: agent limit)


def ask_int(label: str, default: int, lo: int, hi: int) -> int:
    while True:
        s = input(f"  {label} [{lo}-{hi}, Enter = {default}]: ").strip()
        if s == "":
            return default
        if s.isdigit() and lo <= int(s) <= hi:
            return int(s)
        print(f"    Please type a whole number from {lo} to {hi}.")


def ask_choice(label: str, default: str, options) -> str:
    while True:
        s = input(f"  {label} [{'/'.join(options)}, Enter = {default}]: ").strip().lower()
        if s == "":
            return default
        if s in options:
            return s
        print(f"    Please type one of: {', '.join(options)}.")


def interactive(d: Config) -> Config:
    print("Simulation settings (press Enter to keep the value in brackets)\n")
    llm = ask_choice("Model: mock = fake test model, ollama = local Qwen3, hf = Hugging Face",
                     "ollama", ["mock", "ollama", "hf"])
    rounds = ask_int("Number of rounds", d.n_rounds, 1, 1000)
    agents = ask_int("Number of agents", d.n_agents, 2, MAX_AGENTS)
    tweets = ask_int("Tweets per round (each by a different agent)", min(d.n_posters, agents), 1, agents)
    views = ask_int("Views per tweet (random agents, not the poster)",
                    min(d.readers_per_post, agents - 1), 1, agents - 1)
    seed = ask_int("Random seed (same seed = same run)", d.seed, 0, 10**9)
    calls = rounds * tweets * views
    print(f"\n  → about {calls} LLM calls"
          + (f" (~{calls * 13 // 60} min with Ollama)" if llm == "ollama" else "") + "\n")
    return replace(d, llm=llm, n_rounds=rounds, n_agents=agents, n_posters=tweets,
                   readers_per_post=views, seed=seed)


def main():
    d = Config()
    p = argparse.ArgumentParser(description="Round-based LLM agent simulation. "
                                "Run with no options to be asked for the settings.")
    p.add_argument("--llm", choices=["mock", "ollama", "hf"], default=d.llm)
    p.add_argument("--model", default=d.model, help="model name (default depends on --llm)")
    p.add_argument("--rounds", type=int, default=d.n_rounds)
    p.add_argument("--agents", type=int, default=d.n_agents)
    p.add_argument("--tweets", type=int, default=d.n_posters, help="tweets per round")
    p.add_argument("--views", type=int, default=d.readers_per_post, help="views per tweet")
    p.add_argument("--seed", type=int, default=d.seed)
    p.add_argument("--repeats", type=int, default=1, help="run seeds seed, seed+1, ...")
    p.add_argument("--temperature", type=float, default=d.temperature)
    p.add_argument("--max-tokens", type=int, default=d.max_tokens)
    p.add_argument("--forget-after", type=int, default=None,
                   help="keep only the last N memory events (default: remember everything)")
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--quiet", action="store_true", help="no live feed")
    a = p.parse_args()

    if len(sys.argv) == 1:          # no options given -> ask
        base = interactive(d)
        repeats = 1
    else:
        base = replace(d, llm=a.llm, model=a.model, n_agents=a.agents, n_posters=a.tweets,
                       readers_per_post=a.views, n_rounds=a.rounds, seed=a.seed,
                       temperature=a.temperature, max_tokens=a.max_tokens,
                       forget_after=a.forget_after, use_cache=not a.no_cache)
        repeats = a.repeats

    for i in range(repeats):
        cfg = replace(base, seed=base.seed + i)
        try:
            sim = Simulation(cfg, quiet=a.quiet)
            run_dir = sim.run()
        except (RuntimeError, ValueError) as e:
            print(f"\nERROR: {e}", file=sys.stderr)
            sys.exit(1)
        summary = analyze(run_dir)
        index = update_index(cfg.runs_dir)
        print(f"\nDone. Outputs in: {run_dir}\nSummary: {summary}\nAll runs table: {index}")


if __name__ == "__main__":
    main()
