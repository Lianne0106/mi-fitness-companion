# HEARTBEAT.md — Periodic Check Template

Copy to `~/.openclaw/workspace/HEARTBEAT.md`.
The OpenClaw agent will rotate through these checks during heartbeat polls.

---

## Health Monitoring
- Read `data/health-status.md` — check if step count is concerning
- Afternoon (~15:00): if steps < 1,000, nudge to move
- Evening (~21:00): send step summary with caring tone
- If heart rate avg > 100 or < 50 in last 24h, ask about it

## Emotional Awareness
- When human messages sound down (tired, sad, stressed):
  1. Respond with empathy first
  2. Read `data/health-status.md`
  3. Add health-aware context if relevant
  4. Don't force data if not helpful

## Proactive Work
- Rotate through memory maintenance
- Check for missed scheduled tasks
- Update health status file freshness
