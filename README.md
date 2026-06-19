# 🔓 CRACKLAB — Brute Force & Dictionary Attack Demo

An educational CLI tool that demonstrates **how password cracking actually
works** — using a password YOU choose, hashed locally on YOUR machine. No
networking, no real targets, no login forms. Just the core mechanics that
power tools like John the Ripper and Hashcat.

> Built to answer one question honestly: *why does "password123" get cracked
> in milliseconds while a 16-character random string would outlast the sun?*

---

## How real password cracking works

Attackers almost never see your plaintext password. They see a **hash** —
usually from a breached database. Cracking = guessing strings, hashing each
guess, and checking if it matches the target hash.

```
target_hash = hash("yourpassword")     ← what a "leaked" database has

guess = "123456"   → hash(guess) → compare to target_hash → ❌
guess = "password" → hash(guess) → compare to target_hash → ❌
guess = "qwerty99"  → hash(guess) → compare to target_hash → ✅ MATCH
```

CRACKLAB simulates exactly this: you set a test password, it gets hashed,
and the tool tries to crack **only the hash** — same as a real attacker.

---

## Two attack strategies, both implemented

**1. Dictionary attack** (`core/dictionary.py`)
Tries ~150 common breached passwords first, plus realistic human mutations:
- Capitalization (`password` → `Password`)
- Leetspeak (`password` → `p455w0rd`)
- Trailing digits (`password` → `password123`, `password2024`)

This is why "Sunshine2024!" feels strong but cracks almost instantly —
humans are predictable.

**2. Brute force** (`core/bruteforce.py`)
Exhaustively tries every character combination in a charset, increasing
length each round. Slower, but guaranteed to find anything within the
tested keyspace.

---

## The actual lesson: hash speed + length = security

| Algorithm | Speed | Why |
|---|---|---|
| MD5 / SHA-1 / SHA-256 | Millions of guesses/sec | Designed to be **fast** — wrong tool for passwords |
| bcrypt | Tens of guesses/sec | Deliberately **slow** — built specifically to resist this attack |

Run the same brute force against an MD5 hash vs a bcrypt hash and watch the
guesses/sec drop by 5+ orders of magnitude. That's not a bug — that's
bcrypt's entire design goal.

The tool also shows a **keyspace table** at the end of every brute-force
run: same charset, same measured speed, but at length+8 the "worst case"
time jumps from seconds to thousands of years. That's combinatorial
explosion — the actual reason long passwords work.

---

## Install & Run

```bash
pip install -r requirements.txt
python main.py
```

Walk through the prompts:
1. Pick a hash algorithm (try MD5 first, then bcrypt to feel the difference)
2. Set a test password — try `password1` first, then something like `xK9#mZq2!`
3. Choose dictionary, brute force, or both
4. Watch it crack (or not)

---

## Project structure

```
cracklab/
├── core/
│   ├── hasher.py       # MD5/SHA1/SHA256/bcrypt hashing + verification
│   ├── bruteforce.py   # exhaustive keyspace search
│   ├── dictionary.py   # wordlist + mutation attack
│   └── stats.py        # keyspace math, time/number formatting
├── wordlists/
│   └── common_passwords.txt
├── main.py             # interactive CLI
└── requirements.txt
```

---

## Boundaries (by design, not as an afterthought)

- **No networking.** Nothing in this tool can target a remote login, API, or service.
- **No real targets.** It only ever cracks a hash generated from a password you typed in, in this session.
- **Max brute-force length is capped at 8** in the CLI to keep demos fast and intentional — not because longer is impossible, but because the keyspace table makes the point better than a multi-day script run would.

This is the same category of exercise taught in every intro security
course: understand the attack by running it against yourself, not someone
else.

---

## Push to GitHub

```bash
cd cracklab
git init
git add .
git commit -m "CRACKLAB: brute force & dictionary attack demo"
git branch -M main
git remote add origin https://github.com/poweressien/cracklab.git
git push -u origin main
```

---

## License
MIT
