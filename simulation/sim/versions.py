"""Version fingerprints, so runs made with different prompts / bank / world / code
are never confused later. A fingerprint is the first 10 characters of a SHA-256 hash:
same text -> same fingerprint; any edit -> a different one."""
from __future__ import annotations

import hashlib
import platform
from pathlib import Path

from . import prompts


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


def file_fingerprint(path) -> str:
    return fingerprint(Path(path).read_text(encoding="utf-8"))


def prompt_templates_text() -> str:
    """All prompt wording in one string (also saved per run as prompt_templates.txt)."""
    parts = [("SYSTEM_TEMPLATE", prompts.SYSTEM_TEMPLATE), ("SETUP_TEMPLATE", prompts.SETUP_TEMPLATE),
             ("READ_TEMPLATE", prompts.READ_TEMPLATE), ("SCORE_FORMAT", prompts.SCORE_FORMAT),
             ("POSTED_TEMPLATE", prompts.POSTED_TEMPLATE), ("RETRY_SUFFIX", prompts.RETRY_SUFFIX),
             ("GOAL", prompts.GOAL), ("TWEET_TEMPLATE", prompts.TWEET_TEMPLATE),
             ("TWEET_RETRY_SUFFIX", prompts.TWEET_RETRY_SUFFIX)]
    return "\n\n".join(f"===== {name} =====\n{text}" for name, text in parts)


def code_fingerprint() -> str:
    sim_dir = Path(__file__).resolve().parent
    return fingerprint("".join(p.read_text(encoding="utf-8") for p in sorted(sim_dir.glob("*.py"))))


def ollama_version(url: str) -> str:
    try:
        import requests
        return requests.get(f"{url}/api/version", timeout=5).json().get("version", "?")
    except Exception:
        return "unreachable"


def collect(cfg) -> dict:
    info = {
        "prompt_templates_hash": fingerprint(prompt_templates_text()),
        "bank_hash": file_fingerprint(cfg.bank_path),
        "world_hash": file_fingerprint(cfg.world_path),
        "code_hash": code_fingerprint(),
        "python_version": platform.python_version(),
    }
    if cfg.llm == "ollama":
        info["ollama_version"] = ollama_version(cfg.ollama_url)
    return info
