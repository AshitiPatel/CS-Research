"""Helpers for notebooks/results_seed11_r3.ipynb (comparing the 4 recommender runs).

Read-only: loads run folders and computes every measure in memory. It never writes into
runs/ and never calls an LLM. Measure definitions match sim/analysis.py (reused where
the function exists there; per-view columns copied from analyze(), which writes files).
"""
from __future__ import annotations

import json
import math
import random
import sys
import warnings
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

SIM = Path(__file__).resolve().parent.parent
RUNS_DIR = SIM / "runs"
if str(SIM) not in sys.path:
    sys.path.insert(0, str(SIM))

import matplotlib  # noqa: E402
_backend = matplotlib.get_backend()
from sim.analysis import Q, mean_abs_r, random_baseline, safe_r, recommender_metrics, tweet_metrics  # noqa: E402
from sim.compare import STYLE  # noqa: E402  (random grey dashed, popular orange, similar blue, dissimilar aqua)
matplotlib.use(_backend)  # sim.analysis switches to Agg; switch back so charts show in the notebook
import matplotlib.pyplot as plt  # noqa: E402

ALGOS = ["random", "popular", "similar", "dissimilar"]
PAIRS = list(combinations(Q, 2))
QUOTA_FLAG = "⚠ quota may be read backwards"
SMALL_N = "one run per algorithm, 36 reads each: a first look, not a finding"

# The settings every compared run must share (handoff section 4).
TARGET = {"sim_version": "v2", "llm": "ollama", "model": "qwen3:4b", "temperature": 0.0,
          "n_rounds": 3, "n_agents": 12, "seed": 11, "popular_share": 0.3}

plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 13,
                     "legend.fontsize": 11, "figure.dpi": 100, "axes.grid": True, "grid.alpha": 0.3})


# ------------------------------------------------------------------ loading
def _read_csv(path: Path) -> pd.DataFrame:
    """A run still in progress may have a half-written last line: skip it."""
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    return pd.read_csv(path, on_bad_lines="skip")


def _read_jsonl(path: Path) -> pd.DataFrame:
    rows = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # half-written last line
    return pd.DataFrame(rows)


def add_view_measures(views: pd.DataFrame) -> pd.DataFrame:
    """Same per-view columns as sim/analysis.py analyze()."""
    v = views.copy()
    if v.empty:
        return v
    v["before_q"] = v.apply(lambda r: r[f"reader_{r['question']}_before"], axis=1)
    v["after_q"] = v.apply(lambda r: r[f"reader_{r['question']}_after"], axis=1)
    v["poster_q"] = v.apply(lambda r: r[f"poster_{r['question']}"], axis=1)
    v["change_q"] = v["after_q"] - v["before_q"]
    v["abs_change_q"] = v["change_q"].abs()
    v["gap"] = v["implied_position"] - v["before_q"]
    v["uptake"] = np.where(v["gap"].abs() >= 5, v["change_q"] / v["gap"].where(v["gap"] != 0), np.nan)
    v["same_dist"] = (v["before_q"] - v["poster_q"]).abs()
    v["other_dist"] = v.apply(lambda r: math.sqrt(sum((r[f"reader_{q}_before"] - r[f"poster_{q}"]) ** 2
                                                      for q in Q if q != r["question"])), axis=1)
    v["spill_abs"] = v.apply(lambda r: np.mean([abs(r[f"reader_{q}_after"] - r[f"reader_{q}_before"])
                                                for q in Q if q != r["question"]]), axis=1)
    v["no_change_all"] = v.apply(lambda r: all(r[f"reader_{q}_after"] == r[f"reader_{q}_before"] for q in Q), axis=1)
    return v


