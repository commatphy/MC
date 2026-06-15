# Architecture / 架构说明

RangeGuard is a single-file Python bot running inside the Fullhouse engine contract.

RangeGuard 是一个单文件 Python Bot，遵守 Fullhouse 引擎的 `decide(game_state: dict) -> dict` 接口。

## Runtime Contract / 运行时契约

- Input: public game state from the engine.
- Output: one legal action dictionary.
- Runtime goal: return safely before the action timeout.
- Constraints: no network calls, no file writes during gameplay, no subprocess tricks.

## Main Components / 主要组件

| Component | Path | Role |
| --- | --- | --- |
| Main bot | `bots/rangeguard/bot.py` | Strategy and submission file. |
| Engine | `engine/` | Local game engine. |
| Sandbox | `sandbox/` | Validator and isolated runner. |
| Strategy notes | `STRATEGY.md` | Human-readable strategy explanation. |
| Submission checklist | `SUBMISSION.md` | Pre-upload checks. |

## Strategy Pipeline / 策略管道

```text
game_state
  -> clean and normalize state
  -> infer position and opponents
  -> encode hand class
  -> preflop range decision OR postflop equity decision
  -> board texture and line-pressure adjustment
  -> stack-risk and legal-action guard
  -> action dict
```

## Key Modules In `bot.py`

| Area | Functions |
| --- | --- |
| State parsing | `build_state`, `clean_cards`, `infer_position`, `active_opponents` |
| Range handling | `expand_range`, `merge_ranges`, `hand_code`, `range_freq` |
| Preflop | `decide_preflop`, `decide_preflop_hu`, `preflop_scenario` |
| Postflop equity | `estimate_equity`, `equity_vs_random`, `equity_vs_range` |
| Board analysis | `board_features`, `board_danger`, `hero_made_class`, `draw_potential` |
| Risk control | `stack_risked_pct`, `barrel_guard`, `river_required_equity`, `sanitize_action` |

## Design Tradeoffs / 设计取舍

| Decision | Reason |
| --- | --- |
| Single-file bot | Easy to submit and audit. |
| Range tables before flop | Fast and explainable. |
| Monte Carlo after flop | Practical equity estimate under limited time. |
| Deterministic mixed frequencies | Adds variation while keeping decisions reproducible. |
| Conservative fallback | Avoids crashes becoming illegal actions. |
