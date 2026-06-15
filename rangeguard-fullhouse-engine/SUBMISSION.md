# Submission Checklist

Submit:

```text
bots/rangeguard/bot.py
```

The current bot is a single-file submission and does not require a `data/` directory.

## Before Upload

Use Python 3.10 or 3.11 for local validation. This matters because `eval7` is not currently importable from the Python 3.12 executable on this machine.

Run:

```powershell
$env:PYTHONIOENCODING = "utf-8"
python -m py_compile bots\rangeguard\bot.py
python sandbox\validator.py bots\rangeguard\bot.py
```

Confirm:

- No syntax errors.
- No validator errors.
- No network calls.
- No file writes.
- No subprocess calls.
- No dependency outside the allowed sandbox libraries.

## Upload Notes

If the portal asks for a single file, upload `bots/rangeguard/bot.py`.

If creating a zip manually:

```powershell
Compress-Archive -Path bots\rangeguard\bot.py -DestinationPath rangeguard-bot.zip -Force
```

Make sure `bot.py` is at the zip root if the portal requires archive submission.