@dataclass
class Run:
    algo: str
    path: Path
    cfg: dict
    agents: pd.DataFrame
    posts: pd.DataFrame
    views: pd.DataFrame
    recs: pd.DataFrame
    snaps: pd.DataFrame
    notes: List[str] = field(default_factory=list)

    @property
    def finished(self) -> bool:
        return bool(self.cfg.get("finished"))

    @property
    def rounds_done(self) -> int:
        s = self.snaps
        return 0 if s.empty else int(s.loc[s["when"] == "end", "round"].nunique())

    @property
    def label(self) -> str:
        if self.finished:
            return self.algo
        return f"{self.algo} (partial: {self.rounds_done}/{self.cfg['n_rounds']} rounds)"

    @property
    def popular_ref(self) -> str:
        """The seed's popular agent. Recorded only in popular runs, but chosen from the seed alone
        (sim/simulation.py: random.Random(f"{seed}-popular").choice(agents)), so the same in every run."""
        derived = random.Random(f"{self.cfg['seed']}-popular").choice(list(self.agents["agent_id"]))
        return self.cfg.get("popular_agent") or derived

    def color(self):
        return STYLE[self.algo][0]

    def ls(self):
        return STYLE[self.algo][1]


def load_run(d: Path) -> Run:
    cfg = json.loads((d / "config.json").read_text())
    views = add_view_measures(_read_csv(d / "views.csv"))
    posts = _read_csv(d / "posts.csv")
    if not posts.empty and not views.empty:
        views = views.merge(posts[["post_id", "text"]], on="post_id", how="left")
    return Run(algo=cfg["recommender"], path=d, cfg=cfg, agents=_read_csv(d / "agents.csv"),
               posts=posts, views=views, recs=_read_jsonl(d / "recommendations.jsonl"),
               snaps=_read_csv(d / "snapshots.csv"))


def find_runs(target: dict = TARGET, runs_dir: Path = RUNS_DIR):
    """Pick one run per algorithm by config.json settings (not folder names).
    Per algorithm: the newest finished run; if none finished, the newest unfinished one (shown as partial).
    Returns (runs: {algo: Run}, inventory DataFrame, notes list)."""
    matches = []
    for d in sorted(runs_dir.iterdir()):
        cf = d / "config.json"
        if not cf.exists():
            continue
        cfg = json.loads(cf.read_text())
        if all(cfg.get(k) == v for k, v in target.items()):
            matches.append((cfg, d))
    runs, notes, rows = {}, [], []
    for algo in ALGOS:
        cands = sorted([m for m in matches if m[0].get("recommender") == algo], key=lambda m: m[0]["started"])
        done = [m for m in cands if m[0].get("finished")]
        pick = (done or cands or [None])[-1]
        if pick is None:
            notes.append(f"**{algo}: missing.** No run with these settings yet; left out of every chart.")
            rows.append({"algorithm": algo, "status": "missing", "folder": "—"})
            continue
        cfg, d = pick
        r = load_run(d)
        runs[algo] = r
        if len(done) > 1 or (not done and len(cands) > 1):
            notes.append(f"{algo}: {len(done) or len(cands)} matching runs; using the newest, `{d.name}`.")
        skipped = [m[1].name for m in cands if m[1] != d]
        if skipped:
            notes.append(f"{algo}: ignored other matching run(s): " + ", ".join(f"`{s}`" for s in skipped))
        if not r.finished:
            notes.append(f"**{algo}: unfinished** ({r.rounds_done}/{cfg['n_rounds']} rounds, {len(r.views)} reads so far; "
                         "it may still be running, or it stopped). Shown as partial.")
        rows.append({"algorithm": algo, "status": "finished" if r.finished else "UNFINISHED",
                     "rounds done": f"{r.rounds_done}/{cfg['n_rounds']}", "tweets": len(r.posts),
                     "reads": len(r.views), "started": cfg["started"], "finished": cfg.get("finished") or "—",
                     "folder": d.name})
    return runs, pd.DataFrame(rows), notes


SETTINGS_SHOWN = ["sim_version", "llm", "model", "temperature", "max_tokens", "think", "max_retries", "num_ctx",
                  "n_agents", "n_rounds", "seed", "recommender", "popular_share", "popular_agent", "forget_after",
                  "prompt_templates_hash", "bank_hash", "world_hash", "code_hash", "ollama_version", "duration_s"]


