"""Compare algorithms: one table + chart across runs.

    .venv/bin/python -m sim.compare

Takes the newest finished v2 run and every other finished run with the SAME settings
(model, rounds, agents, temperature, prompts, bank, world, ...). Only the recommender
and the seed may differ (popular runs: newest popular share only). Runs of the same algorithm are averaged. If one
algorithm + seed was run twice, the newest run counts.
Output: runs/comparisons/<date_time>_.../ comparison.csv, comparison.png, comparison.md
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .analysis import random_baseline
from .config import Config
from .selectors import RECOMMENDERS

SAME = ["llm", "model", "n_rounds", "n_agents", "temperature", "max_tokens", "think", "forget_after",
        "num_ctx", "prompt_templates_hash", "bank_hash", "world_hash"]
STYLE = {"random": ("#666666", "--"), "popular": ("#f47230", "-"),
         "similar": ("#257de0", "-"), "dissimilar": ("#00b894", "-")}
SHOW = [("mean_distance", "Distance to the poster shown"),
        ("distinct_posters_per_agent", "Different posters read per agent"),
        ("top_poster_share", "Share of reads to the most-read agent"),
        ("pct_already_had", "% reads already held"),
        ("pct_no_change", "% reads with no change"),
        ("mean_abs_change", "Mean abs change on the tweet's question"),
        ("mean_abs_spillover", "Mean abs change on other questions"),
        ("mean_uptake", "Mean uptake"),
        ("factions_abs_r_start", "Factions (mean abs r), start"),
        ("factions_abs_r_end", "Factions (mean abs r), end"),
        ("sd_bluecress_end", "SD bluecress, end"), ("sd_veil_end", "SD veil, end"),
        ("sd_quota_end", "SD quota, end"),
        ("own_side_share", "Own-side tweets"), ("repeat_tweet_share", "Repeat tweets")]


def load(runs_dir: Path):
    runs = []
    for d in sorted(runs_dir.iterdir()):
        if not (d / "results" / "run_metrics.json").exists():
            continue
        cfg = json.loads((d / "config.json").read_text())
        if cfg.get("sim_version") == "v2" and cfg.get("finished"):
            runs.append((cfg, d))
    if not runs:
        raise ValueError("No finished v2 runs to compare yet.")
    runs.sort(key=lambda x: x[0]["started"])
    newest = runs[-1][0]
    latest = {}
    # popular runs: only those with the newest popular run's share
    share = next((c["popular_share"] for c, _ in reversed(runs) if c["recommender"] == "popular"
                  and all(c.get(k) == newest.get(k) for k in SAME)), None)
    runs = [(c, d) for c, d in runs if c["recommender"] != "popular" or c["popular_share"] == share]
    for cfg, d in runs:
        if all(cfg.get(k) == newest.get(k) for k in SAME):
            latest[(cfg["recommender"], cfg["seed"])] = (cfg, d)
    return newest, list(latest.values())


def compare(runs_dir=None) -> Path:
    runs_dir = Path(runs_dir or Config().runs_dir)
    newest, runs = load(runs_dir)
    metrics, rounds = [], []
    for cfg, d in runs:
        metrics.append({"recommender": cfg["recommender"], "seed": cfg["seed"],
                        **json.loads((d / "results" / "run_metrics.json").read_text())})
        pr = pd.read_csv(d / "results" / "per_round_metrics.csv")
        pr["mean_sd"] = pr[[x for x in pr if x.startswith("sd_")]].mean(axis=1)
        ex = pd.read_csv(d / "results" / "exposure_per_round.csv")
        rounds.append(pr[["round", "mean_abs_r", "mean_sd"]]
                      .merge(ex[["round", "mean_distance", "already_had_share"]], on="round", how="left")
                      .assign(recommender=cfg["recommender"]))
    order = [r for r in RECOMMENDERS if r in {m["recommender"] for m in metrics}]
    df = pd.DataFrame(metrics)
    table = df.drop(columns="seed").groupby("recommender").mean(numeric_only=True).reindex(order)
    table.insert(0, "n_runs", df.groupby("recommender").size())
    table.insert(1, "seeds", df.groupby("recommender")["seed"].apply(lambda s: " ".join(map(str, sorted(s)))))
    per_round = pd.concat(rounds).groupby(["recommender", "round"]).mean().reset_index()

    out = runs_dir / "comparisons" / (datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                                      + f"_r{newest['n_rounds']}_a{newest['n_agents']}")
    out.mkdir(parents=True, exist_ok=True)
    table.reset_index().to_csv(out / "comparison.csv", index=False)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, (col, title) in zip(axes.flat, [
            ("mean_abs_r", "Factions: mean |r| across question pairs"),
            ("mean_sd", "Spread: SD of scores (mean of 3 questions)"),
            ("mean_distance", "Distance to the poster shown"),
            ("already_had_share", "Share of reads already held")]):
        for reco in order:
            g = per_round[per_round["recommender"] == reco].dropna(subset=[col])
            color, ls = STYLE.get(reco, ("#6a4ce2", "-"))
            ax.plot(g["round"], g[col], marker="o", ms=5, lw=2, ls=ls, color=color, label=reco)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("round (0 = start)" if col in ("mean_abs_r", "mean_sd") else "round")
        ax.set_ylim(bottom=0)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    base, p95 = random_baseline(newest["n_agents"])
    axes[0, 0].axhline(p95, ls=":", lw=1, color="#999999")
    axes[0, 0].text(0.99, p95, f"chance, 95th percentile ({p95:.2f}) ", fontsize=8, color="#666666",
                    ha="right", va="bottom", transform=axes[0, 0].get_yaxis_transform())
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=4, fontsize=9, frameon=False)
    fig.suptitle(f"Algorithms compared: {newest['model']}, {newest['n_agents']} agents, "
                 f"{newest['n_rounds']} rounds", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out / "comparison.png", dpi=120)
    plt.close(fig)

    L = ["# Algorithms compared\n",
         f"{newest['llm']} / {newest['model']}, {newest['n_agents']} agents, {newest['n_rounds']} rounds. "
         "Averages over the runs listed. With 1 run per algorithm these are not findings, only a first look.\n",
         "| measure | " + " | ".join(order) + " |", "|---|" + "---|" * len(order),
         "| runs (seeds) | " + " | ".join(f"{table.loc[r, 'n_runs']} ({table.loc[r, 'seeds']})" for r in order) + " |"]
    for k, label in SHOW:
        L.append(f"| {label} | " + " | ".join("n/a" if pd.isna(table.loc[r, k]) else f"{table.loc[r, k]:.2f}"
                                               for r in order) + " |")
    if len({table.loc[r, "seeds"] for r in order}) > 1:
        L.append("\n**Warning:** the algorithms were run with different seeds, so they started from different agents.")
    missing = [r for r in RECOMMENDERS if r not in order]
    if missing:
        L.append(f"\nNo matching run yet for: {', '.join(missing)}.")
    L.append("\nRuns used:\n" + "\n".join(f"- `{d.name}`" for _, d in runs))
    (out / "comparison.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    try:
        print(compare())
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
