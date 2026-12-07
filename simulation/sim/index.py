"""Master table of all runs: runs/index.csv (one row per run folder).

Rebuilt from scratch by scanning every folder in runs/, so it always matches what's
on disk (delete a folder -> its row disappears next time). Runs automatically after
each run. To rebuild by hand:
    .venv/bin/python -m sim.index
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import Config
from .versions import fingerprint


def _read(path: Path):
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def run_row(run: Path) -> dict:
    cfg = json.loads((run / "config.json").read_text())
    row = {
        "run_id": run.name,
        "started": cfg.get("started", ""),
        "finished": cfg.get("finished", ""),
        "duration_min": (round(cfg["duration_s"] / 60, 1)
                         if cfg.get("duration_s") is not None else None),
        "llm": cfg.get("llm"), "model": cfg.get("model"),
        "temperature": cfg.get("temperature"), "seed": cfg.get("seed"),
        "sim_version": cfg.get("sim_version", "v1"), "recommender": cfg.get("recommender", ""),
        "popular_share": cfg.get("popular_share") if cfg.get("recommender") == "popular" else None,
        "rounds": cfg.get("n_rounds"), "agents": cfg.get("n_agents"),
        "tweets_per_round": cfg.get("n_posters"), "views_per_tweet": cfg.get("readers_per_post"),
        "reader_rule": ("each agent once, 1 recommended tweet" if cfg.get("sim_version") == "v2" else
                        "old: max 1 read/round, posters don't read" if "max_posts_per_reader" in cfg
                        else "random, anyone except poster"),
        "forget_after": cfg.get("forget_after"),
        # system_prompt.txt exists for every run, so this also tells old runs apart
        "system_prompt_hash": (fingerprint((run / "system_prompt.txt").read_text(encoding="utf-8"))
                               if (run / "system_prompt.txt").exists() else None),
        "prompt_templates_hash": cfg.get("prompt_templates_hash", "not recorded (older run)"),
        "bank_hash": cfg.get("bank_hash", "not recorded (older run)"),
        "world_hash": cfg.get("world_hash", "not recorded (older run)"),
        "code_hash": cfg.get("code_hash", "not recorded (older run)"),
        "ollama_version": cfg.get("ollama_version", ""),
        "complete": (run / "summary.md").exists(),
    }
    v = _read(run / "results" / "views_with_measures.csv")
    if v is not None and len(v):
        row.update({
            "n_views": len(v),
            "pct_no_change": round(100 * (v["change_q"] == 0).mean(), 1),
            "mean_abs_change": round(v["abs_change_q"].mean(), 2),
            "mean_abs_spillover": round(v["spill_abs"].mean(), 2),
            "mean_uptake": round(v["uptake"].mean(), 3) if v["uptake"].notna().any() else None,
            "parse_failures": int((v["parse_ok"] == 0).sum()),
        })
    pr = _read(run / "results" / "per_round_metrics.csv")
    if pr is not None and len(pr):
        row["factions_abs_r_start"] = round(pr["mean_abs_r"].iloc[0], 3)
        row["factions_abs_r_end"] = round(pr["mean_abs_r"].iloc[-1], 3)
        for q in ("bluecress", "veil", "quota"):
            if f"sd_{q}" in pr:
                row[f"sd_{q}_start"] = round(pr[f"sd_{q}"].iloc[0], 1)
                row[f"sd_{q}_end"] = round(pr[f"sd_{q}"].iloc[-1], 1)
    t = _read(run / "results" / "trust_test.csv")
    if t is not None:
        names = {"r(uptake, same-topic distance)": "trust_r_uptake_same_topic",
                 "r(uptake, other-topic distance)": "trust_r_uptake_other_topic"}
        for _, r in t.iterrows():
            if r["measure"] in names:
                row[names[r["measure"]]] = None if pd.isna(r["value"]) else round(r["value"], 3)
    m = run / "results" / "run_metrics.json"      # v2 runs only
    if m.exists():
        for k, val in json.loads(m.read_text()).items():
            row.setdefault(k, val)
    return row


def update_index(runs_dir=None) -> Path:
    runs_dir = Path(runs_dir or Config().runs_dir)
    rows = [run_row(d) for d in sorted(runs_dir.iterdir())
            if d.is_dir() and (d / "config.json").exists()]
    out = runs_dir / "index.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    return out


if __name__ == "__main__":
    print(update_index())
