# RangeGuard Fullhouse Bot Research

[中文版本 / Chinese README](README.zh-CN.md)

This repository documents a focused poker bot project for the Fullhouse Hackathon No-Limit Texas Hold'em engine. It packages the RangeGuard bot, explains the strategy, and keeps the project readable as a public research portfolio.

## Project Snapshot

| Item | Details |
| --- | --- |
| Domain | No-Limit Texas Hold'em bot |
| Language | Python |
| Core interface | `decide(game_state: dict) -> dict` |
| Main bot | `bots/rangeguard/bot.py` |
| Strategy notes | `STRATEGY.md`, `docs/ARCHITECTURE.md` |
| Submission checklist | `SUBMISSION.md` |

## Current Bot: RangeGuard

RangeGuard is a single-file Python bot built around:

- position-aware preflop ranges,
- heads-up and multiway decision branches,
- short-stack shove and rejam gates,
- postflop `eval7` Monte Carlo equity,
- board texture and made-hand classification,
- betting-line pressure,
- pot-odds and stack-risk controls,
- legal-action sanitizing and safe fallbacks.

## How It Works

The engine calls one function every time the bot acts:

```python
def decide(game_state: dict) -> dict:
    ...
```

RangeGuard receives public game state, normalizes it, routes the hand through preflop or postflop logic, and returns one legal action.

## What This Repository Demonstrates

- Practical poker bot engineering inside a sandboxed runtime.
- A strategy design based on ranges, equity estimation, and risk gates.
- Clear documentation of the bot's decision pipeline.
- A public-ready structure with reproducibility and publication checks.

## Repository Map

```text
.
+-- README.md
+-- README.zh-CN.md
+-- STRATEGY.md
+-- SUBMISSION.md
+-- docs/
|   +-- README.md
|   +-- ARCHITECTURE.md
|   +-- DEVELOPMENT.md
|   +-- RESEARCH_METHODOLOGY.md
|   +-- REPRODUCIBILITY.md
|   +-- PUBLICATION_REVIEW.md
|   +-- PUBLIC_REPO_PLAN.md
|   +-- dev-history/
|   +-- research-runs/
+-- bots/
|   +-- rangeguard/
|       +-- bot.py
+-- engine/
+-- sandbox/
+-- tests/
+-- demo.py
```

## Quick Start

Use Python 3.10 or 3.11 for local engine runs.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Cython<3"
python -m pip install --no-build-isolation eval7==0.1.7
python -m pip install flask numpy scipy treys scikit-learn
```

Validate the bot:

```powershell
$env:PYTHONIOENCODING = "utf-8"
python -m py_compile bots\rangeguard\bot.py
python sandbox\validator.py bots\rangeguard\bot.py
```

## Documentation

| Document | Purpose |
| --- | --- |
| [docs/README.md](docs/README.md) | Documentation hub and reading order. |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Bot architecture and decision pipeline. |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Development, validation, and packaging workflow. |
| [docs/RESEARCH_METHODOLOGY.md](docs/RESEARCH_METHODOLOGY.md) | Experiment methodology for future iterations. |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | How to rerun minimal checks. |
| [docs/PUBLICATION_REVIEW.md](docs/PUBLICATION_REVIEW.md) | Public-release privacy and quality checklist. |
| [docs/PUBLIC_REPO_PLAN.md](docs/PUBLIC_REPO_PLAN.md) | Suggested public repository cleanup plan. |

## Submission

Submit:

```text
bots/rangeguard/bot.py
```

The current version does not require a `data/` directory.

## License

The engine is distributed under the upstream license in `LICENSE`.
