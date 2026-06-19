#!/usr/bin/env python3
"""
CRACKLAB — Brute Force & Dictionary Attack Demo
Educational tool: set a test password, we hash it (simulating a leaked hash),
then crack ONLY the hash — exactly how real attackers (and real pentesters) operate.

NOTE: This only ever operates on a password YOU set, hashed locally.
It has no networking, no login-form targeting, no real-world attack capability.
It is a teaching tool about keyspace, entropy, and hash speed.
"""
import sys
import time
from pathlib import Path

import click
from rich.console import Console
from rich.live    import Live
from rich.panel   import Panel
from rich.table   import Table
from rich.prompt  import Prompt, Confirm
from rich         import box

from core.hasher     import Algo, ALGO_INFO, hash_password
from core.stats      import CHARSETS, estimate_keyspace, estimate_crack_time, fmt_number, fmt_duration
from core.bruteforce import brute_force
from core.dictionary import dictionary_attack

console = Console()
WORDLIST_PATH = Path(__file__).parent / "wordlists" / "common_passwords.txt"


# ── Banner ─────────────────────────────────────────────────────────────────────

def show_banner():
    console.print()
    console.print(Panel(
        "[bold]Set a test password. We hash it locally (simulating a leaked hash),\n"
        "then crack [bold red]only the hash[/bold red] — same way real attackers and pentesters work.[/bold]\n\n"
        "[dim]No networking. No real targets. Your own password, your own machine.[/dim]",
        title="[bold green]🔓 CRACKLAB[/bold green] [dim]— Brute Force & Dictionary Attack Demo[/dim]",
        border_style="green",
        padding=(1, 2),
    ))
    console.print()


# ── Step 1: choose algorithm ───────────────────────────────────────────────────

def choose_algo() -> Algo:
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold dim")
    table.add_column("#")
    table.add_column("Algorithm")
    table.add_column("Speed (this matters a LOT)")

    options = list(Algo)
    for i, algo in enumerate(options, 1):
        info = ALGO_INFO[algo]
        table.add_row(str(i), info["label"], info["speed_note"])

    console.print(table)
    choice = Prompt.ask(
        "\n[bold]Pick a hash algorithm[/bold]",
        choices=[str(i) for i in range(1, len(options) + 1)],
        default="1",
    )
    return options[int(choice) - 1]


# ── Step 2: get test password ──────────────────────────────────────────────────

def get_test_password() -> str:
    pw = Prompt.ask(
        "\n[bold]Set a test password[/bold] [dim](try something weak first, e.g. 'password1')[/dim]",
        password=False,
    )
    return pw or "password1"


# ── Step 3: choose attack mode ─────────────────────────────────────────────────

def choose_mode() -> str:
    console.print()
    console.print("[bold]Attack mode:[/bold]")
    console.print("  [cyan]1[/cyan]  Dictionary attack  [dim](tries common passwords + human-like mutations first)[/dim]")
    console.print("  [cyan]2[/cyan]  Brute force        [dim](tries every character combination — shows raw keyspace math)[/dim]")
    console.print("  [cyan]3[/cyan]  Both                [dim](dictionary first, brute force if it fails)[/dim]")
    choice = Prompt.ask("Choose", choices=["1", "2", "3"], default="3")
    return {"1": "dictionary", "2": "bruteforce", "3": "both"}[choice]


# ── Step 4: brute-force config ─────────────────────────────────────────────────

def choose_charset() -> tuple[str, str]:
    console.print()
    console.print("[bold]Charset for brute force:[/bold]")
    keys = list(CHARSETS.keys())
    for i, k in enumerate(keys, 1):
        console.print(f"  [cyan]{i}[/cyan]  {k}  [dim]({len(CHARSETS[k])} chars)[/dim]")
    choice = Prompt.ask("Choose", choices=[str(i) for i in range(1, len(keys)+1)], default="2")
    key = keys[int(choice) - 1]
    return key, CHARSETS[key]


def choose_max_length() -> int:
    val = Prompt.ask("\n[bold]Max length to brute-force[/bold] [dim](keyspace grows FAST — 6 is usually plenty for a demo)[/dim]", default="6")
    try:
        return max(1, min(int(val), 8))  # hard ceiling so the demo can't run forever
    except ValueError:
        return 6


# ── Live progress display ──────────────────────────────────────────────────────

def make_progress_panel(method: str, attempts: int, current_guess: str, elapsed: float) -> Panel:
    rate = attempts / elapsed if elapsed > 0 else 0
    body = (
        f"[bold]Method:[/bold]     {method}\n"
        f"[bold]Attempts:[/bold]   {attempts:,}\n"
        f"[bold]Rate:[/bold]       {rate:,.0f} guesses/sec\n"
        f"[bold]Elapsed:[/bold]    {elapsed:.1f}s\n"
        f"[bold]Trying:[/bold]     [dim]{current_guess}[/dim]"
    )
    return Panel(body, title="[yellow]⚙ Cracking in progress…[/yellow]", border_style="yellow")


# ── Result display ──────────────────────────────────────────────────────────────

