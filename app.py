#!/usr/bin/env python3
"""
CRACKLAB — Web App
Same engine as the CLI (core/), exposed through a browser UI instead of a terminal.
Attacks run in background threads; the frontend polls /api/attack/<job_id> for
live attempts/sec, just like the CLI's live panel.

Same boundaries as the CLI: no networking, no real targets, only ever cracks
a hash generated from a password typed into this session.
"""
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from core.hasher import Algo, ALGO_INFO, hash_password
from core.stats import CHARSETS, estimate_keyspace, estimate_crack_time, fmt_number, fmt_duration
from core.bruteforce import brute_force
from core.dictionary import dictionary_attack

app = Flask(__name__)
WORDLIST_PATH = Path(__file__).parent / "wordlists" / "common_passwords.txt"

# ── In-memory job store (single-user local tool — no DB needed) ────────────────
JOBS = {}
JOBS_LOCK = threading.Lock()

MAX_BRUTEFORCE_LENGTH = 8  # safety ceiling so a demo can't run for hours


def _update_job(job_id, **kwargs):
    with JOBS_LOCK:
        JOBS[job_id].update(kwargs)


# ── Pages ────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    algos = [
        {"value": a.value, "label": ALGO_INFO[a]["label"], "note": ALGO_INFO[a]["speed_note"]}
        for a in Algo
    ]
    charsets = [{"key": k, "size": len(v)} for k, v in CHARSETS.items()]
    return render_template("index.html", algos=algos, charsets=charsets,
                            max_length=MAX_BRUTEFORCE_LENGTH)


# ── Hash a test password ──────────────────────────────────────────────────────

@app.route("/api/hash", methods=["POST"])
def api_hash():
    body = request.get_json(force=True)
    password = (body.get("password") or "").strip()
    algo_val = body.get("algo", "md5")

    if not password:
        return jsonify({"error": "Password required"}), 400

    try:
        algo = Algo(algo_val)
    except ValueError:
        return jsonify({"error": "Unknown algorithm"}), 400

    target_hash = hash_password(password, algo)
    return jsonify({"hash": target_hash, "algo": algo.value})


# ── Keyspace math (no attack needed — pure calculation) ───────────────────────

@app.route("/api/keyspace")
def api_keyspace():
    charset_key = request.args.get("charset", "lower+digits")
    max_length  = int(request.args.get("max_length", 6))
    rate        = float(request.args.get("rate", 0)) or 1.0

    charset = CHARSETS.get(charset_key, CHARSETS["lower+digits"])
    estimate = estimate_keyspace(charset, max_length)

    rows = []
    for length in [max_length, max_length + 2, max_length + 4, max_length + 8, max_length + 12]:
        combos = sum(estimate.charset_size ** l for l in range(1, length + 1))
        crack_time = estimate_crack_time(combos, rate)
        rows.append({
            "length": length,
            "combos": combos,
            "combos_fmt": fmt_number(combos),
            "time_fmt": fmt_duration(crack_time),
        })

    return jsonify({
        "charset_size": estimate.charset_size,
        "total_combos": estimate.total_combos,
        "total_combos_fmt": fmt_number(estimate.total_combos),
        "worst_case_fmt": fmt_duration(estimate_crack_time(estimate.total_combos, rate)),
        "rows": rows,
    })


# ── Start an attack job ────────────────────────────────────────────────────────

@app.route("/api/attack", methods=["POST"])
def api_attack_start():
    body = request.get_json(force=True)

    target_hash = body.get("target_hash")
    algo_val    = body.get("algo")
    mode        = body.get("mode")  # "dictionary" | "bruteforce"

    if not target_hash or not algo_val or mode not in ("dictionary", "bruteforce"):
        return jsonify({"error": "Missing target_hash, algo, or mode"}), 400

    try:
        algo = Algo(algo_val)
    except ValueError:
        return jsonify({"error": "Unknown algorithm"}), 400

    job_id = str(uuid.uuid4())
    with JOBS_LOCK:
        JOBS[job_id] = {
            "status": "running", "attempts": 0, "current_guess": "",
            "elapsed": 0.0, "rate": 0.0, "found": False,
            "password": None, "method": mode,
        }

    def on_progress(attempts, guess, elapsed):
        rate = attempts / elapsed if elapsed > 0 else 0
        _update_job(job_id, attempts=attempts, current_guess=guess, elapsed=elapsed, rate=rate)

    def run_dictionary():
        result = dictionary_attack(target_hash, algo, WORDLIST_PATH, on_progress=on_progress)
        _update_job(
            job_id, status="done", attempts=result.attempts, elapsed=result.elapsed_sec,
            rate=result.rate, found=result.found, password=result.password,
        )

    def run_bruteforce():
        charset_key = body.get("charset", "lower+digits")
        max_length  = min(int(body.get("max_length", 6)), MAX_BRUTEFORCE_LENGTH)
        charset = CHARSETS.get(charset_key, CHARSETS["lower+digits"])

        result = brute_force(target_hash, algo, charset, max_length, on_progress=on_progress)
        _update_job(
            job_id, status="done", attempts=result.attempts, elapsed=result.elapsed_sec,
            rate=result.rate, found=result.found, password=result.password,
        )

    target_fn = run_dictionary if mode == "dictionary" else run_bruteforce
    threading.Thread(target=target_fn, daemon=True, name=f"attack-{job_id[:8]}").start()

    return jsonify({"job_id": job_id})


# ── Poll an attack job's progress ──────────────────────────────────────────────

@app.route("/api/attack/<job_id>")
def api_attack_status(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "Unknown job_id"}), 404
    return jsonify(job)


if __name__ == "__main__":
    print("\n  🔓 CRACKLAB Web — http://127.0.0.1:5000\n")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