def settings_table(runs: Dict[str, Run]) -> pd.DataFrame:
    t = pd.DataFrame({r.label: {k: r.cfg.get(k) for k in SETTINGS_SHOWN} for r in runs.values()})
    vary_ok = {"recommender", "popular_agent", "duration_s"}
    t["same in all runs?"] = [("(differs by design)" if k in vary_ok else
                               ("yes" if t.loc[k].astype(str).nunique() == 1 else "**NO**")) for k in t.index]
    return t


# ------------------------------------------------------------------ measures
def state(run: Run, rnd: int) -> pd.DataFrame:
    """Scores of all agents at the end of round `rnd` (0 = start)."""
    s = run.snaps
    return s[(s["round"] == 1) & (s["when"] == "start")] if rnd == 0 else s[(s["round"] == rnd) & (s["when"] == "end")]


def per_round(run: Run) -> pd.DataFrame:
    rows = []
    for rnd in range(0, run.rounds_done + 1):
        s = state(run, rnd)
        if s.empty:
            continue
        row = {"round": rnd, "mean_abs_r": mean_abs_r(s)}
        for a, b in PAIRS:
            row[f"r_{a}_{b}"] = safe_r(s[a], s[b])
        for q in Q:
            row[f"sd_{q}"] = float(s[q].std(ddof=0))
            row[f"mean_{q}"] = float(s[q].mean())
        rows.append(row)
    return pd.DataFrame(rows)


_BASE = {}


def baseline(n_agents=12):
    if n_agents not in _BASE:
        _BASE[n_agents] = random_baseline(n_agents)
    return _BASE[n_agents]


def headline(runs: Dict[str, Run]) -> pd.DataFrame:
    out = {}
    for r in runs.values():
        v, p = r.views, r.posts
        rm = recommender_metrics(v, r.recs, len(r.agents)) if len(v) and len(r.recs) else {}
        tm = tweet_metrics(p) if len(p) else {}
        pr = per_round(r)
        up = v.dropna(subset=["uptake"]) if len(v) else v
        out[r.label] = {
            "reads": len(v),
            "distance to poster shown": rm.get("mean_distance"),
            "distance … if picked at random": rm.get("mean_distance_if_random"),
            f"share of reads to {r.popular_ref} (popular agent)": (v["poster_id"] == r.popular_ref).mean() if len(v) else np.nan,
            "last finished round": int(pr["round"].iloc[-1]) if len(pr) else np.nan,
            "mean |r| start": pr["mean_abs_r"].iloc[0] if len(pr) else np.nan,
            "mean |r| at last finished round": pr["mean_abs_r"].iloc[-1] if len(pr) else np.nan,
            **{f"SD {q} at last finished round": pr[f"sd_{q}"].iloc[-1] if len(pr) else np.nan for q in Q},
            "% reads with no change (post's question)": 100 * (v["change_q"] == 0).mean() if len(v) else np.nan,
            "mean uptake": up["uptake"].mean() if len(up) else np.nan,
            "trust r: uptake vs same-topic distance": safe_r(up["uptake"], up["same_dist"]) if len(up) else np.nan,
            "trust r: uptake vs other-topic distance": safe_r(up["uptake"], up["other_dist"]) if len(up) else np.nan,
            "own-side tweets (of non-neutral)": tm.get("own_side_share"),
            "own-side … if picked at random": tm.get("own_side_if_random"),
            "first-option tweets": tm.get("first_option_share"),
            "first-option … if picked at random": tm.get("first_option_if_random"),
        }
    return pd.DataFrame(out).round(2)


