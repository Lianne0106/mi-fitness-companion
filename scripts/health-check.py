#!/usr/bin/env python3
"""mi-fitness health data bridge for OpenClaw agent.
Syncs from Xiaomi Cloud (via mi-fitness-mcp) and writes a readable status file
for your AI agent to consume.

Usage:
    python health-check.py              # Sync + generate report (7 days)
    python health-check.py --no-sync    # Skip sync, just query
    python health-check.py --days 14    # Show 14 days of history
"""

import sqlite3
import json
import sys
import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# ============================================================
# CONFIGURATION — edit these paths to match your setup
# ============================================================

# Where mi-fitness-mcp stores its SQLite database
DB_PATH = os.path.expandvars(
    r"%LOCALAPPDATA%\mi-fitness-mcp\mi-fitness-mcp\mi_fitness.db"
)

# Where your OpenClaw agent workspace lives
WORKSPACE_DIR = Path.home() / ".openclaw" / "workspace"

# Where to write the health status markdown file
OUTPUT_FILE = WORKSPACE_DIR / "data" / "health-status.md"

# mi-fitness-mcp source directory (for running sync)
MI_FITNESS_DIR = None  # Set this if sync isn't in PATH, e.g.: r"D:\src\mi-fitness-mcp"

# ============================================================
# EMOTION TRIGGERS — customize these for your agent's language
# ============================================================

EMOTION_TRIGGERS = [
    "累", "困", "没精神", "不舒服", "难受", "头疼", "头晕",
    "焦虑", "烦躁", "心情不好", "不开心", "低落", "郁闷",
    "压力", "崩溃", "想哭", "无力", "疲惫", "乏",
    "tired", "exhausted", "sad", "down", "stressed"
]


def sync_data():
    """Run mi-fitness-mcp sync. Requires mi-fitness-mcp installed."""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    # Disable proxy to avoid encoding issues on Windows
    env.pop("HTTP_PROXY", None)
    env.pop("HTTPS_PROXY", None)

    kwargs = dict(
        capture_output=True, text=True, timeout=120, env=env,
        encoding="utf-8", errors="replace"
    )
    if MI_FITNESS_DIR:
        kwargs["cwd"] = MI_FITNESS_DIR

    try:
        subprocess.run(["mi-fitness-mcp", "sync"], **kwargs)
    except FileNotFoundError:
        print("[WARN] mi-fitness-mcp not found in PATH. "
              "Install it or set MI_FITNESS_DIR.", file=sys.stderr)
    except Exception as e:
        print(f"[WARN] Sync failed: {e}", file=sys.stderr)


