#!/usr/bin/env python3
"""Renders the AI Brain map (one self-contained HTML page) from three small files.

  inventory.json  what exists (from collect.py)
  map.json        how it's grouped: areas, which area each item belongs to, pipelines
  brand.json      name, colors, fonts, light or dark, optional logo

Usage:
  python3 build.py --inventory inventory.json --map map.json --brand brand.json --out ai-brain.html [--skip-unchanged]

Items that map.json doesn't place yet are sorted by keyword into the closest area,
or into "Not sorted yet", so a new skill or session always shows up.
Standard library only.
"""
import argparse
import base64
import colorsys
import datetime as dt
import hashlib
import json
import mimetypes
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "template.html")


# ---------- color helpers ----------
def hex_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02x}" for c in rgb)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def lum(rgb):
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def rgba(rgb, a):
    return f"rgba({round(rgb[0]*255)}, {round(rgb[1]*255)}, {round(rgb[2]*255)}, {a})"


def readable(rgb, dark):
    """Nudge a color so dots stay visible on the page background."""
    h, l, s = colorsys.rgb_to_hls(*rgb)
    if dark:
        l = max(l, 0.55)
    else:
        l = min(l, 0.45)
    return colorsys.hls_to_rgb(h, l, max(s, 0.45))


def palette(colors, n, dark):
    stops = [hex_rgb(c) for c in colors] or [hex_rgb("#6c5ce7")]
    if len(stops) == 1:
        h, l, s = colorsys.rgb_to_hls(*stops[0])
        stops = [colorsys.hls_to_rgb((h + k / 6) % 1, l, s) for k in range(4)]
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(stops) - 1)
        j = min(int(t), len(stops) - 2)
        out.append(rgb_hex(readable(mix(stops[j], stops[j + 1], t - j), dark)))
    return out


def tokens(brand):
    dark = brand.get("theme", "dark") != "light"
    cols = [hex_rgb(c) for c in brand.get("colors", ["#6c5ce7", "#00b894"])]
    first, last = cols[0], cols[-1]
    darkest = min(cols, key=lum)
    if dark:
        bg = mix(darkest, (0, 0, 0), 0.86)
        fg, muted = (0.93, 0.92, 0.98), mix((0.93, 0.92, 0.98), bg, 0.38)
        t = {"--bg": rgb_hex(bg), "--panel": rgba(mix(bg, (1, 1, 1), 0.05), 0.88), "--fg": rgb_hex(fg), "--muted": rgb_hex(muted),
             "--field": "rgba(255,255,255,0.06)", "--core": "#ffffff", "--dim": rgba(muted, 0.18), "--spine": "rgba(255,255,255,0.10)",
             "--good": "#4fd99a", "color-scheme": "dark"}
    else:
        bg = mix(max(cols, key=lum), (1, 1, 1), 0.95)
        fg, muted = (0.09, 0.09, 0.13), (0.38, 0.38, 0.45)
        t = {"--bg": rgb_hex(bg), "--panel": rgba((1, 1, 1), 0.9), "--fg": rgb_hex(fg), "--muted": rgb_hex(muted),
             "--field": "rgba(0,0,0,0.05)", "--core": rgb_hex(fg), "--dim": rgba(muted, 0.15), "--spine": "rgba(0,0,0,0.10)",
             "--good": "#1f8f5a", "color-scheme": "light"}
    acc = readable(first, dark)
    t.update({
        "--line": rgba(readable(last, dark), 0.25), "--focus": rgb_hex(readable(last, dark)),
        "--chain": rgba(acc, 0.5), "--link": rgba(readable(mix(first, last, 0.5), dark), 0.25), "--spark": rgb_hex(mix(acc, (1, 1, 1), 0.35) if dark else acc),
        "--gradient": "linear-gradient(90deg, " + ", ".join(brand.get("colors", ["#6c5ce7", "#00b894"])) + ")",
        "--skill": rgb_hex(mix(acc, hex_rgb(t["--fg"]), 0.6)),
        "--session": rgb_hex(acc), "--routine": t["--good"],
    })
    return t, dark


# ---------- grouping ----------
def words(s):
    return set(w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 2)


def auto_areas(inv):
    """Fallback when there's no map.json yet: group skills by their name prefix."""
    prefix = {}
    for s in inv["skills"]:
        prefix.setdefault(s["name"].split("-")[0], []).append(s["id"])
    areas, assign = [], {}
    for p, ids in sorted(prefix.items(), key=lambda kv: -len(kv[1])):
        if len(ids) >= 3:
            areas.append({"id": p, "name": p.capitalize(), "desc": f"Skills whose names start with {p}-."})
            assign.update({i: p for i in ids})
    areas += [{"id": "skills", "name": "Other skills", "desc": "Skills not grouped yet."},
              {"id": "sessions", "name": "Sessions", "desc": "Recent Claude sessions."},
              {"id": "routines", "name": "Routines", "desc": "Scheduled tasks."}]
    for s in inv["skills"]:
        assign.setdefault(s["id"], "skills")
    for s in inv["sessions"]:
        assign[s["id"]] = "sessions"
    for r in inv["routines"]:
        assign[r["id"]] = "routines"
    return {"areas": areas, "assign": assign}


