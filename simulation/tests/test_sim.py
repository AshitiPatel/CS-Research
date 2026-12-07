"""Checks for the v2 simulation. Run from the simulation folder:
    .venv/bin/python -m unittest discover tests
All of them use the mock model, so they're free and quick.
"""
import csv
import json
import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sim import prompts
from sim.agent import Agent, MemoryEvent
from sim.config import Config, QUESTIONS
from sim.llm import parse_choice, parse_reply
from sim.selectors import RECOMMENDERS, Tweet, rank_weights, recommend
from sim.simulation import Simulation

Q = list(QUESTIONS)


def agent(i, b, v=50, q=50):
    s = {"bluecress": b, "veil": v, "quota": q}
    return Agent(id=f"A{i:02d}", handle=f"h{i}", scores=dict(s), initial_scores=dict(s))


def tweet(a):
    return Tweet(post_id="P" + a.id, poster=a, ev=None)


class Recommender(unittest.TestCase):
    def setUp(self):
        # receiver at 50; the others get steadily farther away
        self.receiver = agent(0, 50)
        self.others = [agent(i, 50 + 4 * i) for i in range(1, 12)]
        self.pool = [tweet(a) for a in [self.receiver] + self.others]

    def picks(self, name, n=4000, popular_id=None, share=0.3):
        rng = random.Random(1)
        return [recommend(name, self.receiver, self.pool, rng, popular_id, share) for _ in range(n)]

    def test_rank_weights_are_one_over_rank(self):
        w = rank_weights(11)
        self.assertAlmostEqual(sum(w), 1)
        self.assertAlmostEqual(w[0], 0.331, places=3)
        self.assertAlmostEqual(w[0] / w[4], 5)

    def test_never_shows_own_tweet(self):
        for name in RECOMMENDERS:
            self.assertNotIn("A00", {p.chosen.tweet.poster.id for p in self.picks(name, 500, "A00")})

    def test_probabilities_sum_to_one(self):
        for name in RECOMMENDERS:
            p = self.picks(name, 1, "A05")[0]
            self.assertAlmostEqual(sum(c.prob for c in p.candidates), 1)
            self.assertEqual(len(p.candidates), 11)

    def test_similar_favours_the_closest(self):
        c = Counter(p.chosen.tweet.poster.id for p in self.picks("similar"))
        self.assertAlmostEqual(c["A01"] / 4000, 0.331, delta=0.03)
        self.assertGreater(c["A01"], c["A11"] * 5)

    def test_dissimilar_favours_the_farthest(self):
        c = Counter(p.chosen.tweet.poster.id for p in self.picks("dissimilar"))
        self.assertAlmostEqual(c["A11"] / 4000, 0.331, delta=0.03)
        self.assertGreater(c["A11"], c["A01"] * 5)

    def test_popular_gets_its_share_and_the_rest_are_equal(self):
        picks = self.picks("popular", popular_id="A07")
        c = Counter(p.chosen.tweet.poster.id for p in picks)
        self.assertAlmostEqual(c["A07"] / 4000, 0.30, delta=0.03)
        self.assertEqual({round(x.prob, 6) for x in picks[0].candidates if x.tweet.poster.id != "A07"},
                         {0.07})

    def test_popular_receiver_sees_everyone_equally(self):
        p = self.picks("popular", 1, popular_id="A00")[0]
        self.assertEqual({round(x.prob, 6) for x in p.candidates}, {round(1 / 11, 6)})

    def test_popular_with_one_candidate(self):
        self.pool = [tweet(self.receiver), tweet(self.others[0])]
        p = self.picks("popular", 1, popular_id="A01")[0]
        self.assertAlmostEqual(p.chosen.prob, 1)

    def test_random_is_uniform(self):
        p = self.picks("random", 1)[0]
        self.assertEqual({round(x.prob, 6) for x in p.candidates}, {round(1 / 11, 6)})

    def test_distance_is_3d_and_uses_current_scores(self):
        a, b = agent(0, 50, 50, 50), agent(1, 50, 50, 50)
        pool = [tweet(b)]
        b.scores.update(bluecress=53, veil=54, quota=62)     # changed after tweeting
        p = recommend("similar", a, pool, random.Random(0), None, 0.3)
        self.assertAlmostEqual(p.chosen.distance, 13)

    def test_distance_rank_one_is_closest_for_every_algorithm(self):
        for name in RECOMMENDERS:
            p = self.picks(name, 1, "A05")[0]
            self.assertEqual([c.tweet.poster.id for c in p.candidates if c.distance_rank == 1], ["A01"])

    def test_ties_are_broken_at_random(self):
        self.pool = [tweet(agent(i, 60)) for i in range(1, 5)]
        c = Counter(p.chosen.tweet.poster.id for p in self.picks("similar"))
        self.assertLess(max(c.values()) - min(c.values()), 250)