def data_quality(runs: Dict[str, Run]) -> pd.DataFrame:
    out = {}
    for r in runs.values():
        v, p = r.views, r.posts
        out[r.label] = {
            "tweets": len(p),
            "tweet choice unreadable → random fallback": int((p["parse_ok"] == 0).sum()) if len(p) else 0,
            "tweets needing a retry": int((p["n_attempts"] > 1).sum()) if "n_attempts" in p else np.nan,
            "reads": len(v),
            "score update unreadable → old scores kept": int((v["parse_ok"] == 0).sum()) if len(v) else 0,
            "reads needing a retry": int((v["n_attempts"] > 1).sum()) if "n_attempts" in v else np.nan,
            "% reads: no change on post's question": round(100 * (v["change_q"] == 0).mean(), 1) if len(v) else np.nan,
            "% reads: no change on any question": round(100 * v["no_change_all"].mean(), 1) if len(v) else np.nan,
            "% reads: reader already had the item": round(100 * v["already_had"].mean(), 1) if len(v) else np.nan,
            "mean abs change, post's question": round(v["abs_change_q"].mean(), 2) if len(v) else np.nan,
            "mean abs change, other 2 questions": round(v["spill_abs"].mean(), 2) if len(v) else np.nan,
        }
    return pd.DataFrame(out)


# ------------------------------------------------------------------ charts
def _note(fig, text=SMALL_N):
    fig.text(0.99, 0.005, text, ha="right", va="bottom", fontsize=9, color="#777", style="italic")


def plot_distance(runs):
    """B1: mean distance to the poster shown vs what a random pick would give."""
    fig, ax = plt.subplots(figsize=(10, 5))
    labels, xs = [], np.arange(len(runs))
    for i, r in enumerate(runs.values()):
        rm = recommender_metrics(r.views, r.recs, len(r.agents))
        ax.bar(i - 0.2, rm["mean_distance"], 0.4, color=r.color(), edgecolor="black",
               hatch="//" if r.algo == "random" else None)
        ax.bar(i + 0.2, rm["mean_distance_if_random"], 0.4, color="white", edgecolor=r.color(), lw=2)
        ax.text(i - 0.2, rm["mean_distance"] + 0.5, f"{rm['mean_distance']:.1f}", ha="center", va="bottom")
        ax.text(i + 0.2, rm["mean_distance_if_random"] + 0.5, f"{rm['mean_distance_if_random']:.1f}", ha="center", va="bottom")
        labels.append(f"{r.label}\n(n={len(r.views)})")
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel("distance between reader and poster\n(3-question score distance)")
    ax.set_title("Did the feed show close or far posters?   filled = shown,  outline = if picked at random")
    _note(fig)
    fig.tight_layout()
    plt.show()


def plot_rank(runs):
    """B2: how often the poster shown was the closest (1) … farthest (11), vs what the rule should give."""
    fig, axes = plt.subplots(1, len(runs), figsize=(4.2 * len(runs), 4.3), sharey=True, squeeze=False)
    for ax, r in zip(axes[0], runs.values()):
        n = int(r.views["n_candidates"].max())
        obs = r.views["distance_rank"].value_counts(normalize=True).reindex(range(1, n + 1), fill_value=0)
        exp = pd.Series(0.0, index=range(1, n + 1))
        for cs in r.recs["candidates"]:
            for c in cs:
                exp[c["distance_rank"]] += c["prob"] / len(r.recs)
        ax.bar(obs.index, obs.values, color=r.color(), alpha=0.85, edgecolor="black")
        ax.plot(exp.index, exp.values, "k.-", lw=1.5, label="what the rule gives on average")
        ax.set_title(f"{r.label}\n(n={len(r.views)})")
        ax.set_xlabel("rank of poster shown\n1 = closest, 11 = farthest")
        ax.set_xticks([1, 3, 5, 7, 9, 11])
    axes[0][0].set_ylabel("share of reads")
    axes[0][0].legend(loc="upper center", fontsize=10)
    _note(fig)
    fig.tight_layout()
    plt.show()


