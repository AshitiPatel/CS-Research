"""LLM backends + reply parsing + disk cache.

Backends (pick with --llm):
  mock    fake model for testing: small random nudges, no network, free
  ollama  local model through Ollama (free, no key)        default model qwen3:4b
  hf      Hugging Face Inference Providers (needs HF_TOKEN in .env)

All backends take a list of chat messages and return the raw reply text.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .config import QUESTIONS, Config

# HF default checked against router.huggingface.co/v1/models on 2026-11-26
# (Qwen3-8B wasn't offered there; Qwen3-14B is the closest in the same family).
DEFAULT_MODELS = {"mock": "mock", "ollama": "qwen3:4b", "hf": "Qwen/Qwen3-14B"}


# ---------------------------------------------------------------- parsing
def _json_object(raw: str) -> Tuple[Optional[dict], str]:
    """Find the JSON object in a reply. Return (object or None, error message)."""
    text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S).strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        return None, "no JSON object found"
    try:
        return json.loads(m.group(0)), ""
    except json.JSONDecodeError as e:
        return None, f"bad JSON: {e}"


def parse_choice(raw: str, n_options: int) -> Tuple[Optional[int], str, str]:
    """Tweet choice. Return (number 1..n_options or None, reason, error message)."""
    obj, err = _json_object(raw)
    if obj is None:
        return None, "", err
    v = obj.get("choice")
    if isinstance(v, str) and re.fullmatch(r"\s*\d+\s*", v):
        v = int(v)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v):
        return None, "", f"'choice' is not a whole number: {v!r}"
    if not 1 <= v <= n_options:
        return None, "", f"'choice' not in the list: {v}"
    return int(v), str(obj.get("reason", "")).strip(), ""


def parse_reply(raw: str) -> Tuple[Optional[Dict[str, int]], str, str]:
    """Score update. Return (scores or None, reason, error message)."""
    obj, err = _json_object(raw)
    if obj is None:
        return None, "", err
    scores = {}
    for q in QUESTIONS:
        if q not in obj:
            return None, "", f"missing key '{q}'"
        v = obj[q]
        if isinstance(v, str) and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", v):
            v = float(v)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None, "", f"'{q}' is not a number: {v!r}"
        if v != int(v):
            v = round(v)
        v = int(v)
        if not 0 <= v <= 100:
            return None, "", f"'{q}' out of range: {v}"
        scores[q] = v
    reason = str(obj.get("reason", "")).strip()
    return scores, reason, ""


# ---------------------------------------------------------------- backends
class MockLLM:
    """Pretends to be a model. Tweets a random option; on a read, moves the evidence's
    question a bit toward the item's implied_position, plus small noise on every question."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.rng = random.Random(cfg.seed + 999_983)  # separate from the sim's rng

    def chat(self, messages: List[Dict[str, str]], seed: int, hint: dict) -> str:
        if self.rng.random() < self.cfg.mock_fail_rate:
            return "Hmm, I think the algae seems fine."  # unparseable on purpose
        if "n_options" in hint:
            return json.dumps({"reason": "mock: random pick",
                               "choice": self.rng.randint(1, hint["n_options"])})
        scores, ev = hint["scores"], hint["evidence"]
        out = {"reason": f"mock: nudged toward {ev.implied_position} on {ev.decision}"}
        for q in QUESTIONS:
            s = scores[q]
            if q == ev.decision:
                s += 0.3 * (ev.implied_position - s) + self.rng.randint(-3, 3)
            else:
                s += self.rng.choice([0, 0, 0, -1, 1])
            out[q] = int(max(0, min(100, round(s))))
        return json.dumps(out)


class OllamaLLM:
    def __init__(self, cfg: Config):
        import requests  # imported here so mock runs need nothing extra
        self.requests = requests
        self.cfg = cfg

    def chat(self, messages, seed, hint) -> str:
        body = {
            "model": self.cfg.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "think": self.cfg.think,
            "options": {"temperature": self.cfg.temperature,
                        "num_predict": self.cfg.max_tokens, "seed": seed,
                        "num_ctx": self.cfg.num_ctx},
        }
        r = self.requests.post(f"{self.cfg.ollama_url}/api/chat", json=body,
                               timeout=self.cfg.request_timeout_s)
        if r.status_code != 200:
            raise RuntimeError(f"Ollama error {r.status_code}: {r.text[:300]}")
        data = r.json()
        self.last_prompt_tokens = data.get("prompt_eval_count")
        return data["message"]["content"]


class HuggingFaceLLM:
    URL = "https://router.huggingface.co/v1/chat/completions"

    def __init__(self, cfg: Config):
        import requests
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
        self.token = os.environ.get("HF_TOKEN", "").strip()
        if not self.token:
            raise RuntimeError("HF_TOKEN not set. Put HF_TOKEN=hf_... in the .env file.")
        self.requests = requests
        self.cfg = cfg

    def chat(self, messages, seed, hint) -> str:
        msgs = [dict(m) for m in messages]
        if not self.cfg.think and "qwen3" in self.cfg.model.lower():
            msgs[0]["content"] += "\n/no_think"   # Qwen3 switch to skip "thinking"
        body = {"model": self.cfg.model, "messages": msgs,
                "temperature": self.cfg.temperature,
                "max_tokens": self.cfg.max_tokens, "seed": seed}
        for attempt in range(4):  # retry on rate limits / server hiccups
            r = self.requests.post(self.URL, json=body, timeout=self.cfg.request_timeout_s,
                                   headers={"Authorization": f"Bearer {self.token}"})
            if r.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code != 200:
                # never print the token; only the server's message
                raise RuntimeError(f"Hugging Face error {r.status_code}: {r.text[:300]}")
            return r.json()["choices"][0]["message"]["content"] or ""
        raise RuntimeError("Hugging Face: too many retries")


# ---------------------------------------------------------------- wrapper
class LLMClient:
    """Adds a disk cache (same prompt + settings -> same saved answer) and timing."""

    def __init__(self, cfg: Config):
        if not cfg.model:
            cfg.model = DEFAULT_MODELS[cfg.llm]
        self.cfg = cfg
        self.backend = {"mock": MockLLM, "ollama": OllamaLLM, "hf": HuggingFaceLLM}[cfg.llm](cfg)
        self.cache_dir = Path(cfg.cache_dir) / cfg.llm
        self.use_cache = cfg.use_cache and cfg.llm != "mock"
        if self.use_cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key(self, messages, seed) -> str:
        blob = json.dumps({"llm": self.cfg.llm, "model": self.cfg.model,
                           "t": self.cfg.temperature, "max": self.cfg.max_tokens,
                           "think": self.cfg.think, "seed": seed, "m": messages},
                          sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()

    def chat(self, messages, seed: int, hint: dict) -> Tuple[str, bool, float]:
        """Return (raw reply, cache_hit, seconds)."""
        t0 = time.time()
        self.last_prompt_tokens = None
        path = self.cache_dir / f"{self._key(messages, seed)}.json" if self.use_cache else None
        if path is not None and path.exists():
            saved = json.loads(path.read_text())
            self.last_prompt_tokens = saved.get("prompt_tokens")
            return saved["raw"], True, time.time() - t0
        raw = self.backend.chat(messages, seed, hint)
        self.last_prompt_tokens = getattr(self.backend, "last_prompt_tokens", None)
        if path is not None:
            # write to a temporary file, then rename: another run reading the cache at the
            # same moment never sees a half-written file
            tmp = path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps({"raw": raw, "prompt_tokens": self.last_prompt_tokens}))
            os.replace(tmp, path)
        return raw, False, time.time() - t0
