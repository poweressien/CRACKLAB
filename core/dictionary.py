"""
CRACKLAB — Dictionary Attack Engine
Tries a wordlist of common passwords plus realistic human mutations
(capitalization, trailing digits, leetspeak) before falling back to brute force.
This mirrors how real-world cracking tools prioritize likely guesses first.
"""
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Optional

from .hasher import Algo, check_guess
from .bruteforce import CrackResult

LEET_MAP = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"}


def _leetspeak(word: str) -> str:
    return "".join(LEET_MAP.get(c.lower(), c) for c in word)


def _mutations(word: str) -> Iterator[str]:
    """Yield common human variations of a base word."""
    seen = set()

    candidates = [
        word,
        word.lower(),
        word.capitalize(),
        word.upper(),
        _leetspeak(word),
        _leetspeak(word.capitalize()),
    ]

    # Trailing digits / common suffixes — the #1 human password habit
    suffixes = ["", "1", "12", "123", "1234", "!", "01", "2024", "2025"]
    base_forms = list(candidates)
    for base in base_forms:
        for suf in suffixes:
            candidates.append(base + suf)

    for c in candidates:
        if c not in seen:
            seen.add(c)
            yield c


def load_wordlist(path: Path) -> list[str]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return [line.strip() for line in f if line.strip()]


def dictionary_attack(
    target_hash: str,
    algo: Algo,
    wordlist_path: Path,
    on_progress: Optional[Callable[[int, str, float], None]] = None,
    progress_every: int = 50,
) -> CrackResult:
    start = time.perf_counter()
    attempts = 0

    words = load_wordlist(wordlist_path)

    for word in words:
        for guess in _mutations(word):
            attempts += 1

            if attempts % progress_every == 0 and on_progress:
                on_progress(attempts, guess, time.perf_counter() - start)

            if check_guess(guess, target_hash, algo):
                elapsed = time.perf_counter() - start
                return CrackResult(
                    found=True, password=guess, attempts=attempts,
                    elapsed_sec=elapsed, method="dictionary",
                )

    elapsed = time.perf_counter() - start
    return CrackResult(
        found=False, password=None, attempts=attempts,
        elapsed_sec=elapsed, method="dictionary",
    )
