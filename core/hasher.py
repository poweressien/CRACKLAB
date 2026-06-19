"""
CRACKLAB — Hasher
Wraps multiple hash algorithms so we can demonstrate WHY some are
crackable in seconds (MD5/SHA) and others resist brute force by design (bcrypt).
"""
import hashlib
from enum import Enum

import bcrypt


class Algo(str, Enum):
    MD5    = "md5"
    SHA1   = "sha1"
    SHA256 = "sha256"
    BCRYPT = "bcrypt"


# Rough relative speed notes (attempts/sec on typical CPU, single thread)
ALGO_INFO = {
    Algo.MD5:    {"label": "MD5",     "speed_note": "~5-10M guesses/sec — broken for password storage"},
    Algo.SHA1:   {"label": "SHA-1",   "speed_note": "~3-7M guesses/sec — also too fast for passwords"},
    Algo.SHA256: {"label": "SHA-256", "speed_note": "~2-5M guesses/sec — fast hash, bad for passwords"},
    Algo.BCRYPT: {"label": "bcrypt",  "speed_note": "~10-50 guesses/sec — deliberately slow, designed for passwords"},
}


def hash_password(password: str, algo: Algo) -> str:
    """Hash a plaintext password. Returns hex digest (or bcrypt hash string)."""
    pw_bytes = password.encode("utf-8")

    if algo == Algo.MD5:
        return hashlib.md5(pw_bytes).hexdigest()
    if algo == Algo.SHA1:
        return hashlib.sha1(pw_bytes).hexdigest()
    if algo == Algo.SHA256:
        return hashlib.sha256(pw_bytes).hexdigest()
    if algo == Algo.BCRYPT:
        # Lower rounds (8) than production (12+) so the demo doesn't take forever,
        # while still being orders of magnitude slower than MD5/SHA.
        return bcrypt.hashpw(pw_bytes, bcrypt.gensalt(rounds=8)).decode("utf-8")

    raise ValueError(f"Unknown algorithm: {algo}")


def check_guess(guess: str, target_hash: str, algo: Algo) -> bool:
    """Return True if `guess`, when hashed, matches target_hash."""
    guess_bytes = guess.encode("utf-8")

    if algo == Algo.BCRYPT:
        try:
            return bcrypt.checkpw(guess_bytes, target_hash.encode("utf-8"))
        except ValueError:
            return False

    return hash_password(guess, algo) == target_hash
