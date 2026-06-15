# Public Repository Plan / 公开仓库方案

This project is already close to a clean public repository. The recommended public version is a compact RangeGuard showcase, not a full raw research dump.

当前项目适合做成一个干净的 RangeGuard 展示库，而不是把所有本地实验材料都公开。

## Suggested Repository Name / 推荐仓库名

```text
rangeguard-fullhouse-engine
```

## Keep Public / 建议公开保留

- `README.md`
- `README.zh-CN.md`
- `STRATEGY.md`
- `SUBMISSION.md`
- `docs/`
- `bots/rangeguard/bot.py`
- `engine/`, `sandbox/`, `tests/` if upstream license is acceptable
- `requirements.txt`
- `LICENSE`

## Keep Private / 建议私有保留

- local virtual environments,
- caches,
- raw private logs,
- portal snapshots,
- unrelated historical bot drafts,
- files with local machine paths,
- large solver assets.

## Before Push / 推送前

1. Run the publication checklist in `PUBLICATION_REVIEW.md`.
2. Run compile and validator checks.
3. Create a fresh Git repository or clean branch.
4. Commit only the public files.
5. Push to GitHub.

## Minimal Push Commands / 最小推送命令

```powershell
git init
git branch -M main
git add .
git commit -m "Add RangeGuard Fullhouse bot research project"
git remote add origin https://github.com/commatphy/rangeguard-fullhouse-engine.git
git push -u origin main
```
