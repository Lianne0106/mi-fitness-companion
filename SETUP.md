# SETUP.md — Step-by-Step Guide

Follow these steps to get your mi-fitness-companion running.

---

## Step 1: Prerequisites Check

Make sure you have:

- [ ] Xiaomi/Redmi smartwatch paired with Xiaomi Health app on your phone
- [ ] Python 3.10+ installed (`python --version`)
- [ ] Node.js installed (`node --version`)
- [ ] OpenClaw installed (`openclaw --version`)
- [ ] Git installed (`git --version`)

---

## Step 2: Install mi-fitness-mcp

```bash
# Clone the repo
git clone https://github.com/aleksilabs/mi-fitness-mcp.git
cd mi-fitness-mcp

# Install in editable mode
pip install -e .

# Run the guided setup (enter your Xiaomi credentials)
mi-fitness-mcp configure
```

### Getting your Xiaomi credentials

1. Open the Xiaomi Health app on your phone
2. Go to Profile → Settings → Account security
3. Use a network inspector (like Fiddler or mitmproxy) to capture API requests
4. Extract `userId` and `passToken` from the request headers

> Detailed guide: [mi-fitness-mcp docs](https://github.com/aleksilabs/mi-fitness-mcp#readme)

### Verify the setup

```bash
mi-fitness-mcp sync   # Should pull your activity and heart rate data
mi-fitness-mcp doctor  # Run diagnostics
```

---

## Step 3: Set Up OpenClaw

```bash
# Install OpenClaw
npm install -g openclaw

# Run interactive setup
openclaw configure

# Install your messaging channel (example: WeChat)
openclaw plugins install "@tencent-weixin/openclaw-weixin"
openclaw channels login --channel openclaw-weixin

# Verify gateway is running
openclaw status
```

Make sure your agent workspace exists at `~/.openclaw/workspace/`.

---

## Step 4: Install mi-fitness-companion

```bash
git clone https://github.com/YOUR_USERNAME/mi-fitness-companion.git
cd mi-fitness-companion

# Test the health bridge
python scripts/health-check.py

# You should see output like:
#   Health status → ~/.openclaw/workspace/data/health-status.md
#   Today (2026-07-14): 4,447 steps | 2.6km | 342 kcal
#   Heart: 86 avg bpm (latest: 89)
```

---

## Step 5: Configure Agent Identity

```bash
# Copy templates to your agent workspace
cp openclaw-agent/IDENTITY.md ~/.openclaw/workspace/IDENTITY.md
cp openclaw-agent/HEARTBEAT.md ~/.openclaw/workspace/HEARTBEAT.md
```

If you already have a MEMORY.md, merge the relevant sections from `openclaw-agent/MEMORY.md` into yours.

Customize the agent's name, personality, and emotion triggers in `IDENTITY.md`.

---

## Step 6: Register Windows Scheduled Task

```powershell
# Run in PowerShell (as administrator not required)
powershell -ExecutionPolicy Bypass -File scripts/register-task.ps1
```

This creates a task running `health-refresh.bat` at 08:07, 14:07, and 20:07 daily.

**To verify:** Open Task Scheduler (`taskschd.msc`) → find "Mi-Fitness-Health-Refresh".

**For Linux/macOS:** Use cron instead:
```bash
# Edit crontab
crontab -e

# Add lines:
7 8,14,20 * * * cd /path/to/mi-fitness-companion && python scripts/health-check.py
```

---

## Step 7: Grant Gateway Write Scope

The OpenClaw CLI needs write permission to send messages:

```bash
# List devices and find pending scope upgrades
openclaw devices list

# Approve the latest scope request
openclaw devices approve --latest
```

Your device should now have `operator.read`, `operator.pairing`, and `operator.write` scopes.

---

## Step 8: Test Message Delivery

```bash
openclaw agent \
  --session-key "agent:main:main" \
  --channel <your-channel> \
  --message "Health monitoring system is online. You'll receive step updates every evening." \
  --deliver \
  --thinking off
```

Replace `<your-channel>` with your channel name (e.g., `openclaw-weixin`, `telegram`).

**Check:** You should receive the message on your phone.

**If not received:** See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

---

## Step 9: Set Up Scheduled Deliveries (Optional)

If you use Claude Code, set up durable cron jobs for automated deliveries:

```
In Claude Code:

/long-running

Then ask Claude to set up crons:
- Daily 21:07: step summary via openclaw agent --deliver
- Monday 09:07: weekly fitness report
- Daily 15:03: low-activity nudge (steps < 2,000)
```

These crons will craft AI-personalized messages based on your data.

---

## Step 10: Verify Full Pipeline

1. Wait for a scheduled data refresh (or run `python scripts/health-check.py` manually)
2. Check that `~/.openclaw/workspace/data/health-status.md` was updated
3. Send yourself a test message on your messaging app (e.g., "I'm tired")
4. The agent should read your health data and respond with informed care

---

## Done!

Your watch data now flows automatically to your AI companion. Check [ARCHITECTURE.md](ARCHITECTURE.md) to understand the system design, and [TROUBLESHOOTING.md](TROUBLESHOOTING.md) if anything goes wrong.
