# RangeGuard Strategy Notes

RangeGuard is a rule-based poker bot built around preflop structure, postflop equity, and risk control. It does not try to solve No-Limit Hold'em; it tries to make stable decisions inside the engine's action window.

## Design Goal

The bot is designed to:

- return legal actions consistently,
- keep strategy logic inside one submission file,
- use position and stack depth before the flop,
- use equity and board texture after the flop,
- avoid fragile stack-off decisions when the hand or price does not justify them.

## High-Level Flow

1. `decide(game_state)` starts a 1.55 second internal budget.
2. `build_state()` cleans cards, normalizes numeric fields, infers position, and estimates active opponents.
3. Preflop hands route to `decide_preflop()` or `decide_preflop_hu()`.
4. Postflop hands route to `decide_postflop()`.
5. Every proposed action goes through `sanitize_action()`.
6. Any exception falls back to check when possible, otherwise fold.

## Preflop Model

Preflop is chart-driven.

The bot expands compact poker notation such as `77+`, `A8s+`, and `KTo+` into lookup tables. It then uses these tables for:

- RFI ranges by position: LJ, HJ, CO, BTN, SB.
- Heads-up button opens and big-blind defense.
- Position-sensitive 3-bets and flat calls.
- 4-bet and 5-bet value ranges.
- Short-stack shove and rejam ranges.

The preflop logic changes by table size. Heads-up play widens button opens and adds short-stack all-in decisions. Multiway play is tighter, especially when stack risk is high.

## Postflop Model

Postflop decisions combine several signals.

| Signal | What it does |
| --- | --- |
| Raw equity | Uses `eval7` Monte Carlo simulation from the current hole cards and board. |
| Range equity | Narrows likely opponent holdings when the action history is clear enough. |
| Made-hand class | Classifies high-card, pair, top pair, overpair, two pair, trips, straight, flush, full house, and quads. |
| Board danger | Scores paired, monotone, connected, and high-card boards. |
| Draw potential | Adds value for strong non-river drawing hands. |

The bot then applies line pressure. Double barrels, triple barrels, overbets, all-ins, and check-raises require stronger bluff-catchers than passive lines.

## Betting Style

RangeGuard can take betting initiative when the situation is strong enough:

- value bets strong made hands,
- continuation-bets selected heads-up flops when the line is passive,
- makes smaller thin-value bets when equity is high and board danger is manageable,
- raises strong made hands when stack risk is bounded,
- folds marginal made hands more often against heavy pressure.

## Risk Controls

Several guardrails keep actions legal and controlled:

- `stack_risked_pct()` estimates how much of the stack is exposed.
- `safe_raise_amount()` clamps raises to legal engine bounds.
- `sanitize_action()` rejects invalid checks, unsafe raises, and loose all-ins.
- `barrel_guard()` prevents light calls against escalating aggression.
- River calls require equity above pot odds plus an added risk margin.

## Randomization

Mixed-frequency plays use `stable_seed()` and `mix()`.

This gives the bot controlled randomness while keeping decisions reproducible for the same game state.

## Known Limits

- Opponent modeling is inferred from the current hand's action log.
- Range narrowing is heuristic.
- Monte Carlo equity has sampling variance.
- Thresholds should be tuned with larger multi-seed logs.

## Next Improvements

- Add larger multi-seed experiment logs.
- Add paper-hand tests for river pressure spots.
- Tune thresholds from held-out logs instead of isolated hands.
