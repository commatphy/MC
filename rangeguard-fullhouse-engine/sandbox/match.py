"""
Fullhouse Match Orchestrator
Runs a multi-hand match between N bots (2-9).

Dev mode (USE_DOCKER=false):  bots run as local subprocesses via runner.py
Prod mode (USE_DOCKER=true):  bots run in isolated Docker containers

Submission formats supported (auto-detected from path):
  - bot.py         single-file bot (legacy)
  - bot/           directory containing bot.py + optional data/
  - bot.zip        archive containing bot.py at root + optional data/

The game engine is pure Python — this file handles all I/O and process management.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from engine.game import PokerEngine, STARTING_STACK

RUNNER_PATH    = Path(__file__).parent / "runner.py"
SANDBOX_IMAGE  = os.environ.get("SANDBOX_IMAGE", "fullhouse-sandbox:latest")
USE_DOCKER     = os.environ.get("USE_DOCKER", "false").lower() == "true"
ACTION_TIMEOUT = int(os.environ.get("ACTION_TIMEOUT", "2"))

# Resource limits enforced at the container level. Bumped from 256 -> 768 MB
# in May 2026 to accommodate optional /bot/data/ payloads (CFR blueprints,
# NN weights, lookup tables) that bots load at module-import time.
CONTAINER_MEMORY     = os.environ.get("BOT_MEMORY", "768m")
CONTAINER_CPUS       = os.environ.get("BOT_CPUS",   "0.5")
CONTAINER_TMPFS_SIZE = os.environ.get("BOT_TMPFS",  "20m")

# Per-match rolling action log exposed to bots in state["match_action_log"].
# Lets bots build cross-hand opponent models within a match.
MATCH_LOG_MAX_ENTRIES = 200


# ---------------------------------------------------------------------------
# Bot mount preparation
# ---------------------------------------------------------------------------

def _prepare_bot_mount(bot_path):
    """Returns (mount_src, cleanup_dir).
    Accepts: directory, .zip archive (extracted into tempdir), or .py file (legacy, copied into tempdir).
    """
    p = os.path.abspath(bot_path)

    if os.path.isdir(p):
        return p, None

    if p.endswith(".zip") and os.path.isfile(p):
        tmpdir = tempfile.mkdtemp(prefix="fhbot_")
        with zipfile.ZipFile(p) as zf:
            for member in zf.infolist():
                name = member.filename
                if name.startswith("/") or name.startswith("\\"):
                    shutil.rmtree(tmpdir, ignore_errors=True)
                    raise ValueError("Unsafe zip path (absolute): " + repr(name))
                norm = os.path.normpath(os.path.join(tmpdir, name))
                if not norm.startswith(tmpdir + os.sep) and norm != tmpdir:
                    shutil.rmtree(tmpdir, ignore_errors=True)
                    raise ValueError("Unsafe zip path (traversal): " + repr(name))
                if (member.external_attr >> 16) & 0o170000 == 0o120000:
                    shutil.rmtree(tmpdir, ignore_errors=True)
                    raise ValueError("Unsafe zip path (symlink): " + repr(name))
            zf.extractall(tmpdir)
        if not os.path.isfile(os.path.join(tmpdir, "bot.py")):
            shutil.rmtree(tmpdir, ignore_errors=True)
            raise ValueError("Zip archive must contain bot.py at the root")
        return tmpdir, tmpdir

    if p.endswith(".py") and os.path.isfile(p):
        tmpdir = tempfile.mkdtemp(prefix="fhbot_")
        shutil.copy(p, os.path.join(tmpdir, "bot.py"))
        return tmpdir, tmpdir

    raise ValueError("Unsupported bot path (must be .py, .zip, or directory): " + repr(p))


# ---------------------------------------------------------------------------
# Bot process wrapper
# ---------------------------------------------------------------------------

class BotProcess:
    """Wraps one bot in a subprocess or Docker container.
    Communication: newline-delimited JSON over stdin/stdout.
    """

    def __init__(self, bot_id, bot_path):
        self.bot_id   = bot_id
        self.bot_path = bot_path
        self.errors   = []
        self._cleanup_dir = None

        try:
            self._mount_src, self._cleanup_dir = _prepare_bot_mount(bot_path)
        except Exception as e:
            self.errors.append("mount_prep_failed: " + str(e))
            self._proc = None
            return

        self._proc = self._start()

    def _start(self):
        container_bot_py = "/bot/bot.py"

        if USE_DOCKER:
            cmd = [
                "docker", "run",
                "--rm",
                "-i",
                "--network", "none",
                "--memory",  CONTAINER_MEMORY,
                "--memory-swap", CONTAINER_MEMORY,
                "--cpus",    CONTAINER_CPUS,
                "--read-only",
                "--no-new-privileges",
                "--user",    "1000:1000",
                "--tmpfs",   "/tmp:size=" + CONTAINER_TMPFS_SIZE,
                "-v",        self._mount_src + ":/bot:ro",
                "-e",        "ACTION_TIMEOUT=" + str(ACTION_TIMEOUT),
                "-e",        "BOT_PATH=" + container_bot_py,
                "-e",        "BOT_DATA_DIR=/bot/data",
                SANDBOX_IMAGE,
            ]
        else:
            cmd = [sys.executable, "-u", str(RUNNER_PATH)]

        host_bot_py = os.path.join(self._mount_src, "bot.py")
        env = {
            **os.environ,
            "BOT_PATH":       container_bot_py if USE_DOCKER else host_bot_py,
            "BOT_DATA_DIR":   "/bot/data" if USE_DOCKER else os.path.join(self._mount_src, "data"),
            "ACTION_TIMEOUT": str(ACTION_TIMEOUT),
        }

        return subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )

    def act(self, game_state):
        if self._proc is None:
            return {"action": "fold", "error": "no_process"}
        try:
            self._proc.stdin.write(json.dumps(game_state) + "\n")
            self._proc.stdin.flush()
            line = self._proc.stdout.readline()
            if not line:
                raise EOFError("Bot process died")
            action = json.loads(line.strip())
            if "error" in action:
                self.errors.append(action["error"])
            return action
        except Exception as e:
            self.errors.append(str(e))
            return {"action": "fold", "error": str(e)}

    def warmup(self):
        """One-shot 'wake up the bot before hand 1' call.

        Bots that load CFR blueprints, NN weights, or large lookup tables
        at module-import time can take 10-30s to do their first decision.
        Without this they would blow through the 2s/action timeout on
        hand 1 and auto-fold for free. The runner gives this call a
        longer alarm (see WARMUP_TIMEOUT in runner.py) and we discard
        the response — its only purpose is to let imports finish.
        """
        if self._proc is None:
            return
        try:
            self._proc.stdin.write(json.dumps({"type": "warmup"}) + "\n")
            self._proc.stdin.flush()
            self._proc.stdout.readline()  # discard
        except Exception as e:
            self.errors.append("warmup_failed: " + str(e))

    def stderr_lines(self):
        lines = []
        if self._proc is None:
            return lines
        try:
            self._proc.stderr.flush()
        except Exception:
            pass
        return lines

    def stop(self):
        if self._proc is not None:
            try:
                self._proc.stdin.close()
            except Exception:
                pass
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        if self._cleanup_dir and os.path.isdir(self._cleanup_dir):
            shutil.rmtree(self._cleanup_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Match runner
# ---------------------------------------------------------------------------

def _inject_match_log(state, match_log):
    if state.get("type") == "action_request":
        state["match_action_log"] = match_log[-MATCH_LOG_MAX_ENTRIES:]
    return state


def run_match(match_id, bot_paths, n_hands=400, verbose=False, seed=None):
    bot_ids = list(bot_paths.keys())
    n = len(bot_ids)
    assert 2 <= n <= 9, "Need 2-9 bots, got " + str(n)

    procs   = {bid: BotProcess(bid, path) for bid, path in bot_paths.items()}
    stacks  = {bid: STARTING_STACK for bid in bot_ids}
    hand_log = []
    match_action_log = []
    dealer = 0
    start_ts = time.time()

    # Warm-up: give every bot one untimed-by-2s call so they can finish
    # heavy imports / lookup-table loads before hand 1.
    for p in procs.values():
        p.warmup()

    try:
        for hand_num in range(n_hands):
            alive = [bid for bid in bot_ids if stacks[bid] > 0]
            if len(alive) < 2:
                break

            hand_id = match_id + "_h" + str(hand_num).zfill(4)
            hand_seed = (seed * 1000003 + hand_num) if seed is not None else None
            engine = PokerEngine(
                hand_id        = hand_id,
                bot_ids        = alive,
                dealer_seat    = dealer % len(alive),
                starting_stacks= {bid: stacks[bid] for bid in alive},
                seed           = hand_seed,
            )

            result = _play_hand(engine, procs, alive, match_action_log, hand_num, verbose)
            hand_log.append({"hand_num": hand_num, "hand_id": hand_id, **result})

            for bid, s in result["final_stacks"].items():
                stacks[bid] = s

            dealer += 1

            if verbose and hand_num % 25 == 0:
                _print_stacks(hand_num, n_hands, stacks)

    finally:
        for p in procs.values():
            p.stop()

    return {
        "match_id":     match_id,
        "bot_ids":      bot_ids,
        "seed":         seed,
        "n_hands":      len(hand_log),
        "duration_s":   round(time.time() - start_ts, 2),
        "final_stacks": stacks,
        "chip_delta":   {bid: stacks[bid] - STARTING_STACK for bid in bot_ids},
        "bot_errors":   {bid: procs[bid].errors for bid in bot_ids},
        "hands":        hand_log,
    }


def _play_hand(engine, procs, active_bots, match_action_log, hand_num, verbose):
    state = _inject_match_log(engine.start_hand(), match_action_log)
    steps = 0

    while state.get("type") == "action_request":
        seat   = state["seat_to_act"]
        bot_id = active_bots[seat]
        action = procs[bot_id].act(state)

        if verbose:
            print("  [" + bot_id + "] " + str(action), file=sys.stderr)

        match_action_log.append({
            "hand_num": hand_num,
            "seat":     seat,
            "bot_id":   bot_id,
            "action":   action.get("action"),
            "amount":   action.get("amount"),
        })

        state = _inject_match_log(engine.apply_action(seat, action), match_action_log)
        steps += 1

        if steps > 1000:
            raise RuntimeError("Hand exceeded 1000 steps: " + engine.hand_id)

    return state


def _print_stacks(hand_num, total, stacks):
    print("\n  === Hand " + str(hand_num) + "/" + str(total) + " ===", file=sys.stderr)
    for bid, s in sorted(stacks.items(), key=lambda x: -x[1]):
        bar = "X" * (s // 1000)
        print("  " + bid.ljust(20) + " " + str(s).rjust(7) + "  " + bar, file=sys.stderr)


def _base_bot_id(path, index):
    pp = Path(path)
    suffix = pp.suffix
    if suffix in (".py", ".zip"):
        bot_id = pp.stem
    else:
        bot_id = pp.name or "bot_" + str(index)
    if bot_id == "bot":
        bot_id = pp.parent.name or ("bot_" + str(index))
    return bot_id or "bot_" + str(index)


def _numbered_bot_paths(bot_args):
    bases = [_base_bot_id(path, i) for i, path in enumerate(bot_args)]
    totals = {}
    for base in bases:
        totals[base] = totals.get(base, 0) + 1
    seen = {}
    paths = {}
    for base, path in zip(bases, bot_args):
        seen[base] = seen.get(base, 0) + 1
        bot_id = base + str(seen[base]) if totals[base] > 1 else base
        while bot_id in paths:
            seen[base] += 1
            bot_id = base + str(seen[base])
        paths[bot_id] = path
    return paths


def _print_result_table(result):
    print("\n" + "=" * 50)
    print("Match complete in " + str(result["duration_s"]) + "s")
    print("=" * 50)
    print("Bot".ljust(25) + " " + "Final Stack".rjust(12) + " " + "Delta".rjust(10))
    print("-" * 50)
    for bid in sorted(result["bot_ids"], key=lambda b: -result["final_stacks"][b]):
        delta = result["chip_delta"][bid]
        sign  = "+" if delta >= 0 else ""
        print(bid.ljust(25) + " " + str(result["final_stacks"][bid]).rjust(12) + " " + sign + str(delta).rjust(9))
    print("\nHands played: " + str(result["n_hands"]))
    errs = {b: e for b, e in result["bot_errors"].items() if e}
    if errs:
        print("\nBot errors: " + str(errs))


def _summarize_runs(results, bot_ids):
    wins = {bid: 0 for bid in bot_ids}
    total_delta = {bid: 0 for bid in bot_ids}
    total_final = {bid: 0 for bid in bot_ids}
    for result in results:
        best_stack = max(result["final_stacks"].values())
        for bid in bot_ids:
            total_delta[bid] += result["chip_delta"][bid]
            total_final[bid] += result["final_stacks"][bid]
            if result["final_stacks"][bid] == best_stack:
                wins[bid] += 1
    count = max(1, len(results))
    return {
        "wins": wins,
        "avg_delta": {bid: total_delta[bid] / count for bid in bot_ids},
        "avg_final_stack": {bid: total_final[bid] / count for bid in bot_ids},
    }


def _print_multi_summary(results, bot_ids):
    summary = _summarize_runs(results, bot_ids)
    print("\n" + "=" * 64)
    print("Multi-run summary (" + str(len(results)) + " runs)")
    print("=" * 64)
    print("Bot".ljust(25) + " " + "Wins".rjust(6) + " " + "Avg Delta".rjust(12) + " " + "Avg Stack".rjust(12))
    print("-" * 64)
    ordered = sorted(bot_ids, key=lambda b: (-summary["wins"][b], -summary["avg_delta"][b]))
    for bid in ordered:
        avg_delta = summary["avg_delta"][bid]
        avg_stack = summary["avg_final_stack"][bid]
        sign = "+" if avg_delta >= 0 else ""
        print(
            bid.ljust(25)
            + " "
            + str(summary["wins"][bid]).rjust(6)
            + " "
            + (sign + str(round(avg_delta, 2))).rjust(12)
            + " "
            + str(round(avg_stack, 2)).rjust(12)
        )


# ---------------------------------------------------------------------------
# CLI entrypoint for local testing
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run a Fullhouse match locally")
    parser.add_argument("bots", nargs="+",
                        help="Paths to bot.py files, bot directories, or bot.zip archives")
    parser.add_argument("--hands", type=int, default=400)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true", help="Output result as JSON (for worker)")
    parser.add_argument("--match-id", default=None)
    parser.add_argument("--seed", type=int, default=None,
                        help="Deterministic seed — same seed + same bots = same cards. Useful for reproducing a match locally.")
    args = parser.parse_args()

    paths = _numbered_bot_paths(args.bots)

    match_id = args.match_id or os.environ.get("MATCH_ID") or "local_" + uuid.uuid4().hex[:8]
    runs = max(1, args.runs)

    if not args.json:
        print("Starting " + str(runs) + " match run(s) " + match_id + " with " + str(len(paths)) + " bots, " + str(args.hands) + " hands each\n")

    results = []
    for run_idx in range(runs):
        run_match_id = match_id if runs == 1 else match_id + "_r" + str(run_idx + 1)
        run_seed = None if args.seed is None else args.seed + run_idx
        if not args.json:
            print("\nRun " + str(run_idx + 1) + "/" + str(runs) + "  (" + run_match_id + ")")
        result = run_match(run_match_id, paths, n_hands=args.hands, verbose=args.verbose, seed=run_seed)
        results.append(result)
        if not args.json:
            _print_result_table(result)

    if args.json:
        print(json.dumps({
            "match_id": match_id,
            "runs": runs,
            "bot_ids": list(paths.keys()),
            "summary": _summarize_runs(results, list(paths.keys())),
            "results": [{
                "match_id":     result["match_id"],
                "seed":         result["seed"],
                "n_hands":      result["n_hands"],
                "duration_s":   result["duration_s"],
                "final_stacks": result["final_stacks"],
                "chip_delta":   result["chip_delta"],
                "bot_errors":   result["bot_errors"],
            } for result in results],
        }))
        sys.exit(0)

    _print_multi_summary(results, list(paths.keys()))
