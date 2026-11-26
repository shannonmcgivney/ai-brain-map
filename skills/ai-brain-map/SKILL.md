---
name: ai-brain-map
description: Builds a visual "AI brain" - a 3D, spinning constellation of every Claude skill, recent Claude Code session and scheduled routine on this computer, grouped into areas of work, in the user's own brand colors, fonts and logo. Search finds anything, and clicking a dot shows what it does with a one-click copy to run the skill or reopen the session. Can refresh itself on a schedule. Use when someone says "build my AI brain", "show me all my agents", "visual map of my skills", "agent dashboard", "where's that skill I made", "I can't find my sessions", "brand my AI brain", "refresh my brain map", "sort my brain", or wants to see all the work Claude is doing in one picture, even if they don't say "map".
---

# AI Brain Map

Turns everything Claude does for someone into one picture they can open every day: a slowly spinning 3D cluster of dots. The person sits in the center. Around them are their areas of work (for example Marketing, Clients, Courses, Admin), and around each area are the skills, sessions and scheduled routines that belong to it. Moving sparks show work that's live right now. It's styled in their brand.

It reads only names, short descriptions, folders and dates on this computer. Nothing is uploaded except the finished page, and only if they publish it as a private Claude artifact.

Scripts (Python 3 standard library, nothing to install) live in `~/.claude/skills/ai-brain-map/`:
- `scripts/collect.py` writes `inventory.json`: every skill, recent session and routine.
- `scripts/build.py` turns `inventory.json` + `map.json` + `brand.json` into one HTML page.
- `assets/template.html` is the page design. Its colors and fonts come from `brand.json`.

`B=~/.claude/skills/ai-brain-map` below. Keep the person's files in one folder, `~/ai-brain/` unless they name another. Don't use a cloud-synced Desktop or Documents folder: sync tools can make duplicate copies of a file while a script is writing it.

## 1. Brand

Look for brand facts before asking: a brand or style file in the project, CLAUDE.md, a design system, their website's colors. Then confirm or ask for only what's missing, in one message:

1. **Name** for the page (their name or business, e.g. "Bloom Studio"), and who sits in the center (usually their first name).
2. **Colors:** 2 to 5 hex codes, in the order they'd like a gradient to run. If they only have a logo, read the logo image and pick its main colors yourself, then show them.
3. **Fonts:** a heading font and a body font from Google Fonts. Default: Poppins and Inter.
4. **Dark or light** background. Dark looks most like a night sky and suits most brands.
5. **Logo** (optional): a PNG, SVG or WebP file path, under 400 KB.

Write `~/ai-brain/brand.json`:

```json
{
  "name": "Bloom Studio",
  "center": "Maya",
  "colors": ["#0f9d8a", "#f2a541", "#e4572e"],
  "headingFont": "DM Serif Display",
  "bodyFont": "DM Sans",
  "theme": "dark",
  "logo": "~/ai-brain/logo.png",
  "heading": "AI Brain",
  "subtitle": "Every skill, session and routine, grouped by area of work."
}
```

The page's background, panels, text and focus colors are worked out from these colors, and each area gets its own color along the brand gradient, adjusted so dots stay readable on the background.

## 2. Collect

```bash
python3 $B/scripts/collect.py --out ~/ai-brain/inventory.json
```

Options: `--days 30` (how far back to look for sessions), `--max-sessions 40`, `--skills-dir <folder>` for skills kept somewhere else, such as a project's `.claude/skills`.

