# Research Methodology / 研究方法

The goal is to improve RangeGuard with evidence instead of intuition.

目标是用证据迭代 RangeGuard，而不是靠直觉不断堆复杂度。

## Hypothesis-First Iteration / 假设优先

Each change should answer one question.

Examples:

- Does the river call margin need to be tighter?
- Should short-stack rejams widen below 12 big blinds?
- Does monotone-board danger need a larger penalty?
- Should continuation bets shrink on connected flops?

## Test Types / 测试类型

| Test | Purpose |
| --- | --- |
| Compile | Catch syntax and import errors. |
| Validator | Confirm interface and legal-action compliance. |
| Smoke | Catch obvious runtime failures. |
| Fixed-seed run | Make before/after behavior easier to compare. |
| Paper hand | Test one specific strategic spot. |
| Ablation | Toggle one mechanism to see whether it matters. |

## Decision Labels / 决策标签

| Label | Meaning |
| --- | --- |
| PROMOTE | The change passes validation and has enough evidence to keep. |
| REJECT | The change fails validation, increases risk, or lacks value. |
| INCONCLUSIVE | The code works, but evidence is not enough. |

## Metrics To Record / 建议记录指标

- command used,
- bot version,
- seed policy,
- number of hands,
- error count,
- average chip delta if benchmarked,
- notes on key hands or failure cases.

## Current Status / 当前状态

The current public project records the strategy architecture and minimal validation path. It does not yet include a large verified benchmark table.
