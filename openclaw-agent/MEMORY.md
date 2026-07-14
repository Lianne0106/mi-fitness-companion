# MEMORY.md — Agent Memory Template

Add these entries to your agent's `MEMORY.md` to enable persistent health
monitoring context across sessions.

---

## Health Monitoring System
- Fitness data bridge: `scripts/health-check.py` → `data/health-status.md`
- Data source: Xiaomi Watch → Xiaomi Cloud → mi-fitness-mcp → SQLite
- Refresh schedule: Windows Task Scheduler every 3 hours
- Agent reads `data/health-status.md` on startup and heartbeats
- Emotion triggers defined in IDENTITY.md

## Scheduled Deliveries (Claude Code crons)
- Daily 21:07: step summary via OpenClaw agent
- Monday 09:07: weekly fitness report
- Daily 15:03: low-activity nudge (only if steps < 2,000)

## Delivery Rules
- Always use `openclaw agent --session-key "agent:main:main" --channel openclaw-weixin --message "..." --deliver --thinking off`
- NEVER use `openclaw message send` for DM — it lacks the WeChat context token
- Gateway needs `operator.write` scope (`openclaw devices approve --latest`)