class Parsing(unittest.TestCase):
    def test_choice_ok(self):
        self.assertEqual(parse_choice('{"reason": "r", "choice": 2}', 3), (2, "r", ""))

    def test_choice_accepts_numeric_text(self):
        self.assertEqual(parse_choice('{"reason": "r", "choice": "3"}', 3)[0], 3)

    def test_choice_rejects_bad_replies(self):
        for raw in ['{"reason": "r", "choice": 4}', '{"reason": "r", "choice": 0}', "I pick the algae",
                    '{"reason": "r"}', '{"choice": 1.5}', '{"choice": true}', '{"choice": "BC04"}', "", "[1]"]:
            value, _, err = parse_choice(raw, 3)
            self.assertIsNone(value, raw)
            self.assertTrue(err, raw)

    def test_scores_still_parse(self):
        s, reason, err = parse_reply('{"reason": "x", "bluecress": 10, "veil": 20, "quota": 30}')
        self.assertEqual((s, reason, err), ({"bluecress": 10, "veil": 20, "quota": 30}, "x", ""))


class Prompts(unittest.TestCase):
    def test_goal_is_in_both_places(self):
        goal = "Your goal is to do the right thing for this world."
        self.assertIn(goal, prompts.system_prompt("W"))
        self.assertIn(goal, prompts.tweet_text(1, ["a", "b"]))

    def test_score_format_is_only_in_the_read_request(self):
        self.assertNotIn("integer 0-100", prompts.system_prompt("W"))
        self.assertIn("integer 0-100", prompts.SCORE_FORMAT)
        self.assertNotIn("integer 0-100", prompts.tweet_text(1, ["a"]))

    def test_tweet_list_is_numbered_and_verbatim(self):
        t = prompts.tweet_text(2, ["first line", "second line"])
        self.assertIn('1. "first line"', t)
        self.assertIn('2. "second line"', t)