def plot_reads_per_poster(runs):
    """B3: share of each agent's tweets among all reads; the seed's popular agent highlighted."""
    ids = list(next(iter(runs.values())).agents["agent_id"])
    pop = next(iter(runs.values())).popular_ref
    fig, ax = plt.subplots(figsize=(13, 5))
    w = 0.8 / len(runs)
    for j, r in enumerate(runs.values()):
        share = r.views["poster_id"].value_counts(normalize=True).reindex(ids, fill_value=0)
        ax.bar(np.arange(len(ids)) + (j - (len(runs) - 1) / 2) * w, share.values, w, color=r.color(),
               edgecolor="black", lw=0.5, label=f"{r.label} (n={len(r.views)})")
    n = len(ids)
    ax.axhline(1 / (n - 1), color="grey", ls="--", lw=1.5, label=f"equal share (1/{n - 1} = {1 / (n - 1):.0%})")
    ax.axhline(0.3, color=STYLE["popular"][0], ls=":", lw=2, label="popular agent's target in 'popular' (30%)")
    ax.set_xticks(range(n))
    ax.set_xticklabels([f"{i}\n(popular)" if i == pop else i for i in ids])
    for t, i in zip(ax.get_xticklabels(), ids):
        if i == pop:
            t.set_fontweight("bold")
            t.set_color(STYLE["popular"][0])
    ax.set_ylabel("share of all reads")
    ax.set_title("Whose tweets were read?")
    ax.legend(loc="upper right", ncol=2, fontsize=10)
    _note(fig)
    fig.tight_layout()
    plt.show()


def plot_sd(runs):
    """C1: spread (SD across agents) per question per round."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, q in zip(axes, Q):
        for r in runs.values():
            pr = per_round(r)
            ax.plot(pr["round"], pr[f"sd_{q}"], marker="o", lw=2.5, color=r.color(), ls=r.ls(), label=r.label)
        ax.set_title(q + ("\n" + QUOTA_FLAG if q == "quota" else ""))
        ax.set_xlabel("round (0 = start)")
        ax.set_xticks(range(0, 4))
    axes[0].set_ylabel("SD of scores across 12 agents")
    axes[0].set_ylim(0, max(ax.get_ylim()[1] for ax in axes) * 1.1)  # from 0, so small wiggles don't look big
    axes[0].legend(fontsize=10, loc="lower left")
    fig.suptitle("Spread of opinion: up = more polarised, down = more consensus")
    _note(fig)
    fig.tight_layout()
    plt.show()


def plot_paths(run: Run):
    """C2: every agent's score on each question at the end of each round."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.3), sharey=True)
    s = pd.concat([state(run, k).assign(rnd=k) for k in range(run.rounds_done + 1)])
    ids = sorted(s["agent_id"].unique())
    for ax, q in zip(axes, Q):
        for j, (aid, g) in enumerate(s.groupby("agent_id")):
            g = g.sort_values("rnd")
            nudge = (j - (len(ids) - 1) / 2) * 0.15  # ≤ ±0.9 points, so agents with equal scores stay visible
            ax.plot(g["rnd"], g[q] + nudge, marker="o", ms=4, lw=1.4, alpha=0.65, color=run.color(), ls=run.ls())
        ax.set_title(q + (f"\n{QUOTA_FLAG}" if q == "quota" else ""))
        ax.set_xlabel("round (0 = start)")
        ax.set_xticks(range(0, run.rounds_done + 1))
        ax.set_ylim(-3, 103)
    axes[0].set_ylabel("score (0 against – 100 for)")
    fig.suptitle(f"{run.label}: each line is one agent (nudged ≤1 point apart so overlaps stay visible)")
    fig.tight_layout()
    plt.show()


def plot_factions(runs):
    """D1: mean |r| per round with the chance band."""
    bm, b95 = baseline(len(next(iter(runs.values())).agents))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.axhspan(0, b95, color="#eeeeee", zorder=0, label=f"within chance (below 95th pct = {b95:.2f})")
    ax.axhline(bm, color="#999", ls=":", lw=1.5, label=f"chance average ({bm:.2f})")
    for r in runs.values():
        pr = per_round(r)
        ax.plot(pr["round"], pr["mean_abs_r"], marker="o", ms=8, lw=3, color=r.color(), ls=r.ls(), label=r.label)
    ax.set_ylim(0, 1)
    ax.set_xticks(range(0, 4))
    ax.set_xlabel("round (0 = start)")
    ax.set_ylabel("mean |r| across the 3 question pairs\n0 = unrelated, 1 = fully lined up")
    ax.set_title("Factions: do scores on unrelated questions line up?")
    ax.legend(loc="upper left", fontsize=10)
    _note(fig, "chance = 12 agents with independent random scores (5,000 simulations). " + SMALL_N)
    fig.tight_layout()
    plt.show()


