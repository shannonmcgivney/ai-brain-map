#!/usr/bin/env python3
"""Collects everything that goes on the AI Brain map into inventory.json.

Reads, on this computer only:
  - skills:   ~/.claude/skills/*/SKILL.md (plus any extra folders passed with --skills-dir)
  - sessions: Claude Code session logs in ~/.claude/projects/*/*.jsonl (title, folder, last active)
  - routines: Claude desktop scheduled tasks in ~/.claude/scheduled-tasks/*/SKILL.md

Nothing leaves the machine. Standard library only.

Usage:
  python3 collect.py --out ~/ai-brain/inventory.json [--days 30] [--max-sessions 40]
                     [--skills-dir PATH ...] [--sessions-json FILE] [--tasks-json FILE]

--sessions-json / --tasks-json take the raw JSON from the Claude desktop app's
session list and scheduled-task list tools, when Claude has them. They replace
what the log files give, because the app knows titles, pins and what's running.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re

HOME = os.path.expanduser("~")


def frontmatter(path, limit=6000):
    text = open(path, errors="ignore").read(limit)
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    block = m.group(1) if m else ""
    out = {}
    for key in ("name", "description"):
        km = re.search(rf"^{key}:\s*(.+?)(?=^[\w-]+:|\Z)", block, re.S | re.M)
        if km:
            out[key] = re.sub(r"\s+", " ", km.group(1)).strip().strip("\"'>|-").strip()
    return out


def first_sentence(text, cap=260):
    s = re.split(r"(?<=[.!?])\s", text or "")[0]
    return s[:cap]


def collect_skills(dirs):
    seen, skills = set(), []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(os.path.expanduser(d), "*", "SKILL.md"))):
            folder = os.path.basename(os.path.dirname(p))
            if folder in seen or folder.endswith("-workspace"):
                continue
            seen.add(folder)
            fm = frontmatter(p)
            skills.append({"id": "skill:" + folder, "name": fm.get("name", folder), "desc": first_sentence(fm.get("description", ""))})
    return skills


def session_from_log(path):
    title = agent = first_prompt = cwd = None
    with open(path, errors="ignore") as f:
        for line in f:
            if '"custom-title"' in line or '"agent-name"' in line or (first_prompt is None and '"type":"user"' in line):
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") == "custom-title":
                    title = o.get("customTitle") or title
                elif o.get("type") == "agent-name":
                    agent = o.get("agentName") or agent
                elif o.get("type") == "user" and first_prompt is None and not o.get("isSidechain"):
                    c = (o.get("message") or {}).get("content")
                    if isinstance(c, list):
                        c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                    if isinstance(c, str) and c.strip() and not c.lstrip().startswith("<"):
                        first_prompt = re.sub(r"\s+", " ", c).strip()[:70]
                    cwd = o.get("cwd") or cwd
            elif cwd is None and '"cwd"' in line:
                m = re.search(r'"cwd":"([^"]+)"', line)
                if m:
                    cwd = m.group(1)
    name = title or agent or first_prompt
    if not name:
        return None
    sid = os.path.splitext(os.path.basename(path))[0]
    last = dt.datetime.fromtimestamp(os.path.getmtime(path))
    return {"id": "session:" + sid, "name": name, "last": last.date().isoformat(), "folder": cwd or "",
            "open": f'cd "{cwd}" && claude --resume {sid}' if cwd else f"claude --resume {sid}"}


def collect_sessions(days, cap):
    cutoff = dt.datetime.now().timestamp() - days * 86400
    logs = [p for p in glob.glob(os.path.join(HOME, ".claude", "projects", "*", "*.jsonl")) if os.path.getmtime(p) >= cutoff]
    logs.sort(key=os.path.getmtime, reverse=True)
    out = []
    for p in logs:
        s = session_from_log(p)
        if s:
            out.append(s)
        if len(out) >= cap:
            break
    return out


def sessions_from_app(raw, cap):
    out = []
    for s in raw:
        if s.get("isArchived"):
            continue
        sid = s["sessionId"]
        out.append({"id": "session:" + sid, "name": s.get("title") or "Untitled session",
                    "last": (s.get("lastActivityAt") or "")[:10], "folder": s.get("cwd", ""),
                    "pinned": bool(s.get("pinned")), "running": bool(s.get("isRunning")),
                    "group": (s.get("group") or {}).get("name"),
                    "open": s.get("link") or f"claude://claude.ai/epitaxy/{sid}"})
    return out[:cap]


def collect_routines(tasks_raw):
    out = []
    if tasks_raw is not None:
        for t in tasks_raw:
            if t.get("fireAt") or not t.get("cronExpression"):
                continue
            out.append({"id": "routine:" + t["taskId"], "name": t.get("title") or t["taskId"].replace("-", " ").capitalize(),
                        "desc": t.get("description", ""), "when": t.get("schedule", ""), "paused": not t.get("enabled", True)})
        return out
    for p in sorted(glob.glob(os.path.join(HOME, ".claude", "scheduled-tasks", "*", "SKILL.md"))):
        fm = frontmatter(p)
        tid = os.path.basename(os.path.dirname(p))
        out.append({"id": "routine:" + tid, "name": fm.get("name", tid).replace("-", " ").capitalize(),
                    "desc": first_sentence(fm.get("description", "")), "when": "See Scheduled in the Claude app"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--max-sessions", type=int, default=40)
    ap.add_argument("--skills-dir", action="append", default=[])
    ap.add_argument("--sessions-json")
    ap.add_argument("--tasks-json")
    a = ap.parse_args()

    skills = collect_skills([os.path.join(HOME, ".claude", "skills")] + a.skills_dir)
    tasks_raw = json.load(open(a.tasks_json)) if a.tasks_json else None
    routines = collect_routines(tasks_raw)
    if a.sessions_json:
        sessions = sessions_from_app(json.load(open(a.sessions_json)), a.max_sessions)
    else:
        sessions = collect_sessions(a.days, a.max_sessions)
    routine_names = {r["name"].lower() for r in routines}
    sessions = [s for s in sessions if s["name"].lower() not in routine_names]  # leave out each run of a routine

    inv = {"collected": dt.datetime.now().isoformat(timespec="minutes"), "skills": skills, "sessions": sessions, "routines": routines}
    os.makedirs(os.path.dirname(os.path.abspath(os.path.expanduser(a.out))), exist_ok=True)
    json.dump(inv, open(os.path.expanduser(a.out), "w"), indent=1)
    print(f"inventory: {len(skills)} skills, {len(sessions)} sessions, {len(routines)} routines -> {a.out}")


if __name__ == "__main__":
    main()
