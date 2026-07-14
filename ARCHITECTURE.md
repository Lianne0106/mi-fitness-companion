# ARCHITECTURE.md — System Design

## Overview

`mi-fitness-companion` bridges three independent systems:

1. **Xiaomi Cloud** — where your watch syncs its data
2. **OpenClaw Agent** — an AI companion with persistent identity
3. **Messaging Channel** — WeChat, Telegram, etc.

The key design insight: **use a file as the API.** Instead of giving the agent shell access or MCP tools to query a database (complex, fragile, security concerns), we run a scheduled Python script that writes human-readable Markdown. The agent simply reads a file.

---

## Data Flow

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Xiaomi      │────▶│  mi-fitness  │────▶│   SQLite     │
│  Watch 6     │     │  -mcp sync   │     │   DB         │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                 │
                    ┌────────────────────────────┘
                    ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Windows     │────▶│  health-     │────▶│  health-     │
│  Task        │     │  check.py    │     │  status.md   │
│  Scheduler   │     │              │     │              │
│  (every 3h)  │     └──────────────┘     └──────┬───────┘
└──────────────┘                                  │
                                                  │  read on:
                                                  │  - startup
                                                  │  - heartbeat
                                                  │  - emotion trigger
                                                  ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Claude Code │────▶│  OpenClaw    │────▶│  WeChat /    │
│  crons       │     │  agent       │     │  Telegram    │
│              │     │  --deliver   │     │  / etc.      │
└──────────────┘     └──────────────┘     └──────────────┘
```

---

## Component Deep Dives

### 1. mi-fitness-mcp (External Dependency)

[Aleksej Kubulashvili's MCP server](https://github.com/aleksilabs/mi-fitness-mcp) handles:
- Authentication with Xiaomi Cloud (userId + passToken)
- API pagination and rate limiting
- Normalizing data into a local SQLite database

**Tables used by this project:**
- `daily_activity`: date, steps, distance_m, active_kcal, total_kcal
- `heart_rate_samples`: timestamp, bpm, sample_type

### 2. health-check.py (The Bridge)

**Input:** SQLite database from mi-fitness-mcp

**Output:** `data/health-status.md` — a structured Markdown file containing:
- Today's step count, distance, calories
- Recent 7-day trend with ASCII bar chart
- All-time statistics
- Last 24h heart rate (avg, min, max, latest)
- Week-over-week comparison
- Agent instructions (emotion triggers, response guidelines)

**Why Markdown?**
- Human-readable (debuggable)
- Agent can parse tables and key-value pairs
- No API, no webhook, no MCP tool registration needed
- Works offline; no network dependency between script and agent

### 3. OpenClaw Agent (The Companion)

The agent runs in the OpenClaw gateway with:
- **IDENTITY.md** — personality + health monitoring SOP
- **HEARTBEAT.md** — periodic tasks to check during heartbeat polls
- **MEMORY.md** — persistent knowledge across sessions

**Emotion trigger flow:**
1. Human sends message → OpenClaw routes to agent
2. Agent processes message content
3. If emotion keywords detected → agent reads `health-status.md`
4. Agent crafts response with empathy + data context
5. Response delivered via configured channel

### 4. Scheduled Deliveries

Two scheduling mechanisms work in parallel:

| Mechanism | Purpose | Frequency |
|-----------|---------|-----------|
| Windows Task Scheduler | Refresh `health-status.md` | Every 3 hours |
| Claude Code cron | Step summary delivery | Daily 21:07 |
| Claude Code cron | Weekly report delivery | Monday 09:07 |
| Claude Code cron | Low-activity nudge | Daily 15:03 |

**Why two schedulers?**
- Windows Task Scheduler runs regardless of whether Claude Code is open
- Claude Code crons can craft personalized AI-generated messages
- They serve different purposes: data refresh vs. message delivery

### 5. Message Delivery

**Critical detail for WeChat users:**

WeChat IM bot uses `contextToken` for DM delivery. This token is:
- Generated when the user sends a message to the bot
- Tied to a specific session
- Required for outbound DM delivery

Therefore, always use `openclaw agent --deliver` (which uses the session's token), NOT `openclaw message send` (which bypasses session context).

---

## Design Decisions

### File bridge over MCP tools

We considered giving the agent MCP tools to query the database directly. Rejected because:
- MCP registration adds complexity
- Tools require model function-calling (slower, more tokens)
- The file approach is simpler: agent reads, understands, responds
- Works with any LLM, not just Claude

### Markdown over JSON

JSON is machine-optimized; Markdown is human+LLM optimized. The agent reads Markdown naturally; tables and formatting are already in its training data. No parsing logic needed.

### Dual schedulers

We don't rely solely on Claude Code crons because:
- Crones expire after 7 days (durable limit)
- Only fire when Claude Code is idle
- Windows Task Scheduler provides reliable, always-on data refresh

---

## Extension Points

- **Sleep data:** If mi-fitness-mcp adds sleep tracking, add a sleep section to `health-status.md`
- **Multi-human:** Create separate agent sessions per human, each reading different health files
- **Custom triggers:** Add your own emotion keywords or health thresholds in `health-check.py`
- **Voice delivery:** Route the agent's response through TTS for voice assistants
