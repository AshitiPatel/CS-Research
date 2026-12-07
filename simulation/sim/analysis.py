"""Analysis of one run folder: tables, charts, metrics and summary.md.

Runs automatically at the end of run.py. To re-run on an old run:
    .venv/bin/python -m sim.analysis runs/<run folder>
"""
from __future__ import annotations

import json
import math
import sys
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save PNGs without opening windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import QUESTIONS

Q = list(QUESTIONS)
COLORS = {"bluecress": "#2a9d8f", "veil": "#7b5cd6", "quota": "#e76f51"}


# ------------------------------------------------------------------ helpers
def mean_abs_r(df: pd.DataFrame) -> float:
    """Factionalization: mean |Pearson r| between agents' scores across question pairs."""
    rs = []
    for a, b in combinations(Q, 2):
        x, y = df[a].astype(float), df[b].astype(float)
        if x.std() == 0 or y.std() == 0:
            continue
        rs.append(abs(np.corrcoef(x, y)[0, 1]))
    return float(np.mean(rs)) if rs else float("nan")


def random_baseline(n_agents: int, sims: int = 5000, seed: int = 0):
    """mean |r| when n_agents have independent uniform random scores (no factions)."""
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(sims):
        m = rng.uniform(0, 100, size=(n_agents, len(Q)))
        c = np.corrcoef(m.T)
        vals.append(np.mean([abs(c[i, j]) for i, j in combinations(range(len(Q)), 2)]))
    return float(np.mean(vals)), float(np.percentile(vals, 95))