class Run(unittest.TestCase):
    def run_sim(self, reco="similar", fail=0.05, **kw):
        tmp = tempfile.mkdtemp()
        cfg = Config(llm="mock", recommender=reco, runs_dir=tmp, mock_fail_rate=fail, **kw)
        sim = Simulation(cfg, quiet=True)
        return sim, sim.run()

    @staticmethod
    def rows(path):
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_defaults(self):
        c = Config()
        self.assertEqual((c.n_agents, c.n_rounds, c.popular_share), (12, 5, 0.30))

    def test_everyone_tweets_and_reads_once_per_round(self):
        _, d = self.run_sim(n_rounds=3)
        posts, views = self.rows(d / "posts.csv"), self.rows(d / "views.csv")
        for r in "123":
            self.assertEqual(len({p["poster_id"] for p in posts if p["round"] == r}), 12)
            self.assertEqual(len([p for p in posts if p["round"] == r]), 12)
            self.assertEqual(len({v["reader_id"] for v in views if v["round"] == r}), 12)
            self.assertEqual(len([v for v in views if v["round"] == r]), 12)

    def test_receivers_come_in_a_different_order_each_round(self):
        _, d = self.run_sim(n_rounds=3)
        views = self.rows(d / "views.csv")
        orders = {tuple(v["reader_id"] for v in views if v["round"] == r) for r in "123"}
        self.assertEqual(len(orders), 3)

    def test_reader_only_sees_this_rounds_tweets_and_never_its_own(self):
        _, d = self.run_sim(n_rounds=3)
        round_of = {p["post_id"]: p["round"] for p in self.rows(d / "posts.csv")}
        for v in self.rows(d / "views.csv"):
            self.assertEqual(round_of[v["post_id"]], v["round"])
            self.assertNotEqual(v["poster_id"], v["reader_id"])

    def test_tweet_is_an_exact_line_the_poster_held(self):
        sim, d = self.run_sim(n_rounds=3)
        kb = {}
        for line in (d / "kb_snapshots.jsonl").read_text().splitlines():
            k = json.loads(line)
            kb[(str(k["round"]), k["when"], k["agent_id"])] = k["kb"]
        for p in self.rows(d / "posts.csv"):
            self.assertIn(p["evidence_id"], kb[(p["round"], "start", p["poster_id"])])
            self.assertEqual(p["text"], sim.bank[p["evidence_id"]].text)

    def test_read_item_joins_kb_without_duplicates(self):
        sim, d = self.run_sim(n_rounds=4)
        for a in sim.agents:
            self.assertEqual(len(a.kb), len(set(a.kb)))
            for v in self.rows(d / "views.csv"):
                if v["reader_id"] == a.id:
                    self.assertIn(v["evidence_id"], a.kb)

    def test_unreadable_choice_falls_back_to_a_flagged_random_item(self):
        _, d = self.run_sim(n_rounds=1, fail=1.0)
        posts = self.rows(d / "posts.csv")
        self.assertEqual(len(posts), 12)
        self.assertEqual({p["parse_ok"] for p in posts}, {"0"})
        self.assertEqual({p["n_attempts"] for p in posts}, {"3"})
        self.assertEqual({p["list_position"] for p in posts}, {""})

    def test_failed_update_keeps_scores(self):
        _, d = self.run_sim(n_rounds=1, fail=1.0)
        for v in self.rows(d / "views.csv"):
            for q in Q:
                self.assertEqual(v[f"reader_{q}_before"], v[f"reader_{q}_after"])

    def test_tweet_list_and_reason_stay_out_of_memory(self):
        sim, _ = self.run_sim(n_rounds=2, fail=0)
        for a in sim.agents:
            text = "\n".join(e.user + (e.assistant or "") for e in a.memory)
            self.assertNotIn("Your knowledge bank:", text)
            self.assertNotIn("integer 0-100", text)
            self.assertEqual(sum(e.kind == "posted" for e in a.memory), 2)
            self.assertEqual(sum(e.kind == "read" for e in a.memory), 2)

    def test_same_seed_same_agents_and_receivers_for_every_algorithm(self):
        seen = []
        for reco in RECOMMENDERS:
            sim, d = self.run_sim(reco, n_rounds=2)
            seen.append(([(a.handle, tuple(a.kb[:3])) for a in sim.agents],
                         [(v["round"], v["reader_id"]) for v in self.rows(d / "views.csv")],
                         sim.popular_id))
        self.assertTrue(all(s == seen[0] for s in seen))

    def test_same_run_twice_is_identical(self):
        a, b = self.run_sim(n_rounds=3)[1], self.run_sim(n_rounds=3)[1]
        self.assertEqual((a / "views.csv").read_text(), (b / "views.csv").read_text())

    def test_logged_distance_matches_logged_scores(self):
        _, d = self.run_sim(n_rounds=2)
        for v in self.rows(d / "views.csv"):
            dist = sum((int(v[f"reader_{q}_before"]) - int(v[f"poster_{q}"])) ** 2 for q in Q) ** 0.5
            self.assertAlmostEqual(dist, float(v["distance"]), places=2)

    def test_every_pick_can_be_audited(self):
        _, d = self.run_sim(n_rounds=2)
        recs = [json.loads(x) for x in (d / "recommendations.jsonl").read_text().splitlines()]
        views = self.rows(d / "views.csv")
        self.assertEqual(len(recs), len(views))
        for r, v in zip(recs, views):
            self.assertEqual(r["picked"], v["post_id"])
            self.assertEqual(len(r["candidates"]), 11)

    def test_popular_flag_only_in_popular_runs(self):
        _, d = self.run_sim("similar", n_rounds=2)
        self.assertEqual({v["poster_is_popular"] for v in self.rows(d / "views.csv")}, {"0"})
        sim, d = self.run_sim("popular", n_rounds=5)
        for v in self.rows(d / "views.csv"):
            self.assertEqual(v["poster_is_popular"], str(int(v["poster_id"] == sim.popular_id)))

    def test_bad_settings_are_rejected(self):
        for kw in [{"n_agents": 13}, {"n_agents": 1}, {"n_rounds": 0}, {"recommender": "nope"},
                   {"popular_share": 1.5}]:
            with self.assertRaises(ValueError):
                Simulation(Config(llm="mock", runs_dir=tempfile.mkdtemp(), **kw), quiet=True)


