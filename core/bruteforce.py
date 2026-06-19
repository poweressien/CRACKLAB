"""
CRACKLAB — Brute Force Engine
Exhaustively tries every combination in a charset, increasing length each round,
until it finds a guess whose hash matches the target.
"""
import itertools
import time
from dataclasses import dataclass
from typing import Callable, Optional

from .hasher import Algo, check_guess


@dataclass
class CrackResult:
    found:        bool
    password:     Optional[str]
    attempts:     int
    elapsed_sec:  float
    method:       str

    @property
    def rate(self) -> float:
        return self.attempts / self.elapsed_sec if self.elapsed_sec > 0 else 0


def brute_force(
    target_hash: str,
    algo: Algo,
    charset: str,
    max_length: int,
    on_progress: Optional[Callable[[int, str, float], None]] = None,
    progress_every: int = 500,
) -> CrackResult:
    """
    Try every combination of `charset` from length 1 to max_length.
    on_progress(attempts, current_guess, elapsed) fires periodically.
    """
    start = time.perf_counter()
    attempts = 0

    for length in range(1, max_length + 1):
        for combo in itertools.product(charset, repeat=length):
            guess = "".join(combo)
            attempts += 1

            if attempts % progress_every == 0 and on_progress:
                on_progress(attempts, guess, time.perf_counter() - start)

            if check_guess(guess, target_hash, algo):
                elapsed = time.perf_counter() - start
                return CrackResult(
                    found=True, password=guess, attempts=attempts,
                    elapsed_sec=elapsed, method="brute-force",
                )

    elapsed = time.perf_counter() - start
    return CrackResult(
        found=False, password=None, attempts=attempts,
        elapsed_sec=elapsed, method="brute-force",
    )
