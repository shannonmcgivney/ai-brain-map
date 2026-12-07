# AI Brain Map: a Claude skill

**Works in Claude Code only.** It reads your skills and session history on your own computer.

Say **"build my AI brain"** and Claude draws everything it does for you as a 3D constellation in your brand colors. You're in the center, your areas of work circle you, and every skill, recent session and scheduled routine is a dot you can click.

**[⬇️ Download ai-brain-map.zip](https://github.com/shannonmcgivney/ai-brain-map/releases/latest/download/ai-brain-map.zip)**

Use this link, not GitHub's green Code button, which zips the whole repo instead of just the skill.

Once you've built a few skills and run a few dozen sessions, you lose track of them. You forget what you named the skill that writes proposals, and last Tuesday's session is buried in a list. This skill gathers all of it into one page you can open every day. Search a word and everything else dims. Click a dot to see what it does, then copy the `/command` to run the skill or the link to reopen the session. Live work shows as moving sparks.

## What it does

| Step | What happens |
|---|---|
| **1. Brand** | Uses your name, 2 to 5 brand colors, Google Fonts, dark or light, and your logo. If you only have a logo, Claude picks the colors from it. |
| **2. Collect** | A script lists your skills, recent Claude Code sessions and scheduled tasks. It reads names, one-line descriptions, folders and dates, nothing more. |
| **3. Sort** | Claude groups everything into 5 to 12 areas named the way you talk about your work, and links skills that run in order. |
| **4. Build** | Writes one HTML page with your colors worked into the background, panels and each area's color. |
| **5. Open it daily** | Publishes it as a private Claude artifact (one link you can bookmark, also on your phone) or opens it in your browser. |
| **6. Keep it fresh** | Optional: a scheduled task rebuilds it every few hours and republishes only when something changed. |

## Install

```bash
git clone https://github.com/shannonmcgivney/ai-brain-map.git
cp -R ai-brain-map/skills/ai-brain-map ~/.claude/skills/
```

Or install the folder as a plugin (it has `.claude-plugin/plugin.json`). The scripts need Python 3, which macOS and most Linux systems already have. Nothing else to install.

## Try it

- "Build my AI brain in my brand colors: #0f9d8a, #f2a541 and #e4572e, dark background."
- "Make my AI brain from my logo at ~/Downloads/logo.png."
- "Sort my brain again. I started a podcast, give it its own area."

## What it won't do

- Read what's inside your sessions or skills beyond titles, one-line descriptions, folders and dates.
- Upload anything except the finished page, and only when you publish it.
- Make the page public. Session titles can mention clients, so look it over before you share the link.

## Works well with

- [Self-Improving Claude](https://github.com/shannonmcgivney/self-improving-claude): finds the skills you're missing. The brain map shows the ones you have.
- [Plan Board](https://github.com/shannonmcgivney/plan-board): lays out plans on a shared whiteboard.

## Teaching notes (for instructors)

A good first-week project once students have built a couple of skills. Have them name their own areas in step 3 instead of taking the first suggestion. Naming the areas of their work is the real exercise.

By McGivney Media.