def safe_r(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def f(x, nd=2) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


# ------------------------------------------------------------------ main
def analyze(run_dir) -> Path:
    run = Path(run_dir)
    cfg = json.loads((run / "config.json").read_text())
    if cfg.get("sim_version") != "v2":
        raise ValueError(f"{run.name} is a v1 (pilot) run; its results folder is already complete. "
                         "To re-analyse it, use the code in git tag v1-pilot.")
    posts = pd.read_csv(run / "posts.csv")
    recs = pd.read_json(run / "recommendations.jsonl", lines=True)
    views = pd.read_csv(run / "views.csv")
    snaps = pd.read_csv(run / "snapshots.csv")
    agents = pd.read_csv(run / "agents.csv")
    calls = pd.read_json(run / "llm_calls.jsonl", lines=True) if (run / "llm_calls.jsonl").stat().st_size else pd.DataFrame()
    out = run / "results"
    plots = run / "plots"
    out.mkdir(exist_ok=True)
    plots.mkdir(exist_ok=True)
    n_agents = len(agents)

    # per-view derived columns
    if len(views):
        views["before_q"] = views.apply(lambda r: r[f"reader_{r['question']}_before"], axis=1)
        views["after_q"] = views.apply(lambda r: r[f"reader_{r['question']}_after"], axis=1)
        views["poster_q"] = views.apply(lambda r: r[f"poster_{r['question']}"], axis=1)
        views["change_q"] = views["after_q"] - views["before_q"]
        views["abs_change_q"] = views["change_q"].abs()
        views["gap"] = views["implied_position"] - views["before_q"]
        views["uptake"] = np.where(views["gap"].abs() >= 5, views["change_q"] / views["gap"].where(views["gap"] != 0), np.nan)
        views["same_dist"] = (views["before_q"] - views["poster_q"]).abs()

        def other(r, kind):
            qs = [q for q in Q if q != r["question"]] if kind == "other" else Q
            return math.sqrt(sum((r[f"reader_{q}_before"] - r[f"poster_{q}"]) ** 2 for q in qs))
        views["other_dist"] = views.apply(lambda r: other(r, "other"), axis=1)
        views["all_dist"] = views.apply(lambda r: other(r, "all"), axis=1)
        views["spill_abs"] = views.apply(
            lambda r: np.mean([abs(r[f"reader_{q}_after"] - r[f"reader_{q}_before"])
                               for q in Q if q != r["question"]]), axis=1)
        views["no_change_all"] = views.apply(
            lambda r: all(r[f"reader_{q}_after"] == r[f"reader_{q}_before"] for q in Q), axis=1)
        views.to_csv(out / "views_with_measures.csv", index=False)

    # 1. agent table ------------------------------------------------------
    final = snaps[snaps["when"] == "end"].sort_values("round").groupby("agent_id").last()
    rows = []
    for _, a in agents.iterrows():
        for q in Q:
            orig = int(a[f"initial_{q}"])
            fin = int(final.loc[a["agent_id"], q]) if a["agent_id"] in final.index else orig
            seen = int(((views["reader_id"] == a["agent_id"]) & (views["question"] == q)).sum()) if len(views) else 0
            rows.append({"agent_id": a["agent_id"], "handle": a["handle"], "question": q,
                         "original": orig, "final": fin, "change": fin - orig,
                         "posts_seen_on_question": seen})
    agent_table = pd.DataFrame(rows)
    agent_table.to_csv(out / "agent_table.csv", index=False)
    wide = agent_table.pivot(index=["agent_id", "handle"], columns="question",
                             values=["original", "final", "change", "posts_seen_on_question"])
    wide = wide.reindex(columns=[(m, q) for m in ["original", "final", "change", "posts_seen_on_question"] for q in Q])
    wide.columns = [f"{m}_{q}" for m, q in wide.columns]
    wide.reset_index().to_csv(out / "agent_table_wide.csv", index=False)

    # 2. per-agent charts -------------------------------------------------
    def trajectory(aid):
        a = agents[agents["agent_id"] == aid].iloc[0]
        pts = [{"x": 0, **{q: int(a[f"initial_{q}"]) for q in Q}, "label": "start", "q": None}]
        if len(views):
            for i, (_, v) in enumerate(views[views["reader_id"] == aid].iterrows(), start=1):
                pts.append({"x": i, **{q: v[f"reader_{q}_after"] for q in Q},
                            "label": f"R{v['round']} {v['evidence_id']}", "q": v["question"]})
        return pd.DataFrame(pts)

    def draw(ax, aid, handle, small=False):
        t = trajectory(aid)
        for q in Q:
            ax.plot(t["x"], t[q], marker="o", ms=3 if small else 5, lw=1.5, color=COLORS[q], label=q)
        for _, p in t.iloc[1:].iterrows():
            ax.annotate(p["label"], (p["x"], p[p["q"]]), fontsize=6 if small else 8,
                        xytext=(3, 4), textcoords="offset points", color=COLORS[p["q"]])
        ax.set_ylim(-2, 102)
        ax.set_xlim(-0.3, max(1, len(t) - 1) + 0.6)
        ax.set_xticks(range(len(t)))
        ax.set_title(f"{aid} @{handle}", fontsize=9 if small else 11)
        ax.grid(alpha=0.3)

    for _, a in agents.iterrows():
        fig, ax = plt.subplots(figsize=(6, 4))
        draw(ax, a["agent_id"], a["handle"])
        ax.set_xlabel("posts read (0 = start)")
        ax.set_ylabel("score (0 against – 100 for)")
        ax.legend(fontsize=8, loc="best")
        fig.tight_layout()
        fig.savefig(plots / f"agent_{a['agent_id']}.png", dpi=120)
        plt.close(fig)
    ncols = 5
    nrows = math.ceil(n_agents / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(3.3 * ncols, 2.8 * nrows), sharey=True, squeeze=False)
    for ax, (_, a) in zip(axes.flat, agents.iterrows()):
        draw(ax, a["agent_id"], a["handle"], small=True)
    for ax in list(axes.flat)[n_agents:]:
        ax.axis("off")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=3, fontsize=9)
    fig.suptitle("Scores after each post read (x = posts read, 0 = start)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(plots / "all_agents_grid.png", dpi=120)
    plt.close(fig)

    # 3a. factionalization + spread per round -----------------------------
    per_round = []
    states = [(0, snaps[(snaps["round"] == 1) & (snaps["when"] == "start")])]
    states += [(r, snaps[(snaps["round"] == r) & (snaps["when"] == "end")]) for r in sorted(snaps["round"].unique())]
    for r, s in states:
        row = {"round": r, "mean_abs_r": mean_abs_r(s)}
        for a, b in combinations(Q, 2):
            row[f"r_{a}_{b}"] = safe_r(s[a], s[b])
        for q in Q:
            row[f"sd_{q}"] = float(s[q].std(ddof=0))
            row[f"var_{q}"] = float(s[q].var(ddof=0))
            row[f"mean_{q}"] = float(s[q].mean())
        per_round.append(row)
    per_round = pd.DataFrame(per_round)
    per_round.to_csv(out / "per_round_metrics.csv", index=False)
    base_mean, base_p95 = random_baseline(n_agents)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.plot(per_round["round"], per_round["mean_abs_r"], marker="o", color="#333")
    ax1.axhline(base_mean, ls="--", color="grey", lw=1, label=f"random baseline mean ({base_mean:.2f})")
    ax1.axhline(base_p95, ls=":", color="grey", lw=1, label=f"random baseline 95th pct ({base_p95:.2f})")
    ax1.set_ylim(0, 1)
    ax1.set_title("Factionalization: mean |r| across question pairs")
    ax1.set_xlabel("round (0 = start)")
    ax1.legend(fontsize=8)
    for q in Q:
        ax2.plot(per_round["round"], per_round[f"sd_{q}"], marker="o", color=COLORS[q], label=q)
    ax2.set_title("Spread: SD of scores across agents")
    ax2.set_xlabel("round (0 = start)")
    ax2.legend(fontsize=8)
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(plots / "factions_and_spread.png", dpi=120)
    plt.close(fig)

    # 3b–3f. per-view measures --------------------------------------------
    S = {}
    if len(views):
        by_dir = views.groupby("direction").agg(
            n=("change_q", "size"), mean_change=("change_q", "mean"),
            mean_abs_change=("abs_change_q", "mean"), mean_uptake=("uptake", "mean"),
            mean_spillover_abs=("spill_abs", "mean")).reset_index()
        by_dir.to_csv(out / "update_by_direction.csv", index=False)

        items = views.groupby(["evidence_id", "question", "direction", "implied_position"]).agg(
            n_views=("change_q", "size"), mean_change=("change_q", "mean"),
            mean_abs_change=("abs_change_q", "mean")).reset_index().sort_values("mean_abs_change", ascending=False)
        items.to_csv(out / "items_ranked.csv", index=False)

        trust = {
            "r(|change|, same-topic distance)": safe_r(views["abs_change_q"], views["same_dist"]),
            "r(|change|, other-topic distance)": safe_r(views["abs_change_q"], views["other_dist"]),
            "r(|change|, all-topic distance)": safe_r(views["abs_change_q"], views["all_dist"]),
        }
        u = views.dropna(subset=["uptake"])
        trust["r(uptake, same-topic distance)"] = safe_r(u["uptake"], u["same_dist"])
        trust["r(uptake, other-topic distance)"] = safe_r(u["uptake"], u["other_dist"])
        pd.DataFrame([{"measure": k, "value": v} for k, v in trust.items()]).to_csv(out / "trust_test.csv", index=False)

        fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
        for ax, col, name in [(axes[0], "same_dist", "same question"),
                              (axes[1], "other_dist", "other 2 questions (Euclidean)")]:
            for d, mk in [(1, "^"), (0, "o"), (-1, "v")]:
                s = views[views["direction"] == d]
                ax.scatter(s[col], s["abs_change_q"], marker=mk, alpha=0.7, label=f"direction {d:+d}")
            ax.set_xlabel(f"reader–poster distance on {name}")
            ax.grid(alpha=0.3)
        axes[0].set_ylabel("|score change| on the post's question")
        axes[0].legend(fontsize=8)
        fig.suptitle("Trust test (exploratory): update size vs distance to the poster")
        fig.tight_layout()
        fig.savefig(plots / "trust_test.png", dpi=120)
        plt.close(fig)

        S.update(by_dir=by_dir, items=items, trust=trust)
        S["n_views"] = len(views)
        S["no_change_q"] = float((views["change_q"] == 0).mean())
        S["no_change_all"] = float(views["no_change_all"].mean())
        S["parse_fail_views"] = int((views["parse_ok"] == 0).sum())
        S["retried_views"] = int((views["n_attempts"] > 1).sum())
        S["already_had"] = int(views["already_had"].sum())
        S["jump_to_implied"] = float(((views["after_q"] - views["implied_position"]).abs() <= 2).mean())
        signed = views[views["direction"] != 0]
        S["against_direction"] = float((np.sign(signed["change_q"]) == -signed["direction"]).mean()) if len(signed) else float("nan")
        S["mean_abs_on_topic"] = float(views["abs_change_q"].mean())
        S["mean_abs_spill"] = float(views["spill_abs"].mean())
        S["mean_uptake"] = float(views["uptake"].mean())
    if len(calls):
        S["n_calls"] = len(calls)
        S["failed_calls"] = int((~calls["ok"]).sum())
        S["out_of_range"] = int(calls["error"].fillna("").str.contains("out of range").sum())
        S["call_errors"] = int(calls["error"].fillna("").str.startswith("call failed").sum())
        S["cache_hits"] = int(calls["cache_hit"].sum())
        S["mean_seconds"] = float(calls.loc[~calls["cache_hit"], "seconds"].mean()) if (~calls["cache_hit"]).any() else 0.0
        S["max_prompt_tokens"] = int(calls["prompt_tokens"].max()) if calls["prompt_tokens"].notna().any() else None

    # 4. recommender + tweet choice ----------------------------------------
    M = recommender_metrics(views, recs, n_agents)
    M.update(tweet_metrics(posts))
    exposure = exposure_per_round(views, recs, posts)
    exposure.to_csv(out / "exposure_per_round.csv", index=False)
    reads = views.groupby("poster_id").size().reindex(agents["agent_id"], fill_value=0)
    reads.rename("times_read").reset_index().to_csv(out / "reads_per_poster.csv", index=False)
    plot_exposure(exposure, reads, cfg, plots / "exposure.png")
    M.update({"pct_no_change": 100 * S["no_change_q"], "mean_abs_change": S["mean_abs_on_topic"],
              "mean_abs_spillover": S["mean_abs_spill"], "mean_uptake": S["mean_uptake"],
              "trust_r_uptake_same_topic": S["trust"]["r(uptake, same-topic distance)"],
              "trust_r_uptake_other_topic": S["trust"]["r(uptake, other-topic distance)"],
              "factions_abs_r_start": per_round["mean_abs_r"].iloc[0],
              "factions_abs_r_end": per_round["mean_abs_r"].iloc[-1],
              "parse_failures_update": S["parse_fail_views"]})
    for q in Q:
        M[f"sd_{q}_start"], M[f"sd_{q}_end"] = per_round[f"sd_{q}"].iloc[0], per_round[f"sd_{q}"].iloc[-1]
    M = {k: None if pd.isna(v) else round(float(v), 4) for k, v in M.items()}
    (out / "run_metrics.json").write_text(json.dumps(M, indent=2))

    write_summary(run, cfg, agent_table, per_round, base_mean, base_p95, S, M, exposure)
    return run / "summary.md"


# ------------------------------------------------------------------ recommender + tweets
def recommender_metrics(views, recs, n_agents) -> dict:
    expected = recs["candidates"].apply(lambda cs: np.mean([x["distance"] for x in cs]))
    return {
        "mean_distance": views["distance"].mean(),
        "mean_distance_if_random": expected.mean(),     # average over all tweets it could have shown
        "mean_distance_rank": views["distance_rank"].mean(),
        "distinct_posters_per_agent": views.groupby("reader_id")["poster_id"].nunique().mean(),
        "top_poster_share": views["poster_id"].value_counts(normalize=True).iloc[0],
        "never_read_agents": n_agents - views["poster_id"].nunique(),
        "popular_share_actual": views["poster_is_popular"].mean(),
        "pct_already_had": 100 * views["already_had"].mean(),
    }


def tweet_metrics(posts) -> dict:
    ok = posts[posts["parse_ok"] == 1]
    signed = ok[ok["side"] != "neutral"]
    return {
        "own_side_share": (signed["side"] == "own").mean() if len(signed) else float("nan"),
        # what own_side_share would be if those agents picked a signed item at random
        "own_side_if_random": signed["kb_own_side_share"].mean() if len(signed) else float("nan"),
        "first_option_share": (ok["list_position"] == 1).mean() if len(ok) else float("nan"),
        "first_option_if_random": (1 / ok["n_options"]).mean() if len(ok) else float("nan"),
        "repeat_tweet_share": posts["tweeted_before"].mean(),
        "distinct_items_tweeted": posts["evidence_id"].nunique(),
        "parse_failures_tweet": int((posts["parse_ok"] == 0).sum()),
        **{f"tweets_{q}_share": (posts["question"] == q).mean() for q in Q},
    }


def exposure_per_round(views, recs, posts) -> pd.DataFrame:
    recs = recs.assign(expected=recs["candidates"].apply(lambda cs: np.mean([x["distance"] for x in cs])))
    return pd.DataFrame({
        "mean_distance": views.groupby("round")["distance"].mean(),
        "mean_distance_if_random": recs.groupby("round")["expected"].mean(),
        "already_had_share": views.groupby("round")["already_had"].mean(),
        "distinct_items_tweeted": posts.groupby("round")["evidence_id"].nunique(),
        "repeat_tweet_share": posts.groupby("round")["tweeted_before"].mean(),
    }).reset_index()


def plot_exposure(exposure, reads, cfg, path):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    ax = axes[0]
    ax.plot(exposure["round"], exposure["mean_distance"], marker="o", lw=2, color="#257de0", label="tweets shown")
    ax.plot(exposure["round"], exposure["mean_distance_if_random"], ls="--", lw=1.5, color="#666666",
            label="average of all candidates")
    ax.set_title("Reader–poster distance", fontsize=11)
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=8)
    ax = axes[1]
    ax.plot(exposure["round"], exposure["already_had_share"], marker="o", lw=2, color="#257de0")
    ax.set_ylim(0, 1)
    ax.set_title("Share of reads already held", fontsize=11)
    for ax in axes[:2]:
        ax.set_xlabel("round")
        ax.set_xticks(exposure["round"])
    ax = axes[2]
    ax.bar(reads.index, reads.values, color="#257de0", width=0.7)
    if cfg.get("popular_agent"):
        ax.set_xlabel(f"poster ({cfg['popular_agent']} is the popular agent)")
    ax.set_title("Times each agent's tweets were read", fontsize=11)
    ax.tick_params(axis="x", labelsize=8)
    for ax in axes:
        ax.grid(alpha=0.25, axis="y")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"Recommender: {cfg['recommender']}", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