def show_result(result, target_password: str):
    console.print()
    if result.found:
        console.print(Panel(
            f"[bold green]✅ CRACKED[/bold green]\n\n"
            f"[bold]Password:[/bold]   {result.password}\n"
            f"[bold]Method:[/bold]     {result.method}\n"
            f"[bold]Attempts:[/bold]   {result.attempts:,}\n"
            f"[bold]Time:[/bold]       {result.elapsed_sec:.3f}s\n"
            f"[bold]Rate:[/bold]       {result.rate:,.0f} guesses/sec",
            border_style="green",
            title="Result",
        ))
        if result.elapsed_sec < 1:
            console.print(
                f"\n[bold red]⚠  That took under a second.[/bold red] "
                f"'{target_password}' is a [bold]very weak[/bold] password.\n"
            )
    else:
        console.print(Panel(
            f"[bold]❌ NOT CRACKED[/bold]\n\n"
            f"[bold]Method:[/bold]     {result.method}\n"
            f"[bold]Attempts:[/bold]   {result.attempts:,}\n"
            f"[bold]Time:[/bold]       {result.elapsed_sec:.1f}s",
            border_style="red",
            title="Result",
        ))
        console.print(
            f"\n[bold green]✅ Good sign[/bold green] — '{target_password}' resisted this attack "
            f"within the tested keyspace/wordlist.\n"
        )


# ── Keyspace math display (the actual lesson) ──────────────────────────────────

def show_keyspace_lesson(charset: str, max_length: int, measured_rate: float):
    estimate = estimate_keyspace(charset, max_length)
    console.print()
    console.print(Panel(
        f"[bold]Charset size:[/bold]      {estimate.charset_size} characters\n"
        f"[bold]Max length tested:[/bold] {max_length}\n"
        f"[bold]Total combinations:[/bold] {fmt_number(estimate.total_combos)} ({estimate.total_combos:,})\n\n"
        f"[dim]At the rate this demo just measured ({measured_rate:,.0f} guesses/sec):[/dim]\n"
        f"[bold]Worst-case crack time:[/bold] {fmt_duration(estimate_crack_time(estimate.total_combos, measured_rate))}",
        title="📐 The Math",
        border_style="cyan",
    ))

    # Show what happens if password were longer — the actual teaching moment
    console.print("\n[bold]What if the password were longer?[/bold] [dim](same charset, same speed)[/dim]")
    table = Table(box=box.SIMPLE)
    table.add_column("Length")
    table.add_column("Combinations")
    table.add_column("Worst-case time")
    for length in [max_length, max_length + 2, max_length + 4, max_length + 8, max_length + 12]:
        combos = sum(estimate.charset_size ** l for l in range(1, length + 1))
        crack_time = estimate_crack_time(combos, measured_rate) if measured_rate > 0 else float('inf')
        table.add_row(str(length), fmt_number(combos), fmt_duration(crack_time))
    console.print(table)


# ── Main flow ────────────────────────────────────────────────────────────────────

@click.command()
def main():
    show_banner()

    algo = choose_algo()
    target_password = get_test_password()

    console.print(f"\n[dim]Hashing '{target_password}' with {ALGO_INFO[algo]['label']}…[/dim]")
    target_hash = hash_password(target_password, algo)
    console.print(f"[dim]Hash:[/dim] [bold]{target_hash}[/bold]\n")

    mode = choose_mode()

    measured_rate = 0
    result = None

    # ── Dictionary phase ──────────────────────────────────────────────────────
    if mode in ("dictionary", "both"):
        console.print("\n[bold cyan]── Phase 1: Dictionary Attack ──[/bold cyan]")
        last = {"attempts": 0, "guess": "", "elapsed": 0.0}

        def on_progress(attempts, guess, elapsed):
            last.update(attempts=attempts, guess=guess, elapsed=elapsed)

        with console.status("[yellow]Trying common passwords + mutations…[/yellow]"):
            result = dictionary_attack(target_hash, algo, WORDLIST_PATH, on_progress=on_progress)

        measured_rate = result.rate
        show_result(result, target_password)

        if result.found or mode == "dictionary":
            return

    # ── Brute force phase ─────────────────────────────────────────────────────
    if mode in ("bruteforce", "both"):
        console.print("\n[bold cyan]── Phase 2: Brute Force ──[/bold cyan]")
        charset_key, charset = choose_charset()
        max_length = choose_max_length()

        estimate = estimate_keyspace(charset, max_length)
        console.print(
            f"\n[dim]Keyspace: {fmt_number(estimate.total_combos)} possible combinations "
            f"(charset='{charset_key}', max_length={max_length})[/dim]"
        )
        if not Confirm.ask("Proceed?", default=True):
            return

        last = {"attempts": 0, "guess": "", "elapsed": 0.0}

        def on_progress(attempts, guess, elapsed):
            last.update(attempts=attempts, guess=guess, elapsed=elapsed)

        with Live(make_progress_panel("brute-force", 0, "", 0), console=console, refresh_per_second=8) as live:
            import threading
            done = {"result": None}

            def run():
                done["result"] = brute_force(
                    target_hash, algo, charset, max_length, on_progress=on_progress
                )

            t = threading.Thread(target=run, daemon=True)
            t.start()
            while t.is_alive():
                live.update(make_progress_panel("brute-force", last["attempts"], last["guess"], last["elapsed"]))
                time.sleep(0.1)
            t.join()
            result = done["result"]

        measured_rate = result.rate
        show_result(result, target_password)
        show_keyspace_lesson(charset, max_length, measured_rate or 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[dim]Stopped.[/dim]")
        sys.exit(0)
