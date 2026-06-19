"""
CRACKLAB — Stats & Keyspace Math
The numbers that make brute force "click" — keyspace size, and how long
exhausting it would take at a given guess rate.
"""
from dataclasses import dataclass

CHARSETS = {
    "lower":        "abcdefghijklmnopqrstuvwxyz",
    "lower+digits": "abcdefghijklmnopqrstuvwxyz0123456789",
    "mixed":        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    "full":         "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()-_=+",
}


@dataclass
class KeyspaceEstimate:
    charset_size: int
    max_length:   int
    total_combos: int

    def combos_up_to(self, length: int) -> int:
        """Total guesses needed to exhaust all lengths 1..length."""
        return sum(self.charset_size ** l for l in range(1, length + 1))


def estimate_keyspace(charset: str, max_length: int) -> KeyspaceEstimate:
    size = len(charset)
    total = sum(size ** l for l in range(1, max_length + 1))
    return KeyspaceEstimate(charset_size=size, max_length=max_length, total_combos=total)


def fmt_number(n: int) -> str:
    """Human-readable large number (e.g. 1.2 trillion)."""
    if n < 1_000:
        return str(n)
    units = [
        (1_000_000_000_000_000_000, "quintillion"),
        (1_000_000_000_000_000,     "quadrillion"),
        (1_000_000_000_000,         "trillion"),
        (1_000_000_000,             "billion"),
        (1_000_000,                 "million"),
        (1_000,                     "thousand"),
    ]
    # Beyond named units, fall back to scientific notation rather than
    # an unreadable number like "8186051.43 quintillion"
    if n >= 1_000 * units[0][0]:
        return f"{n:.2e}"
    for divisor, name in units:
        if n >= divisor:
            return f"{n / divisor:.2f} {name}"
    return str(n)


def fmt_duration(seconds: float) -> str:
    """Human-readable duration, scales up to years/centuries."""
    if seconds < 60:
        return f"{seconds:.1f} sec"
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.1f} min"
    hours = minutes / 60
    if hours < 24:
        return f"{hours:.1f} hrs"
    days = hours / 24
    if days < 365:
        return f"{days:.1f} days"
    years = days / 365
    if years < 1000:
        return f"{years:.1f} years"
    if years < 1_000_000:
        return f"{years/1000:.1f}K years"
    if years < 1_000_000_000:
        return f"{years/1_000_000:.1f}M years"
    if years < 1_000_000_000_000:
        return f"{years/1_000_000_000:.1f}B years"
    return f"{years:.2e} years"


def estimate_crack_time(total_combos: int, guesses_per_sec: float) -> float:
    """Worst-case seconds to exhaust the keyspace at a given guess rate."""
    if guesses_per_sec <= 0:
        return float("inf")
    return total_combos / guesses_per_sec