# ------------------------------------------------------------------ summary.md
def write_summary(run, cfg, agent_table, per_round, base_mean, base_p95, S, M, exposure):
    L = []
    L.append(f"# Run summary: `{run.name}`\n")
    L.append(f"LLM **{cfg['llm']} / {cfg['model']}**, temperature {cfg['temperature']}, seed {cfg['seed']}. "
             f"Recommender **{cfg['recommender']}**"
             + (f" ({cfg['popular_agent']} gets {cfg['popular_share']:.0%} of picks)" if cfg.get("popular_agent") else "")
             + f". {cfg['n_agents']} agents, {cfg['n_rounds']} rounds → {S.get('n_views', 0)} tweets and "
             f"{S.get('n_views', 0)} reads, {S.get('n_calls', 0)} LLM calls"
             + (f" (mean {S['mean_seconds']:.1f}s per uncached call, {S['cache_hits']} cache hits)." if 'mean_seconds' in S else "."))
    L.append("\n> Small data: with this few views, every number below is a sanity check of the pipeline, not a finding.\n")

    L.append("## 1. Agent table (original → final)\n")
    L.append("| agent | handle | " + " | ".join(f"{q} (seen)" for q in Q) + " |")
    L.append("|---|---|" + "---|" * len(Q))
    for (aid, h), g in agent_table.groupby(["agent_id", "handle"]):
        cells = []
        for q in Q:
            r = g[g["question"] == q].iloc[0]
            cells.append(f"{r['original']} → {r['final']} ({r['change']:+d}) [{r['posts_seen_on_question']}]")
        L.append(f"| {aid} | @{h} | " + " | ".join(cells) + " |")
    L.append("\nFull table: `results/agent_table.csv`. Charts: `plots/agent_A01.png` … and `plots/all_agents_grid.png`.\n")

    L.append("## 2. Factionalization: mean |Pearson r| across question pairs\n")
    L.append("*What it shows:* whether agents' scores on unrelated questions line up (e.g. high on Bluecress goes with low on Veil). "
             "0 = independent; 1 = perfectly lined up (factions).\n")
    L.append("| round | mean abs r | " + " | ".join(f"r {a}–{b}" for a, b in combinations(Q, 2)) + " |")
    L.append("|---|---|" + "---|" * 3)
    for _, r in per_round.iterrows():
        L.append(f"| {int(r['round'])} | {f(r['mean_abs_r'])} | " +
                 " | ".join(f(r[f'r_{a}_{b}']) for a, b in combinations(Q, 2)) + " |")
    L.append(f"\nRandom baseline for {cfg['n_agents']} agents with independent random scores: mean {base_mean:.2f}, "
             f"95th percentile {base_p95:.2f}. Values below ~{base_p95:.2f} are within chance at this sample size.\n")

    L.append("## 3. Spread per question (SD across agents)\n")
    L.append("*What it shows:* rising SD = polarization; falling SD = consensus.\n")
    L.append("| round | " + " | ".join(f"{q} mean / SD" for q in Q) + " |")
    L.append("|---|" + "---|" * len(Q))
    for _, r in per_round.iterrows():
        L.append(f"| {int(r['round'])} | " + " | ".join(f"{r[f'mean_{q}']:.1f} / {r[f'sd_{q}']:.1f}" for q in Q) + " |")

    if "by_dir" in S:
        L.append("\n## 4. Do agents move the way the evidence points?\n")
        L.append("*What it shows:* change on the post's question, by the item's direction. "
                 "Uptake = change ÷ (implied_position − score before): 1 = jumped all the way to the item's score, 0 = no move, "
                 "negative = moved away (only views where that gap is ≥ 5).\n")
        L.append("| direction | n | mean change | mean abs change | mean uptake | mean abs change on OTHER questions |")
        L.append("|---|---|---|---|---|---|")
        for _, r in S["by_dir"].iterrows():
            L.append(f"| {int(r['direction']):+d} | {int(r['n'])} | {r['mean_change']:+.2f} | {r['mean_abs_change']:.2f} | "
                     f"{f(r['mean_uptake'])} | {r['mean_spillover_abs']:.2f} |")

        L.append("\n## 5. Trust test (exploratory, RQ1/RQ2)\n")
        L.append("*What it shows:* if agents trust sources who disagree with them less, update size should fall as the "
                 "reader–poster distance grows (negative r). The **other-topic** row is the key cross-topic test. "
                 "Readers see only the poster's @handle, so any effect would have to come from memory of earlier posts.\n")
        L.append("| measure | value |\n|---|---|")
        for k, v in S["trust"].items():
            L.append(f"| {k} | {f(v)} |")
        L.append("\nCaution: the |change| rows are confounded. A reader far from the poster is usually also far from the item's "
                 "implied_position, so has more room to move. The **uptake** rows divide by that gap, so read those first. "
                 "Plot: `plots/trust_test.png`.\n")

        L.append("## 6. Data quality\n")
        L.append(f"- Views with no change on the post's question: **{S['no_change_q']:.0%}**; no change on any question: {S['no_change_all']:.0%}.")
        L.append(f"- Views where parsing failed after all retries (old scores kept): **{S['parse_fail_views']}** of {S['n_views']}; "
                 f"views that needed a retry: {S['retried_views']}.")
        L.append(f"- LLM calls that failed to parse: {S.get('failed_calls', 0)} of {S.get('n_calls', 0)}; out-of-range numbers: "
                 f"{S.get('out_of_range', 0)}; network/server errors: {S.get('call_errors', 0)}.")
        L.append(f"- Reader already had the item: {S['already_had']} views.")
        L.append(f"- Mean abs change on the post's question: {S['mean_abs_on_topic']:.2f}; on the other two questions: {S['mean_abs_spill']:.2f}.")

        L.append("\n## 7. Items that moved people most\n")
        L.append("| evidence | question | dir | implied | views | mean change | mean abs change |\n|---|---|---|---|---|---|---|")
        for _, r in S["items"].head(8).iterrows():
            L.append(f"| {r['evidence_id']} | {r['question']} | {int(r['direction']):+d} | {int(r['implied_position'])} | "
                     f"{int(r['n_views'])} | {r['mean_change']:+.2f} | {r['mean_abs_change']:.2f} |")

        L.append("\n## 8. What the recommender did\n")
        L.append("*What it shows:* whether the algorithm really changed who reads whom. Distance runs from 0 to about 173 (3D).\n")
        L.append("| measure | value |\n|---|---|")
        L.append(f"| mean reader–poster distance of shown tweets | {f(M['mean_distance'], 1)} |")
        L.append(f"| … if it had picked at random from the same candidates | {f(M['mean_distance_if_random'], 1)} |")
        L.append(f"| different posters each agent read | {f(M['distinct_posters_per_agent'], 1)} in {cfg['n_rounds']} reads |")
        L.append(f"| share of all reads going to the most-read agent | {M['top_poster_share']:.0%} |")
        L.append(f"| agents nobody read | {int(M['never_read_agents'])} |")
        L.append(f"| reads of an item already held | {M['pct_already_had']:.0f}% |")
        L.append("\n| round | distance shown | distance if random | already held | different items tweeted | repeat tweets |")
        L.append("|---|---|---|---|---|---|")
        for _, r in exposure.iterrows():
            L.append(f"| {int(r['round'])} | {r['mean_distance']:.1f} | {r['mean_distance_if_random']:.1f} | "
                     f"{r['already_had_share']:.0%} | {int(r['distinct_items_tweeted'])} | {r['repeat_tweet_share']:.0%} |")
        L.append("\nPlot: `plots/exposure.png`. Every candidate and its chance: `recommendations.jsonl`.\n")

        L.append("## 9. What agents chose to tweet\n")
        L.append("*What it shows:* whether agents pick evidence on their own side, and whether they just pick the first option. "
                 "\"If random\" = what picking at random from the same lists would give.\n")
        L.append("| measure | value | if random |\n|---|---|---|")
        L.append(f"| tweets on the agent's own side (of tweets that take a side) | {f(M['own_side_share'])} | {f(M['own_side_if_random'])} |")
        L.append(f"| picked the first option in the list | {f(M['first_option_share'])} | {f(M['first_option_if_random'])} |")
        L.append(f"| tweeted something it had tweeted before | {f(M['repeat_tweet_share'])} | |")
        L.append("| share of tweets per question | " + ", ".join(f"{q} {M[f'tweets_{q}_share']:.0%}" for q in Q) + " | |")
        L.append(f"| unreadable choices (random item used) | {int(M['parse_failures_tweet'])} | |")

        flags = []
        if M["parse_failures_tweet"] > 0.10 * S["n_views"]:
            flags.append("More than 10% of tweet choices were unreadable. Check `llm_calls.jsonl` (kind = tweet).")
        if M["first_option_share"] is not None and M["first_option_share"] > 2 * M["first_option_if_random"]:
            flags.append(f"Agents picked the first list option {M['first_option_share']:.0%} of the time "
                         f"({M['first_option_if_random']:.0%} expected at random): position bias.")
        if cfg["recommender"] == "similar" and M["mean_distance"] >= M["mean_distance_if_random"]:
            flags.append("'similar' did not show closer posters than random would have.")
        if cfg["recommender"] == "dissimilar" and M["mean_distance"] <= M["mean_distance_if_random"]:
            flags.append("'dissimilar' did not show farther posters than random would have.")
        if S.get("max_prompt_tokens") and S["max_prompt_tokens"] > 0.85 * cfg["num_ctx"]:
            flags.append(f"Longest prompt was {S['max_prompt_tokens']} tokens of {cfg['num_ctx']}: raise num_ctx before longer runs.")
        if S["n_views"] and S["parse_fail_views"] / S["n_views"] > 0.10:
            flags.append(f"More than 10% of views failed to parse ({S['parse_fail_views']}/{S['n_views']}). Check `llm_calls.jsonl`.")
        if S["no_change_q"] > 0.5:
            flags.append(f"Agents often don't move at all ({S['no_change_q']:.0%} of views). The model may be ignoring posts.")
        if S["jump_to_implied"] > 0.5:
            flags.append(f"In {S['jump_to_implied']:.0%} of views the new score is within 2 points of the item's implied_position: agents may just be copying the evidence.")
        if not math.isnan(S["against_direction"]) and S["against_direction"] > 0.25:
            flags.append(f"{S['against_direction']:.0%} of moves go against the evidence's direction. Check the item scores or the model.")
        if S["mean_abs_on_topic"] > 0 and S["mean_abs_spill"] > 0.5 * S["mean_abs_on_topic"]:
            flags.append("Large moves on questions the post isn't about (spillover). The model may be linking unrelated topics, or just adding noise.")
        last = per_round["mean_abs_r"].iloc[-1]
        if not math.isnan(last) and last > base_p95:
            flags.append(f"Final mean |r| ({last:.2f}) is above the random-baseline 95th percentile ({base_p95:.2f}). Possible faction signal; check with repeats.")
        if cfg["llm"] == "mock":
            flags.append("This is a MOCK run: scores come from a fake model (moves 30% toward the item's implied_position + noise). Only the pipeline is being tested.")
        L.append("\n## 10. Flags\n")
        L.extend(f"- {x}" for x in flags) if flags else L.append("- Nothing odd detected.")

    (run / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python -m sim.analysis runs/<run folder>")
        sys.exit(1)
    print(analyze(sys.argv[1]))