def plot_pairs(runs):
    """D2: signed r for each question pair per round."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, (a, b) in zip(axes, PAIRS):
        ax.axhspan(-0.58, 0.58, color="#eeeeee", zorder=0)
        ax.axhline(0, color="black", lw=0.8)
        for r in runs.values():
            pr = per_round(r)
            ax.plot(pr["round"], pr[f"r_{a}_{b}"], marker="o", lw=2.5, color=r.color(), ls=r.ls(), label=r.label)
        ax.set_title(f"{a} – {b}" + (f"\n{QUOTA_FLAG}" if "quota" in (a, b) else ""))
        ax.set_xlabel("round (0 = start)")
        ax.set_xticks(range(0, 4))
        ax.set_ylim(-1, 1)
    axes[0].set_ylabel("Pearson r across agents")
    axes[0].legend(fontsize=10, loc="lower left")
    _note(fig, "grey band: |r| < 0.58, where a single pair is not significant at p<0.05 with 12 agents. " + SMALL_N)
    fig.tight_layout()
    plt.show()


UPTAKE_CLIP = (-1.5, 2.5)


def plot_trust(runs):
    """E1: uptake vs reader–poster distance; same topic and other topics."""
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.6), sharey=True)
    pooled = pd.concat([r.views.assign(algo=r.algo) for r in runs.values()]).dropna(subset=["uptake"])
    for ax, col, title in [(axes[0], "same_dist", "SAME topic: distance on the post's question"),
                           (axes[1], "other_dist", "OTHER topics: distance on the other 2 questions\n(the cross-topic trust test)")]:
        for r in runs.values():
            u = r.views.dropna(subset=["uptake"])
            y = u["uptake"].clip(*UPTAKE_CLIP)
            ax.scatter(u[col], y, s=70, alpha=0.75, color=r.color(), edgecolor="black", lw=0.5,
                       marker="s" if r.algo == "random" else "o",
                       label=f"{r.label}: r = {safe_r(u['uptake'], u[col]):+.2f} (n={len(u)})")
        rp = safe_r(pooled["uptake"], pooled[col])
        if len(pooled) >= 3:
            k, m = np.polyfit(pooled[col], pooled["uptake"], 1)
            xs = np.linspace(pooled[col].min(), pooled[col].max(), 10)
            ax.plot(xs, k * xs + m, color="black", lw=2, label=f"all runs pooled: r = {rp:+.2f} (n={len(pooled)})")
        ax.axhline(0, color="grey", lw=1)
        ax.axhline(1, color="grey", lw=1, ls=":")
        ax.set_title(title)
        ax.set_xlabel("reader–poster distance (before reading)")
        ax.set_ylim(UPTAKE_CLIP[0] - 0.1, UPTAKE_CLIP[1] + 0.1)
        ax.legend(fontsize=9.5, loc="upper right")
    axes[0].set_ylabel("uptake\n(1 = all the way to the item,\n0 = no move, <0 = moved away)")
    _note(fig, f"only reads where the item's score is ≥5 from the reader's; uptake clipped to {UPTAKE_CLIP}. " + SMALL_N)
    fig.tight_layout()
    plt.show()


def plot_tweet_sides(runs):
    """F1: own-side tweets vs what a random pick from the same KB would give."""
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.8), gridspec_kw={"width_ratios": [1.1, 1]})
    ax = axes[0]
    for i, r in enumerate(runs.values()):
        p = r.posts[r.posts["parse_ok"] == 1]
        shares = p["side"].value_counts(normalize=True).reindex(["own", "neutral", "opposite"], fill_value=0)
        left = 0
        for side, c in zip(shares.index, ["#2d6a4f", "#cccccc", "#c1121f"]):
            ax.barh(i, shares[side], left=left, color=c, edgecolor="black", label=side if i == 0 else None)
            if shares[side] > 0.06:
                ax.text(left + shares[side] / 2, i, f"{shares[side]:.0%}", ha="center", va="center",
                        color="white" if side != "neutral" else "black", fontsize=11)
            left += shares[side]
    ax.set_yticks(range(len(runs)))
    ax.set_yticklabels([f"{r.label} (n={len(r.posts)})" for r in runs.values()])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of tweets")
    ax.set_title("Which side of the agent's own score was the tweeted item on?")
    ax.legend(loc="lower right", fontsize=10)
    ax = axes[1]
    for i, r in enumerate(runs.values()):
        tm = tweet_metrics(r.posts)
        ax.barh(i - 0.2, tm["own_side_share"], 0.4, color=r.color(), edgecolor="black")
        ax.barh(i + 0.2, tm["own_side_if_random"], 0.4, color="white", edgecolor=r.color(), lw=2)
        ax.text(tm["own_side_share"] + 0.01, i - 0.2, f"{tm['own_side_share']:.0%}", va="center", fontsize=11)
        ax.text(tm["own_side_if_random"] + 0.01, i + 0.2, f"{tm['own_side_if_random']:.0%}", va="center", fontsize=11)
    ax.set_yticks(range(len(runs)))
    ax.set_yticklabels([r.label for r in runs.values()])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.1)
    ax.set_xlabel("own-side share of non-neutral tweets")
    ax.set_title("filled = actual,  outline = if picked at random")
    _note(fig)
    fig.tight_layout()
    plt.show()


def plot_first_option(runs):
    """F2: which list position was picked, vs uniform picking."""
    fig, axes = plt.subplots(1, len(runs), figsize=(4.2 * len(runs), 4.3), sharey=True, squeeze=False)
    for ax, r in zip(axes[0], runs.values()):
        p = r.posts[(r.posts["parse_ok"] == 1) & r.posts["list_position"].notna()]
        n = int(p["n_options"].max())
        obs = p["list_position"].astype(int).value_counts().reindex(range(1, n + 1), fill_value=0)
        exp = pd.Series({k: sum(1 / m for m in p["n_options"] if m >= k) for k in range(1, n + 1)})
        ax.bar(obs.index, obs.values, color=r.color(), edgecolor="black", alpha=0.85, label="actual")
        ax.plot(exp.index, exp.values, "k.-", lw=1.5, label="if picked at random")
        ax.set_title(f"{r.label}\nitem 1 picked {obs.get(1, 0)}/{len(p)} vs ≈{exp[1]:.1f} by chance")
        ax.set_xlabel("position in the (shuffled) list")
        ax.set_xticks(range(1, n + 1))
    axes[0][0].set_ylabel("number of tweets")
    axes[0][0].legend(fontsize=10)
    _note(fig)
    fig.tight_layout()
    plt.show()


def direction_check(runs) -> pd.DataFrame:
    """G1: for 'for' (+1) and 'against' (−1) items, did the reader's score on that question move
    WITH the item, not at all, or AGAINST it? Pooled over all runs."""
    v = pd.concat([r.views.assign(algo=r.algo) for r in runs.values()])
    v = v[v["direction"] != 0].copy()
    v["moved"] = np.select([np.sign(v["change_q"]) == v["direction"], v["change_q"] == 0],
                           ["with the item", "no move"], "AGAINST the item")
    v["item"] = v["direction"].map({1: "for (+1)", -1: "against (−1)"})
    t = v.groupby(["question", "item"])["moved"].value_counts().unstack(fill_value=0)
    t = t.reindex(columns=["with the item", "no move", "AGAINST the item"], fill_value=0)
    t["n"] = t.sum(axis=1)
    return t.reindex([q for q in Q if q in t.index.get_level_values(0)], level=0)


def plot_direction_check(table: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(11, 0.75 * len(table) + 1.6))
    cols = {"with the item": "#2d6a4f", "no move": "#cccccc", "AGAINST the item": "#c1121f"}
    for i, (idx, row) in enumerate(table.iterrows()):
        left = 0
        for c, colr in cols.items():
            share = row[c] / row["n"] if row["n"] else 0
            ax.barh(i, share, left=left, color=colr, edgecolor="black", label=c if i == 0 else None)
            if row[c]:
                ax.text(left + share / 2, i, str(int(row[c])), ha="center", va="center",
                        color="black" if c == "no move" else "white", fontsize=12)
            left += share
    ax.set_yticks(range(len(table)))
    ax.set_yticklabels([f"{q} – item {d}  (n={int(r['n'])})" for (q, d), r in table.iterrows()])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of reads (numbers = count of reads)")
    ax.set_title("Did readers move the way the item points? (all runs pooled)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.55 if len(table) < 5 else -0.35), ncol=3, frameon=False)
    fig.tight_layout()
    plt.show()


def plot_no_move(runs):
    """G2: share of reads with no score change, per algorithm."""
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for i, r in enumerate(runs.values()):
        a = 100 * (r.views["change_q"] == 0).mean()
        b = 100 * r.views["no_change_all"].mean()
        ax.bar(i - 0.2, a, 0.4, color=r.color(), edgecolor="black")
        ax.bar(i + 0.2, b, 0.4, color="white", edgecolor=r.color(), lw=2)
        ax.text(i - 0.2, a + 1, f"{a:.0f}%", ha="center")
        ax.text(i + 0.2, b + 1, f"{b:.0f}%", ha="center")
    ax.set_xticks(range(len(runs)))
    ax.set_xticklabels([f"{r.label}\n(n={len(r.views)})" for r in runs.values()])
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of reads")
    ax.set_title("Reads with no change:  filled = on the post's question,  outline = on all 3 questions")
    _note(fig)
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ examples
def example_reasons(run: Run) -> List[dict]:
    """Fixed rule, not hand-picked: (1) the biggest move on the post's question (first if tied),
    (2) the first read with no change on any question, (3) the first quota read, preferring an
    'against' (−1) item since that is where the reversed-reading problem shows."""
    v = run.views.sort_values(["round", "view_order"])
    picks = []
    if len(v):
        big = v.loc[v["abs_change_q"].idxmax()]
        picks.append(("biggest move", big))
        still = v[v["no_change_all"]]
        if len(still):
            picks.append(("no move", still.iloc[0]))
        qv = v[v["question"] == "quota"]
        if len(qv):
            neg = qv[qv["direction"] == -1]
            picks.append(("quota read" + (" (against item)" if len(neg) else ""), (neg if len(neg) else qv).iloc[0]))
    return [{"kind": k, "round": int(x["round"]), "reader": x["reader_id"], "poster": f"{x['poster_id']} @{x['poster_handle']}",
             "item": f"{x['evidence_id']} ({x['question']}, direction {int(x['direction']):+d}, hidden score {int(x['implied_position'])})",
             "move": f"{x['question']}: {int(x['before_q'])} → {int(x['after_q'])}",
             "others": ", ".join(f"{q} {int(x[f'reader_{q}_before'])}→{int(x[f'reader_{q}_after'])}" for q in Q if q != x["question"]),
             "text": x.get("text", ""), "reason": x["reason"]} for k, x in picks]


def print_examples(runs):
    for r in runs.values():
        print("=" * 100)
        print(r.label.upper())
        for e in example_reasons(r):
            print(f"\n[{e['kind']}] round {e['round']}, reader {e['reader']} read {e['poster']}")
            print(f"  item: {e['item']}")
            print(f"  tweet: \"{e['text']}\"")
            print(f"  score: {e['move']}   (other questions: {e['others']})")
            print(f"  reason: {e['reason']}")