def query_db(days=7):
    """Query mi-fitness DB for recent health data."""
    if not os.path.exists(DB_PATH):
        print(f"[ERROR] Database not found: {DB_PATH}", file=sys.stderr)
        return None

    db = sqlite3.connect(DB_PATH)
    cur = db.cursor()

    today = datetime.now().strftime("%Y-%m-%d")
    since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

    # Today's activity
    cur.execute(
        "SELECT date, steps, distance_m, active_kcal, total_kcal "
        "FROM daily_activity WHERE date = ?", (today,)
    )
    today_row = cur.fetchone()

    # Recent N days
    cur.execute(
        "SELECT date, steps, distance_m, active_kcal "
        "FROM daily_activity WHERE date >= ? ORDER BY date DESC", (since,)
    )
    recent = cur.fetchall()

    # All-time stats
    cur.execute(
        "SELECT COUNT(*), SUM(steps), AVG(steps), MAX(steps) "
        "FROM daily_activity"
    )
    cnt, total, avg, mx = cur.fetchone()

    # Last 24h heart rate
    hr_data = None
    yday = (datetime.now() - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")
    cur.execute(
        "SELECT timestamp, bpm FROM heart_rate_samples "
        "WHERE timestamp >= ? ORDER BY timestamp DESC LIMIT 500",
        (yday,)
    )
    hr_rows = cur.fetchall()
    if hr_rows:
        values = [r[1] for r in hr_rows]
        hr_data = {
            "count": len(hr_rows),
            "avg": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
            "latest": values[0],
            "latest_time": hr_rows[0][0],
        }

    # Week-over-week comparison
    dow = datetime.now().weekday()
    this_wk_start = (datetime.now() - timedelta(days=dow)).strftime("%Y-%m-%d")
    last_wk_start = (datetime.now() - timedelta(days=dow + 7)).strftime("%Y-%m-%d")
    last_wk_end = (datetime.now() - timedelta(days=dow + 1)).strftime("%Y-%m-%d")

    cur.execute(
        "SELECT AVG(steps), SUM(steps) FROM daily_activity "
        "WHERE date >= ?", (this_wk_start,)
    )
    this_week = cur.fetchone()

    cur.execute(
        "SELECT AVG(steps), SUM(steps) FROM daily_activity "
        "WHERE date >= ? AND date <= ?", (last_wk_start, last_wk_end)
    )
    last_week = cur.fetchone()

    db.close()

    return {
        "today": today_row,
        "recent": recent,
        "all_time": {
            "days": cnt,
            "total_steps": total,
            "avg_steps": avg,
            "best_steps": mx,
        },
        "heart_rate": hr_data,
        "this_week": this_week,
        "last_week": last_week,
    }


def generate_markdown(data):
    """Generate health-status.md with tables, charts, and agent instructions."""
    if not data:
        return "<!-- No health data available — run health-check.py first -->\n"

    now = datetime.now()
    lines = [
        f"# Health Status",
        f"",
        f"**Updated:** {now.strftime('%Y-%m-%d %H:%M')} CST",
        f"**Date:** {now.strftime('%Y-%m-%d %A')}",
        f"",
        f"---",
        f"",
    ]

    # Today
    if data["today"]:
        d, s, dist, kcal, tkcal = data["today"]
        km = dist / 1000 if dist else 0
        lines += [
            f"## Today ({d})",
            f"",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Steps | **{s:,}** |",
            f"| Distance | {km:.2f} km |",
            f"| Active kcal | {kcal:.0f} |",
            f"",
        ]
        if s < 3000:
            lines.append("> **Very low activity** — barely moved today.")
        elif s < 6000:
            lines.append("> **Below average** — mostly sedentary.")
        elif s < 10000:
            lines.append("> **Moderate** — doing okay.")
        else:
            lines.append("> **Great job!** 10k+ steps today!")
        lines.append("")
    else:
        lines += ["## Today", "", "No data synced yet.", ""]

    # Recent days bar chart
    if data["recent"]:
        max_s = max(r[1] for r in data["recent"]) or 1
        lines += [f"## Last {len(data['recent'])} Days", "", "```"]
        for r in data["recent"]:
            bar = "█" * int(r[1] / max_s * 20) + "░" * (20 - int(r[1] / max_s * 20))
            km = r[2] / 1000 if r[2] else 0
            lines.append(f"{r[0]} | {bar} | {r[1]:>6,} steps | {km:.1f}km")
        lines += ["```", ""]

    # All-time
    at = data["all_time"]
    if at["days"]:
        lines += [
            f"## All-Time",
            f"",
            f"- **{at['days']}** days tracked",
            f"- **{at['total_steps']:,}** total steps",
            f"- **{at['avg_steps']:.0f}** avg daily",
            f"- **{at['best_steps']:,}** best day",
            f"",
        ]

    # Heart rate
    hr = data.get("heart_rate")
    if hr and hr["count"] > 0:
        lines += [
            f"## Heart Rate (24h)",
            f"",
            f"- Latest: **{hr['latest']:.0f} bpm** ({hr['latest_time']})",
            f"- Range: {hr['min']:.0f}–{hr['max']:.0f} bpm",
            f"- Average: **{hr['avg']:.0f} bpm** ({hr['count']} samples)",
            f"",
        ]

    # Week-over-week
    tw, lw = data.get("this_week"), data.get("last_week")
    if tw and tw[0] and lw and lw[0] and lw[0] > 0:
        change = (tw[0] - lw[0]) / lw[0] * 100
        arrow = "+" if change > 0 else ""
        lines += [
            f"## Week-over-Week",
            f"",
            f"- This week: **{tw[0]:.0f}** steps/day",
            f"- Last week: **{lw[0]:.0f}** steps/day",
            f"- Change: **{arrow}{change:.1f}%**",
            f"",
        ]

    # Agent instructions
    lines += [
        f"---",
        f"",
        f"## For the Agent",
        f"",
        f"When your human expresses any of these emotions, "
        f"read this file and respond with data-aware care:",
        f"",
        f"`{'`, `'.join(EMOTION_TRIGGERS)}`",
        f"",
        f"**How to respond:**",
        f"1. Acknowledge their feeling first — don't lead with data",
        f"2. Check today's steps and heart rate",
        f"3. Low activity + fatigue → suggest rest, offer water/food reminders",
        f"4. Abnormal HR (avg > 100 or < 50) → ask if they're okay",
        f"5. Keep it natural — you're their companion, not their doctor",
        f"6. One caring response, don't overwhelm with numbers",
        f"",
    ]

    return "\n".join(lines)


def main():
    days = 7
    do_sync = True

    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--no-sync":
            do_sync = False
        elif a == "--days" and i + 1 < len(args):
            days = int(args[i + 1])
        elif a == "--help" or a == "-h":
            print(__doc__)
            return

    if do_sync:
        sync_data()

    data = query_db(days=days)
    md = generate_markdown(data)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(md, encoding="utf-8")
    print(f"Health status → {OUTPUT_FILE}")

    # CLI summary
    print()
    if data and data["today"]:
        d, s, dist, kcal, _ = data["today"]
        print(f"Today ({d}): {s:,} steps | {dist/1000:.1f}km | {kcal:.0f} kcal")
    if data and data.get("heart_rate"):
        hr = data["heart_rate"]
        if hr["count"] > 0:
            print(f"Heart: {hr['avg']:.0f} avg bpm (latest: {hr['latest']:.0f})")


if __name__ == "__main__":
    main()