class Analysis(unittest.TestCase):
    def test_all_algorithms_analyse_index_and_compare(self):
        from sim.analysis import analyze
        from sim.compare import compare
        from sim.index import update_index
        tmp = tempfile.mkdtemp()
        for reco in RECOMMENDERS:
            d = Simulation(Config(llm="mock", recommender=reco, n_rounds=3, runs_dir=tmp), quiet=True).run()
            self.assertTrue(analyze(d).exists())
            m = json.loads((d / "results" / "run_metrics.json").read_text())
            for k in ("mean_distance", "distinct_posters_per_agent", "top_poster_share",
                      "pct_already_had", "own_side_share", "first_option_share"):
                self.assertIn(k, m)
        with open(update_index(tmp)) as f:
            idx = list(csv.DictReader(f))
        self.assertEqual({r["recommender"] for r in idx}, set(RECOMMENDERS))
        self.assertEqual({r["sim_version"] for r in idx}, {"v2"})
        out = compare(tmp)
        rows = self.rows_of(out / "comparison.csv")
        self.assertEqual([r["recommender"] for r in rows], ["random", "popular", "similar", "dissimilar"])
        self.assertTrue((out / "comparison.png").exists())

    def test_compare_ignores_runs_with_other_settings(self):
        from sim.analysis import analyze
        from sim.compare import compare
        tmp = tempfile.mkdtemp()
        for reco, n in [("random", 2), ("similar", 3), ("random", 3)]:
            analyze(Simulation(Config(llm="mock", recommender=reco, n_rounds=n, runs_dir=tmp), quiet=True).run())
        rows = self.rows_of(compare(tmp) / "comparison.csv")
        self.assertEqual({r["recommender"]: r["n_runs"] for r in rows}, {"random": "1", "similar": "1"})

    def test_compare_does_not_mix_popular_shares(self):
        from sim.analysis import analyze
        from sim.compare import compare
        tmp = tempfile.mkdtemp()
        for seed, share in [(1, 0.3), (2, 0.6)]:
            analyze(Simulation(Config(llm="mock", recommender="popular", popular_share=share, seed=seed,
                                      n_rounds=2, runs_dir=tmp), quiet=True).run())
        rows = self.rows_of(compare(tmp) / "comparison.csv")
        self.assertEqual([(r["n_runs"], r["seeds"]) for r in rows], [("1", "2")])

    @staticmethod
    def rows_of(p):
        with open(p, newline="") as f:
            return list(csv.DictReader(f))


if __name__ == "__main__":
    unittest.main()