def place(item, areas, assign):
    if item["id"] in assign:
        return assign[item["id"]]
    best, score = None, 0
    iw = words(item["name"]) | words(item.get("desc", "")) | words(item.get("group") or "")
    for a in areas:
        aw = words(a["name"]) | words(a.get("desc", "")) | set(k.lower() for k in a.get("keywords", []))
        sc = len(iw & aw)
        if sc > score:
            best, score = a["id"], sc
    return best or "unsorted"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", required=True)
    ap.add_argument("--map")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-unchanged", action="store_true")
    a = ap.parse_args()

    inv = json.load(open(os.path.expanduser(a.inventory)))
    brand = json.load(open(os.path.expanduser(a.brand)))
    mp = json.load(open(os.path.expanduser(a.map))) if a.map and os.path.exists(os.path.expanduser(a.map)) else auto_areas(inv)
    areas, assign, hide = mp["areas"], mp.get("assign", {}), set(mp.get("hide", []))

    today = dt.date.today()
    items = []
    for kind, key in (("skill", "skills"), ("session", "sessions"), ("routine", "routines")):
        for it in inv[key]:
            if it["id"] in hide:
                continue
            it = dict(it, type=kind, area=place(it, areas, assign))
            if kind == "session":
                try:
                    recent = (today - dt.date.fromisoformat(it.get("last", ""))).days <= 1
                except ValueError:
                    recent = False
                it["active"] = bool(it.get("running")) or recent
            if kind == "routine":
                it["active"] = not it.get("paused")
                it["uses"] = mp.get("uses", {}).get(it["id"])
            items.append(it)
    if any(i["area"] == "unsorted" for i in items) and not any(x["id"] == "unsorted" for x in areas):
        areas = areas + [{"id": "unsorted", "name": "Not sorted yet", "desc": "New items. Ask Claude to sort them into an area."}]
    used = {i["area"] for i in items}
    areas = [x for x in areas if x["id"] in used]

    tk, dark = tokens(brand)
    for x, c in zip(areas, palette(brand.get("colors", []), len(areas), dark)):
        x["color"] = x.get("color") or c

    data = {"center": brand.get("center") or brand.get("name", "You"), "areas": areas, "items": items, "chains": mp.get("chains", [])}
    digest = hashlib.sha256(json.dumps([data, brand], sort_keys=True).encode()).hexdigest()
    out = os.path.expanduser(a.out)
    hash_file = out + ".hash"
    if a.skip_unchanged and os.path.exists(hash_file) and open(hash_file).read().strip() == digest:
        print("UNCHANGED: nothing new since the last build")
        return
    data["asOf"] = dt.datetime.now().strftime("%b %-d, %-I:%M %p") if os.name != "nt" else dt.datetime.now().strftime("%b %d, %I:%M %p")

    logo = ""
    if brand.get("logo") and os.path.exists(os.path.expanduser(brand["logo"])):
        p = os.path.expanduser(brand["logo"])
        if os.path.getsize(p) < 400_000:
            mime = mimetypes.guess_type(p)[0] or "image/png"
            logo = f'<img alt="" src="data:{mime};base64,{base64.b64encode(open(p, "rb").read()).decode()}">'

    head, body = brand.get("headingFont", "Poppins"), brand.get("bodyFont", "Inter")
    fonts = "&family=".join(f"{f.replace(' ', '+')}:wght@400;500;600;700" for f in dict.fromkeys([head, body]))
    tok_css = "\n".join(f"  {k}: {v};" for k, v in tk.items())
    name = brand.get("name", "My")
    title = brand.get("title") or f"{name} AI Brain"
    html = open(TEMPLATE).read()
    for k, v in {"__TITLE__": title, "__FONTS__": fonts, "__TOKENS__": tok_css, "__HEAD__": head, "__BODY__": body,
                 "__LOGO__": logo, "__HEADING__": brand.get("heading", "AI Brain"),
                 "__SUBTITLE__": brand.get("subtitle", "Every skill, session and routine, grouped by area of work.")}.items():
        html = html.replace(k, v)
    html = html.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w").write(html)
    open(hash_file, "w").write(digest)
    unsorted = sum(1 for i in items if i["area"] == "unsorted")
    print(f"CHANGED: built {out} with {len(areas)} areas and {len(items)} items" + (f" ({unsorted} not sorted yet)" if unsorted else ""))


if __name__ == "__main__":
    main()
