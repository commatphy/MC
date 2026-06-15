# RangeGuard Bot

Main entry point:

```text
bots/rangeguard/bot.py
```

Strategy summary:

- Position-aware preflop range tables.
- Heads-up and multiway branches.
- Short-stack shove and rejam rules.
- `eval7` Monte Carlo equity after the flop.
- Board texture, line pressure, and stack-risk guards.
- Legal-action sanitizer and exception-safe fallback.

For the full explanation, see `../../STRATEGY.md`.
