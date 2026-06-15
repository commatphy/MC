# RangeGuard Fullhouse Bot 研究库

[English README](README.md)

这是一个围绕 Fullhouse Hackathon No-Limit Texas Hold'em 引擎整理的扑克 Bot 项目。仓库重点是展示 RangeGuard 的策略结构、运行方式、提交文件和公开发布前需要的文档。

## 项目概览

| 项目 | 内容 |
| --- | --- |
| 领域 | No-Limit Texas Hold'em Bot |
| 语言 | Python |
| 核心接口 | `decide(game_state: dict) -> dict` |
| 主 Bot | `bots/rangeguard/bot.py` |
| 策略说明 | `STRATEGY.md`, `docs/ARCHITECTURE.md` |
| 提交清单 | `SUBMISSION.md` |

## 当前 Bot：RangeGuard

RangeGuard 是一个单文件 Python Bot，核心思想包括：

- 按位置划分的 preflop range；
- heads-up 和多人桌分支；
- 短码 shove / rejam 门控；
- 基于 `eval7` 的翻后 Monte Carlo equity；
- 牌面纹理和成牌强度分类；
- 下注线压力判断；
- pot odds 和 stack risk 控制；
- 合法动作清洗和安全 fallback。

## 它如何工作

引擎每次需要 Bot 行动时调用：

```python
def decide(game_state: dict) -> dict:
    ...
```

RangeGuard 会读取公开牌局状态，先规整输入，再根据街道进入 preflop 或 postflop 决策，最后返回一个合法动作。

## 这个仓库展示什么

- 受限沙盒环境下的扑克 Bot 工程实现。
- 基于 range、equity estimation 和 risk gate 的策略设计。
- 可读的决策管道说明。
- 适合公开 GitHub 展示的文档结构和发布检查。

## 仓库结构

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

## 快速开始

建议使用 Python 3.10 或 3.11。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Cython<3"
python -m pip install --no-build-isolation eval7==0.1.7
python -m pip install flask numpy scipy treys scikit-learn
```

验证 Bot：

```powershell
$env:PYTHONIOENCODING = "utf-8"
python -m py_compile bots\rangeguard\bot.py
python sandbox\validator.py bots\rangeguard\bot.py
```

## 文档

| 文档 | 用途 |
| --- | --- |
| [docs/README.md](docs/README.md) | 文档入口和推荐阅读顺序。 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Bot 架构和决策管道。 |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | 开发、验证和打包流程。 |
| [docs/RESEARCH_METHODOLOGY.md](docs/RESEARCH_METHODOLOGY.md) | 后续迭代的实验方法。 |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | 如何复现最小检查。 |
| [docs/PUBLICATION_REVIEW.md](docs/PUBLICATION_REVIEW.md) | 公开发布隐私与质量检查。 |
| [docs/PUBLIC_REPO_PLAN.md](docs/PUBLIC_REPO_PLAN.md) | 公开仓库清理方案。 |

## 提交文件

提交：

```text
bots/rangeguard/bot.py
```

当前版本不需要 `data/` 目录。
