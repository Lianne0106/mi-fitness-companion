# mi-fitness-companion

**Xiaomi Watch → AI Agent → Messaging App: a complete health monitoring companion.**

Your Xiaomi/Redmi smartwatch data flows through `mi-fitness-mcp` into a local SQLite database. This project bridges that data to an [OpenClaw](https://docs.openclaw.ai) AI agent, enabling:

-   **Daily step summaries** pushed to your messaging app
-   **Emotion-aware health checks** — when you tell your agent you're tired, it reads your data and responds with informed care
-   **Weekly fitness reports** with trends and comparisons
-   **Low-activity nudges** if you've been sedentary all day
-   **Heart rate monitoring** with anomaly alerts

All messages are delivered via the OpenClaw gateway — WeChat, Telegram, WhatsApp, Discord, and 15+ other channels are supported.

---

## Architecture

```
Xiaomi Watch → Xiaomi Cloud → mi-fitness-mcp → SQLite DB
                                                    ↓
                        ┌───────────────────────────┴──────────────────────┐
                        ↓                                                   ↓
                health-check.py                                     Claude Code crons
                (Windows Task Scheduler, every 3h)                  (daily 21:07, weekly Mon 09:07)
                        ↓                                                   ↓
                data/health-status.md                              openclaw agent --deliver
                        ↓                                                   ↓
                OpenClaw Agent ←━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┘
                (reads on startup, heartbeats, and emotion triggers)
                        ↓
                openclaw-weixin / telegram / whatsapp / ...
                        ↓
                   Your phone 📱
```

### Key Components

| Component | Role |
|-----------|------|
| `scripts/health-check.py` | Syncs data from Xiaomi Cloud, writes `health-status.md` |
| `scripts/health-refresh.bat` | Windows Task Scheduler entry point |
| `scripts/register-task.ps1` | One-shot PowerShell to register the scheduled task |
| `openclaw-agent/IDENTITY.md` | Agent personality + health monitoring instructions |
| `openclaw-agent/HEARTBEAT.md` | Periodic check tasks for the agent |
| `openclaw-agent/MEMORY.md` | Persistent memory template |
| `data/health-status.md` | Auto-generated; the bridge file between data and agent |

---

## Prerequisites

-   **Xiaomi / Redmi smartwatch** paired with Xiaomi Health app
-   **[mi-fitness-mcp](https://github.com/aleksilabs/mi-fitness-mcp)** installed and configured
    -   Requires your Xiaomi account `userId` and `passToken`
-   **Python 3.10+** with `mi-fitness-mcp` in PATH
-   **[OpenClaw](https://docs.openclaw.ai/install)** gateway installed and running
    -   At least one messaging channel configured (e.g., `openclaw-weixin`)
-   **Windows 10/11** (for Task Scheduler; adapt for Linux cron/macOS launchd)
-   **Claude Code** (optional, for scheduled cron deliveries)

---

## Quick Start

### 1. Install mi-fitness-mcp

```bash
git clone https://github.com/aleksilabs/mi-fitness-mcp.git
cd mi-fitness-mcp
pip install -e .
mi-fitness-mcp configure  # Enter your Xiaomi userId + passToken
mi-fitness-mcp sync       # Initial data pull
```

### 2. Set up the health bridge

```bash
git clone https://github.com/YOUR_USERNAME/mi-fitness-companion.git
cd mi-fitness-companion

# Test the script
python scripts/health-check.py

# Register Windows scheduled task (optional but recommended)
powershell -ExecutionPolicy Bypass -File scripts/register-task.ps1
```

### 3. Configure your OpenClaw agent

Copy the agent templates into your OpenClaw workspace:

```bash
cp openclaw-agent/IDENTITY.md ~/.openclaw/workspace/IDENTITY.md
cp openclaw-agent/HEARTBEAT.md ~/.openclaw/workspace/HEARTBEAT.md
# Merge MEMORY.md entries into your existing ~/.openclaw/workspace/MEMORY.md
```

### 4. Set up scheduled deliveries (Claude Code)

If you use Claude Code, create durable cron jobs:

```
/long-running

Then inside Claude Code, set up:
- Daily 21:07 → step summary
- Monday 09:07 → weekly report
- Daily 15:03 → low-activity nudge

Delivery command:
openclaw agent --session-key "agent:main:main" --channel <your-channel> --message "..." --deliver --thinking off
```

---

## The `health-status.md` Bridge

This is the core innovation of this project. Instead of giving the agent shell access to query databases (complex, error-prone), we generate a simple Markdown file on a schedule. The agent just reads a file.

**Example output:**

```markdown
# Health Status
**Updated:** 2026-07-14 18:35 CST

## Today (2026-07-14)
| Metric | Value |
|--------|-------|
| Steps | **4,447** |
| Distance | 2.57 km |
> Below average — mostly sedentary today.

## Heart Rate (24h)
- Latest: **89 bpm**
- Range: 57–121 bpm
- Average: **86 bpm**

## For the Agent
When your human expresses: tired, stressed, down...
→ Acknowledge first, then check this data, respond with care.
```

The agent reads this file, understands the human's physical state, and responds with empathy + data-driven insight.

---

## Emotion-Aware Health Checks

When your human messages the agent with phrases like "I'm so tired" or "feeling down":

1.  The agent recognizes the emotion (triggered by keywords in `EMOTION_TRIGGERS`)
2.  Reads `data/health-status.md`
3.  Responds with informed care: "*You've only walked 2,000 steps today and your heart rate is higher than usual. Maybe take a break?*"

Configure the trigger keywords and response style in `health-check.py` and `IDENTITY.md`.

---

## Supported Channels

OpenClaw supports 20+ messaging channels. The delivery method is channel-agnostic:

-   WeChat (`openclaw-weixin`)
-   Telegram
-   WhatsApp
-   Discord
-   Slack
-   iMessage
-   Signal
-   ... and [more](https://docs.openclaw.ai)

---

## Troubleshooting

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for common issues:

-   Messages not delivered? → Check gateway `operator.write` scope
-   `contextToken missing`? → Use agent delivery, not `message send`
-   Encoding errors on Windows? → Set `PYTHONIOENCODING=utf-8`, disable proxy

---

## Project Structure

```
mi-fitness-companion/
├── README.md
├── ARCHITECTURE.md           # Detailed system design
├── SETUP.md                  # Step-by-step setup walkthrough
├── TROUBLESHOOTING.md        # Common issues and fixes
├── .gitignore
├── scripts/
│   ├── health-check.py       # Data bridge script
│   ├── health-refresh.bat    # Windows scheduled task entry
│   └── register-task.ps1     # Task Scheduler registration
├── openclaw-agent/
│   ├── IDENTITY.md           # Agent personality template
│   ├── HEARTBEAT.md          # Periodic check template
│   └── MEMORY.md             # Memory entries template
└── docs/
    └── (documentation)
```

---

## License

MIT — use it, modify it, share it. Attribution appreciated.

---

*Built with Xiaomi Watch 6 + OpenClaw + Claude Code. Tested on Windows 11.*
