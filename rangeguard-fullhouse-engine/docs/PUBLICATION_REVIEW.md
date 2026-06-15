# Public Repository Review / 公开发布审查

Use this checklist before publishing the repository on GitHub.

公开发布到 GitHub 前，按这份清单检查。

## Privacy / 隐私

- [ ] No API keys, tokens, cookies, passwords, or private config files.
- [ ] No local absolute paths such as `D:\...` in public docs.
- [ ] No private portal screenshots or downloaded pages.
- [ ] No real names, emails, or account identifiers unless intentionally public.

## Repository Size / 体积

- [ ] No `.venv/`.
- [ ] No `__pycache__/`.
- [ ] No `.pytest_cache/`.
- [ ] No large generated logs.
- [ ] No solver binaries or huge external datasets unless license and size are intentional.

## Code Quality / 代码质量

- [ ] `bots/rangeguard/bot.py` compiles.
- [ ] Sandbox validator passes.
- [ ] README points to the correct bot path.
- [ ] Submission checklist is accurate.

## Documentation Quality / 文档质量

- [ ] README explains what the bot does.
- [ ] Strategy notes describe the actual code.
- [ ] No unsupported claims about performance.
- [ ] No unnecessary comparison with other projects.

## License / 许可证

- [ ] Keep upstream `LICENSE`.
- [ ] Confirm redistribution of engine files is allowed.
- [ ] Do not include third-party assets without attribution and license review.
