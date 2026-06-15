# Reproducibility / 复现说明

This document describes the minimal path to reproduce core checks for RangeGuard.

本文说明如何复现 RangeGuard 的最小检查流程。

## Environment / 环境

- Recommended Python: 3.10 or 3.11.
- Core dependency: `eval7`.
- Shell examples: Windows PowerShell.

Install:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Cython<3"
python -m pip install --no-build-isolation eval7==0.1.7
python -m pip install flask numpy scipy treys scikit-learn
```

## Minimal Checks / 最小检查

```powershell
$env:PYTHONIOENCODING = "utf-8"
python -m py_compile bots\rangeguard\bot.py
python sandbox\validator.py bots\rangeguard\bot.py
```

## Optional Local Run / 可选本地运行

```powershell
python demo.py
```

For experiments, use `run_benchmark.py` only after dependencies are installed and the validator passes.

## Known Limits / 已知限制

- Python 3.12 may not import the locally installed `eval7` on this machine.
- Monte Carlo estimates have sampling variance.
- Results can vary by seed, Python version, and dependency versions.
- Current public docs do not claim a large benchmark result.
