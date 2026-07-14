# TROUBLESHOOTING.md — Common Issues & Fixes

---

## Messages Not Delivered

### Symptom: `openclaw agent --deliver` succeeds but no message arrives

**Check 1: Gateway write scope**

```bash
openclaw devices list
```

If the device only has `operator.read`, it needs `operator.write`:

```bash
openclaw devices approve --latest
```

**Check 2: Context token missing (WeChat)**

Look at the gateway log:
```
%TEMP%\openclaw\openclaw-YYYY-MM-DD.log
```

If you see `contextToken missing`, it means:
- You're using `openclaw message send` (which bypasses session context)
- OR the WeChat session context has expired

**Fix:**
- Always use `openclaw agent --session-key "agent:main:main" --deliver`
- Have the human send a WeChat message to the bot first (refreshes the token)

**Check 3: Wrong target ID (case sensitivity!)**

```bash
# Find the correct target from your active session
python -c "
import json
with open('~/.openclaw/agents/main/sessions/sessions.json'.expanduser()) as f:
    sessions = json.load(f)
ms = sessions.get('agent:main:main', {})
print(ms.get('deliveryContext', {}).get('to', 'NOT FOUND'))
"
```

The target ID is **case-sensitive** — `o9cq80w2yNEOWsxJb5SVfS31vKpI@im.wechat` ≠ `o9cq80w2yneowsxjb5svfs31vkpi@im.wechat`.

---

## Sync Issues

### Symptom: `mi-fitness-mcp sync` crashes with encoding errors

**Fix for Windows:**

```batch
set PYTHONIOENCODING=utf-8
set HTTP_PROXY=
set HTTPS_PROXY=
mi-fitness-mcp sync
```

If you have a proxy (VPN/Clash), disabling it during sync resolves GBK encoding issues.

### Symptom: `mi-fitness-mcp: command not found`

```bash
# Verify installation
pip show mi-fitness-mcp

# If installed but not in PATH, use full path or set MI_FITNESS_DIR
# in health-check.py
```

---

## `health-check.py` Issues

### Symptom: "Database not found"

Edit `health-check.py` and verify `DB_PATH`:
```python
DB_PATH = os.path.expandvars(
    r"%LOCALAPPDATA%\mi-fitness-mcp\mi-fitness-mcp\mi_fitness.db"
)
```

Check if the path exists:
```bash
ls $env:LOCALAPPDATA\mi-fitness-mcp\mi-fitness-mcp\mi_fitness.db
```

### Symptom: heart rate query fails

If mi-fitness-mcp hasn't synced heart rate data yet:
```bash
mi-fitness-mcp sync  # May need to run multiple times for full history
```

### Symptom: "no such column: value" in heart rate query

Older versions of mi-fitness-mcp use `bpm` as the column name. The current script uses `bpm`. If you see this error, your DB schema may differ — check with:

```python
import sqlite3
db = sqlite3.connect(DB_PATH)
cur = db.cursor()
cur.execute("PRAGMA table_info(heart_rate_samples)")
for r in cur.fetchall():
    print(r)
```

---

## Agent Issues

### Symptom: Agent doesn't read health data when human is emotional

**Check:** Is `data/health-status.md` being updated?

```bash
python scripts/health-check.py
cat ~/.openclaw/workspace/data/health-status.md
```

**Check:** Did you update `IDENTITY.md`?

```bash
cat ~/.openclaw/workspace/IDENTITY.md | grep -i "health"
```

**Check:** Is the emotion list covering your human's language?
Edit `EMOTION_TRIGGERS` in `health-check.py` and regenerate.

---

## Gateway Issues

### Symptom: `gateway connect failed: scope upgrade pending`

```bash
openclaw devices list
openclaw devices approve --latest
openclaw gateway restart
```

### Symptom: `plugins.allow is empty` warning

This is a non-critical warning. To suppress:

```bash
openclaw config set plugins.allow '["openclaw-weixin"]'
```

Or ignore it — the plugin still loads.

---

## Windows Task Scheduler Issues

### Symptom: Scheduled task not running

```powershell
# Check task status
schtasks /query /tn "Mi-Fitness-Health-Refresh" /v

# Re-register
powershell -ExecutionPolicy Bypass -File scripts/register-task.ps1
```

### Symptom: Task runs but health file not updated

The batch file may have wrong Python path. Edit `scripts/health-refresh.bat` and verify:
```batch
set PYTHON_EXE=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe
```

---

## Claude Code Cron Issues

### Symptom: Crons stopped firing after 7 days

Claude Code durable crons auto-expire after 7 days.

**Fix:** Recreate them, or move critical scheduled deliveries to Windows Task Scheduler as standalone scripts.

---

## Still Stuck?

1. Check the OpenClaw gateway log: `%TEMP%\openclaw\openclaw-YYYY-MM-DD.log`
2. Run `openclaw doctor` for automated diagnostics
3. File an issue on this repo with your log output