**In the Claude desktop app** you may have a tool that lists sessions (with titles, pins and what's running) and one that lists scheduled tasks. If so, use them: save each tool's raw JSON output to `~/ai-brain/raw/sessions.json` and `~/ai-brain/raw/tasks.json`, then add `--sessions-json ~/ai-brain/raw/sessions.json --tasks-json ~/ai-brain/raw/tasks.json`. Their session links reopen the session in the app with one click. Without them, sessions come from Claude Code's own logs and each one gets a `claude --resume` command to copy.

## 3. Sort it into areas (your judgment)

Read `inventory.json` and write `~/ai-brain/map.json`. This is where the map becomes theirs, so base the areas on the work you actually see, not on a generic list.

- **5 to 12 areas.** Name them the way the person talks about their work ("Client proposals", "YouTube", "Job hunt"), not by tool names. Give each a one-line `desc` and a few `keywords`. New items get placed by matching those keywords.
- **assign:** every item id goes to one area. Look at a session's title, folder and group, and a skill's description.
- **chains:** skills meant to run in order (numbered steps, a pipeline). They're drawn as linked lines.
- **uses:** which skill a routine runs, if any.
- **hide:** items that would clutter the map, such as each separate run of the same routine, test sessions or empty sessions.

```json
{
  "areas": [
    {"id": "content", "name": "Content", "desc": "Posts, reels and newsletters.", "keywords": ["post", "reel", "newsletter", "instagram"]},
    {"id": "clients", "name": "Clients", "desc": "Proposals, follow-ups and the pipeline.", "keywords": ["proposal", "client", "lead"]}
  ],
  "assign": {"skill:reel-script": "content", "session:4f1c...": "clients"},
  "chains": [["skill:video-01-script", "skill:video-02-cut"]],
  "uses": {"routine:daily-digest": "skill:news-digest"},
  "hide": ["session:9a2b..."]
}
```

Tell the person the areas in one or two sentences and change them if they want. Without a `map.json` the build still works: it groups skills by name prefix, which is a rough start.

## 4. Build

```bash
python3 $B/scripts/build.py --inventory ~/ai-brain/inventory.json --map ~/ai-brain/map.json \
  --brand ~/ai-brain/brand.json --out ~/ai-brain/ai-brain.html
```

It prints how many areas and items went in, and how many landed in "Not sorted yet". If that number isn't zero, add those items to `map.json` and build again.

## 5. Put it where they'll open it every day

- **Claude artifact (best, when you have the Artifact tool):** publish `~/ai-brain/ai-brain.html` as a private artifact. Save the URL to `~/ai-brain/artifact-url.txt` and always republish to that URL, so their bookmark keeps working. They can open it on their phone too and add it to their home screen.
- **Otherwise:** open the file in their browser (`open` on Mac, `start` on Windows, `xdg-open` on Linux) and tell them to bookmark it. It loads one script from a public CDN, so it needs an internet connection.

Then explain in a few lines: drag to spin, scroll to zoom, search to dim everything else, click a dot for what it does and a copy button.

## 6. Keep it fresh (ask first)

It's a snapshot. To keep it current, offer a scheduled task on their computer (Claude desktop: Scheduled; or their own scheduler) that runs steps 2 and 4 with `--skip-unchanged` added to the build, and republishes only when the build prints `CHANGED`. Every 2 hours during the workday is plenty, and a morning-only run is fine too. Each run is small: two list calls, two scripts and one publish. A smaller, faster model handles it well. The computer must be awake for it to run. A cloud routine can't do this job because it can't see the local skills folder.

Creating a scheduled task is a standing change on their computer, so get a clear yes before you make it.

## When they come back

- "Refresh my brain map": run steps 2 and 4, then republish.
- "Sort my brain": re-read the inventory, update `map.json` (new areas, "Not sorted yet" items, new chains), then build and republish.
- "Change my colors" or "new logo": edit `brand.json`, then build and republish.

## What it won't do

- Read the contents of sessions or skills beyond titles, one-line descriptions, folders and dates.
- Upload anything except the finished page, and only when they publish it.
- Make the page public. A Claude artifact starts private. Session titles can mention clients, so remind them to look it over before they share it.

## Teaching notes (for instructors)

A good first-week project for students who've just started building skills. It shows them how much they've already made, makes the idea of agents grouped by area of work concrete, and gives them a reason to name their skills and sessions well. Have students sort their own areas in step 3 instead of accepting the first suggestion, because naming the areas of their work is the useful exercise here.
