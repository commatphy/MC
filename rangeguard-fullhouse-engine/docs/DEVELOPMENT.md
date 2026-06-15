# Development Workflow / 开发流程

RangeGuard should be developed with small, testable changes.

RangeGuard 的后续开发应该保持“小改动、可验证、可回滚”。

## Version Naming / 版本命名

If new versions are created, use:

```text
rangeguard_<major>_<minor>_<short_description>
```

Examples:

```text
rangeguard_1_1_river_guard
rangeguard_1_2_shortstack_tune
rangeguard_1_3_board_texture
```

## Development Loop / 开发循环

1. Write a narrow hypothesis.
2. Change only the logic related to that hypothesis.
3. Run syntax compile.
4. Run sandbox validator.
5. Run a small smoke test if needed.
6. Record the result in `docs/research-runs/`.
7. Promote, reject, or mark inconclusive.

## Validation Commands / 验证命令

```powershell
$env:PYTHONIOENCODING = "utf-8"
python -m py_compile bots\rangeguard\bot.py
python sandbox\validator.py bots\rangeguard\bot.py
```

## Packaging Convention / 打包规范

For single-file submission:

```text
bots/rangeguard/bot.py
```

If a zip is required, the archive should contain `bot.py` at the root and no local caches, logs, virtual environments, or private config files.

## Documentation Rules / 文档规则

- Document why a change exists, not only what changed.
- Do not claim benchmark strength without recorded runs.
- Keep public docs free of local paths, tokens, account details, and raw private logs.
- Keep strategy notes focused on RangeGuard's own logic.
