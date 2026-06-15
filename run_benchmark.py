import argparse
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def bot_dir(name):
    return ROOT / "bots" / name


def get_bot_paths(mode):
    if mode in ("heads_up", "headsup", "hu"):
        return [
            bot_dir("rangeguard"),
            bot_dir("shark"),
        ]

    if mode == "sixmax":
        return [
            bot_dir("rangeguard"),
            bot_dir("shark"),
            bot_dir("aggressor"),
            bot_dir("mathematician"),
            bot_dir("template"),
            bot_dir("ref_bot_2"),
        ]

    raise ValueError(f"Unknown mode: {mode}")


def parse_deltas(stdout):
    """
    Parse lines like:
    rangeguard                       11350 +     1350
    shark                             8650     -1350
    aggressor                            0    -10000
    """
    deltas = {}

    pattern = re.compile(r"^([A-Za-z0-9_\-]+)\s+(\d+)\s+([+-]?)\s*(\d+)\s*$")

    for line in stdout.splitlines():
        line = line.strip()
        match = pattern.match(line)

        if not match:
            continue

        name = match.group(1)
        sign = match.group(3)
        value = int(match.group(4))

        if sign == "-":
            value = -value

        deltas[name] = value

    return deltas


def has_bot_errors(stdout):
    return "Bot errors:" in stdout


def run_match(bot_paths, hands):
    cmd = [
        sys.executable,
        "sandbox/match.py",
    ]

    cmd.extend(str(path) for path in bot_paths)

    cmd.extend([
        "--hands",
        str(hands),
        "--runs",
        "1",
    ])

    print("\n" + "=" * 70)
    print("Running:")
    print(" ".join(cmd))
    print("=" * 70)

    completed = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    print(completed.stdout)

    if completed.stderr.strip():
        print("\nSTDERR:")
        print(completed.stderr)

    if completed.returncode != 0:
        print("Match process failed.")
        return None

    if has_bot_errors(completed.stdout):
        print("WARNING: Bot errors detected. This round may be invalid.")

    deltas = parse_deltas(completed.stdout)

    if not deltas:
        print("Could not parse deltas from match output.")
        return None

    return deltas


def print_average(all_results):
    print("\n" + "#" * 70)
    print("AVERAGE DELTA")
    print("#" * 70)

    bot_names = sorted(set(name for result in all_results for name in result))

    for name in bot_names:
        values = [result[name] for result in all_results if name in result]
        average = sum(values) / len(values)
        print(f"{name:25s} average delta = {average:10.2f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=["heads_up", "headsup", "hu", "sixmax"],
        default="heads_up",
    )
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--hands", type=int, default=400)

    args = parser.parse_args()

    bot_paths = get_bot_paths(args.mode)

    print("Benchmark mode:", args.mode)
    print("Rounds:", args.rounds)
    print("Hands per round:", args.hands)
    print("\nBots:")
    for path in bot_paths:
        print(" -", path)

    for path in bot_paths:
        if not path.exists():
            print(f"\nERROR: Bot path does not exist: {path}")
            return

        bot_file = path / "bot.py"
        if not bot_file.exists():
            print(f"\nERROR: Missing bot.py inside: {path}")
            return

    all_results = []

    for i in range(args.rounds):
        print(f"\nRound {i + 1} / {args.rounds}")
        deltas = run_match(bot_paths, args.hands)

        if deltas is not None:
            all_results.append(deltas)

    if not all_results:
        print("No successful matches.")
        return

    print_average(all_results)


if __name__ == "__main__":
    main()
