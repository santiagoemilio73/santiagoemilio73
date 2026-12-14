#!/usr/bin/env python3
"""Draw every SVG in assets/ from the text below plus live public GitHub data.

Standard library only. Set GITHUB_TOKEN to avoid the anonymous API rate limit.
"""
import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

USER = "santiagoemilio73"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
WEEKS = 12

BG, PANEL, LINE = "#0b0f0e", "#111816", "#22302c"
TEXT, DIM = "#e6f1ed", "#8ba39c"
GREEN, CYAN = "#34d399", "#22d3ee"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"

# (file slug, repository, status, description lines, technologies)
PROJECTS = [
    ("lidar", "LiDAR", "PROTOTYPE",
     ["ROS 2 node for a stationary VLP-16:", "learns the static room, then publishes",
      "static and moving points separately."],
     "Python · ROS 2 Jazzy · NumPy"),
    ("learning", "Learning-", "ONGOING",
     ["My C++ practice repo and roadmap,", "from the fundamentals toward",
      "USACO Silver."],
     "C++"),
    ("jamegam", "JameGam", "PROTOTYPE",
     ["Little Guy: a canvas platformer with", "shooting, a first level and a saved",
      "best time. Hack Club sponsored."],
     "JavaScript · HTML · CSS"),
    ("crane-sim", "crane_sim", "ONGOING",
     ["Team Unity + ROS 2 robot simulator.", "My part: auto-labelled sim images",
      "for training a RoboBoat detector."],
     "Python · C# · Unity · ROS 2"),
]


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com/{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        # An empty repository answers 204 with no body.
        return json.loads(response.read() or "[]")


def pages(path):
    page = 1
    while True:
        batch = api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def collect():
    """Count only public, non-fork repositories where USER wrote most commits."""
    repos = [r for r in pages(f"users/{USER}/repos?type=owner")
             if not r["fork"] and not r["private"] and r["name"] != USER]
    languages, dates, counted = {}, [], 0
    for repo in repos:
        if repo["size"] == 0:
            continue
        commits = list(pages(f"repos/{USER}/{repo['name']}/commits"))
        mine = [c for c in commits if (c.get("author") or {}).get("login") == USER]
        dates += [datetime.fromisoformat(c["commit"]["author"]["date"]) for c in mine]
        if len(mine) * 2 <= len(commits):
            continue
        counted += 1
        for name, size in api(f"repos/{USER}/{repo['name']}/languages").items():
            languages[name] = languages.get(name, 0) + size
    return {"repos": len(repos), "counted": counted, "languages": languages, "dates": dates}


def text(x, y, content, size=14, fill=TEXT, extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>'
            f"{escape(content)}</text>")


def svg(name, width, height, title, body, style=""):
    markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" font-family="{MONO}">'
        f"<title>{escape(title)}</title><style>{style}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" '
        f'fill="{BG}" stroke="{LINE}"/>{body}</svg>\n'
    )
    (ASSETS / name).write_text(markup, encoding="utf-8")


def waves(width, y, colour, opacity, seconds, height=7):
    """A seamless scrolling wake; the path is one period (120px) wider than the image."""
    d = f"M-120 {y}" + f"q30 {-height} 60 0t60 0" * (width // 120 + 2)
    return (f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="1.5" opacity="{opacity}">'
            f'<animateTransform attributeName="transform" type="translate" from="0 0" '
            f'to="120 0" dur="{seconds}s" repeatCount="indefinite"/></path>')


def radar(cx, cy, r, seconds=4):
    """Illustration of the LiDAR project: fixed returns in green, a moving cluster in cyan."""
    def at(angle, distance):
        a = math.radians(angle)
        return cx + distance * math.cos(a), cy + distance * math.sin(a)

    out = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r * k / 3:.0f}" fill="none" stroke="{LINE}"/>'
                  for k in (1, 2, 3))
    out += f'<path d="M{cx - r} {cy}H{cx + r}M{cx} {cy - r}V{cy + r}" stroke="{LINE}"/>'
    # The sweep: a fan of thin wedges that fades out behind the leading edge.
    fan = ""
    for i in range(14):
        (x1, y1), (x2, y2) = at(-5 * (i + 1), r), at(-5 * i, r)
        fan += (f'<path d="M{cx} {cy}L{x1:.1f} {y1:.1f}A{r} {r} 0 0 1 {x2:.1f} {y2:.1f}Z" '
                f'fill="{GREEN}" opacity="{.34 * (1 - i / 14):.3f}"/>')
    fan += f'<path d="M{cx} {cy}H{cx + r}" stroke="{GREEN}" stroke-width="2"/>'
    out += (f'<g>{fan}<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="{seconds}s" repeatCount="indefinite"/></g>')
    # Static returns (two walls of a room) light up as the sweep passes them.
    walls = [(a, 82 / abs(math.cos(math.radians(a - 205)))) for a in range(172, 240, 6)]
    walls += [(a, 78 / abs(math.cos(math.radians(a - 25)))) for a in range(2, 56, 6)]
    for angle, distance in walls:
        x, y = at(angle, min(distance, r - 6))
        out += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{GREEN}" class="ping" '
                f'style="animation-delay:{angle / 360 * seconds - seconds:.2f}s"/>')
    blob = "".join(f'<circle cx="{cx + dx}" cy="{cy + dy}" r="3" fill="{CYAN}"/>'
                   for dx, dy in [(0, 0), (7, -4), (6, 5), (13, 1), (-3, 7)])
    out += (f'<g transform="translate(-10 -48)">{blob}<animateTransform attributeName="transform" '
            'type="translate" values="-48 -34;30 -52;44 24;-6 50;-52 14;-48 -34" dur="14s" '
            'repeatCount="indefinite"/></g>')
    return out + f'<circle cx="{cx}" cy="{cy}" r="4" fill="{TEXT}"/>'


def header():
    grid = "".join(f'<path d="M{x} 1V299"/>' for x in range(40, 900, 40))
    grid += "".join(f'<path d="M1 {y}H899"/>' for y in range(40, 300, 40))
    body = (
        '<defs><clipPath id="frame"><rect width="900" height="300" rx="12"/></clipPath>'
        f'<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="240" y2="0" '
        f'spreadMethod="reflect"><stop offset="0" stop-color="{GREEN}"/>'
        f'<stop offset="1" stop-color="{CYAN}"/><animateTransform attributeName="gradientTransform" '
        'type="translate" from="0 0" to="480 0" dur="6s" repeatCount="indefinite"/></linearGradient>'
        '</defs><g clip-path="url(#frame)">'
        f'<g stroke="{LINE}" stroke-width=".6" opacity=".55">{grid}</g>'
        + waves(900, 262, CYAN, .45, 5) + waves(900, 274, GREEN, .3, 7)
        + waves(900, 287, CYAN, .18, 9)
        + text(48, 62, "~/santiago $ whoami", 14, DIM)
        + text(46, 134, "SANTIAGO", 56, TEXT, 'font-weight="700" textLength="300"')
        + text(346, 134, ".DEV", 56, "url(#shine)", 'font-weight="700" textLength="150"')
        + f'<rect x="504" y="92" width="14" height="46" fill="{GREEN}" class="cursor"/>'
        + text(48, 176, "Learning to build software that moves real things.", 16, TEXT)
        + text(48, 218, "C++  /  PYTHON  /  ROS 2  /  LINUX", 13, CYAN, 'letter-spacing="2"')
        + radar(728, 132, 108)
        + '</g>'
    )
    svg("header.svg", 900, 300, "SANTIAGO.DEV: learning to build software that moves real things",
        body,
        ".cursor{animation:b 1.1s steps(1) infinite}@keyframes b{50%{opacity:0}}"
        ".ping{opacity:.55;animation:p 4s linear infinite}"
        "@keyframes p{0%{opacity:1}60%,100%{opacity:.18}}")


def terminal():
    rows = [
        ("$ cat now.log", None),
        ("[cpp]", "working from fundamentals toward USACO Silver"),
        ("[aoc]", "Advent of Code 2026 in C++, day 1 is up"),
        ("[lidar]", "separating moving objects from a static room"),
        ("[roboboat]", "labelled sim images to train the boat's detector"),
    ]
    body = f'<path d="M1 38H899" stroke="{LINE}"/>'
    body += "".join(f'<circle cx="{x}" cy="20" r="5" fill="{c}"/>'
                    for x, c in [(22, LINE), (40, CYAN), (58, GREEN)])
    body += text(450, 25, "currently-building", 12, DIM, 'text-anchor="middle"')
    for i, (tag, message) in enumerate(rows):
        y = 72 + i * 28
        body += text(28, y, tag, 14, GREEN if message else DIM)
        if message:
            body += text(134, y, message, 14)
        # A background-coloured cover slides off to the right, so the line appears typed.
        body += (f'<rect x="24" y="{y - 16}" width="640" height="22" fill="{BG}" class="type" '
                 f'style="animation-delay:{.3 + i * .9:.1f}s"/>')
    y = 72 + len(rows) * 28
    body += text(28, y, "$", 14, DIM)
    body += f'<rect x="44" y="{y - 13}" width="9" height="16" fill="{GREEN}" class="cursor"/>'
    svg("terminal.svg", 900, 232, "Currently building: " +
        "; ".join(m for _, m in rows if m), body,
        ".type{transform-box:fill-box;transform-origin:100% 0;transform:scaleX(0);"
        "animation:t .8s steps(32) backwards}@keyframes t{from{transform:scaleX(1)}}"
        ".cursor{animation:b 1.1s steps(1) infinite}@keyframes b{50%{opacity:0}}")


def icon(slug):
    """A small animated mark in the bottom-right corner of each project card."""
    if slug == "lidar":
        return "".join(
            f'<circle cx="382" cy="162" r="{r}" fill="none" stroke="{CYAN}" class="i" '
            f'style="animation-delay:{i * .3}s"/>' for i, r in enumerate((3, 8, 13)))
    if slug == "learning":
        return (text(372, 168, "</>", 16, GREEN, 'text-anchor="middle"')
                + f'<rect x="388" y="155" width="7" height="15" fill="{GREEN}" class="i"/>')
    if slug == "jamegam":
        return (f'<path d="M352 174H398" stroke="{DIM}" stroke-width="2"/>'
                f'<rect x="360" y="160" width="9" height="13" rx="2" fill="{CYAN}" class="hop"/>'
                f'<rect x="374" y="164" width="6" height="2" fill="{GREEN}" class="shot"/>')
    # A boat bobbing on a scrolling wake.
    return (f'<g class="bob"><path d="M362 164H390L384 172H368Z" fill="{CYAN}"/>'
            f'<path d="M375 164V152L385 160H375" fill="{GREEN}"/></g>'
            f'<path d="M352 176q6 -4 12 0t12 0t12 0t12 0" fill="none" stroke="{DIM}" '
            f'stroke-width="1.5" class="i"/>')


def cards():
    for n, (slug, repo, status, lines, tech) in enumerate(PROJECTS):
        colour = GREEN if status == "ONGOING" else CYAN
        pill = len(status) * 7.5 + 20
        body = (
            f'<rect x="1.5" y="1.5" width="417" height="182" rx="11" fill="none" stroke="{colour}" '
            f'stroke-width="2" pathLength="100" stroke-dasharray="18 82" class="trace" '
            f'style="animation-delay:{-n * 1.5}s"/>'
            + text(22, 40, repo, 19, TEXT, 'font-weight="700"')
            + f'<rect x="{398 - pill}" y="23" width="{pill}" height="22" rx="11" '
              f'fill="{PANEL}" stroke="{colour}"/>'
            + text(398 - pill / 2, 38, status, 11, colour, 'text-anchor="middle"')
            + "".join(text(22, 74 + i * 21, line, 13.5, DIM) for i, line in enumerate(lines))
            + f'<path d="M22 138H398" stroke="{LINE}"/>'
            + text(22, 166, tech, 12.5, GREEN)
            + icon(slug)
        )
        svg(f"project-card-{slug}.svg", 420, 185, f"{repo} ({status.lower()})", body,
            ".trace{animation:r 6s linear infinite}@keyframes r{to{stroke-dashoffset:-100}}"
            ".i{animation:i 1.8s ease-in-out infinite}@keyframes i{50%{opacity:.2}}"
            ".hop{animation:h 1.4s ease-in-out infinite}@keyframes h{50%{transform:translateY(-14px)}}"
            ".bob{animation:o 2s ease-in-out infinite}@keyframes o{50%{transform:translateY(-4px)}}"
            ".shot{animation:s 1.4s linear infinite}@keyframes s{to{transform:translateX(22px);opacity:0}}")


def analytics(data, now):
    body = text(28, 36, "LANGUAGES", 13, CYAN, 'letter-spacing="2"')
    body += text(28, 55, "bytes in public repos I mostly wrote", 11, DIM)
    total = sum(data["languages"].values()) or 1
    top = sorted(data["languages"].items(), key=lambda kv: -kv[1])[:5]
    for i, (name, size) in enumerate(top):
        y, share = 86 + i * 26, size / total
        body += (text(28, y, name, 13)
                 + f'<rect x="134" y="{y - 10}" width="220" height="10" rx="5" fill="{PANEL}"/>'
                 + f'<rect x="134" y="{y - 10}" width="{max(share * 220, 4):.1f}" height="10" '
                   f'rx="5" fill="{GREEN if i % 2 == 0 else CYAN}" class="gx" '
                   f'style="animation-delay:{i * .15:.2f}s"/>'
                 + text(408, y, f"{share:.0%}", 12, DIM, 'text-anchor="end"'))

    monday = (now - timedelta(days=now.weekday())).date()
    starts = [monday - timedelta(weeks=WEEKS - 1 - i) for i in range(WEEKS)]
    counts = [sum(s <= d.astimezone(timezone.utc).date() < s + timedelta(weeks=1)
                  for d in data["dates"]) for s in starts]
    peak = max(counts) or 1
    body += f'<path d="M450 24V224" stroke="{LINE}"/>'
    body += text(478, 36, "COMMITS / WEEK", 13, CYAN, 'letter-spacing="2"')
    body += text(478, 55, f"my public commits, last {WEEKS} weeks: {sum(counts)}", 11, DIM)
    for i, count in enumerate(counts):
        x, h = 480 + i * 33, max(count / peak * 100, 2)
        body += (f'<rect x="{x}" y="{188 - h:.1f}" width="22" height="{h:.1f}" rx="3" '
                 f'fill="{GREEN if count else LINE}" class="gy" '
                 f'style="animation-delay:{i * .08:.2f}s"/>')
        if count:
            body += text(x + 11, 182 - h, str(count), 10, DIM, 'text-anchor="middle"')
    body += text(480, 207, f"{starts[0]:%b %d}", 10, DIM)
    body += text(865, 207, "this week", 10, DIM, 'text-anchor="end"')
    body += text(28, 224, f"{data['repos']} public source repos · "
                 f"updated {now:%Y-%m-%d}", 11, DIM)
    summary = ", ".join(f"{n} {s / total:.0%}" for n, s in top)
    svg("analytics.svg", 900, 245,
        f"Languages: {summary}. Public commits in the last {WEEKS} weeks: {sum(counts)}", body,
        ".gx,.gy{transform-box:fill-box}.gx{transform-origin:0 0;animation:x 1.2s ease-out backwards}"
        ".gy{transform-origin:0 100%;animation:y 1s ease-out backwards}"
        "@keyframes x{from{transform:scaleX(0)}}@keyframes y{from{transform:scaleY(0)}}")


def footer():
    body = (waves(900, 50, CYAN, .3, 6, 5)
            + text(28, 37, "santiago@dev:~$", 14, GREEN, 'textLength="126"')
            + text(166, 37, "exit  # thanks for stopping by", 14, DIM)
            + f'<rect x="430" y="24" width="9" height="17" fill="{GREEN}" class="c"/>')
    svg("footer.svg", 900, 60, "Terminal sign-off: thanks for stopping by", body,
        ".c{animation:b 1.1s steps(1) infinite}@keyframes b{50%{opacity:0}}")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    data = collect()  # fetch first, so an API failure leaves the old files alone
    header()
    terminal()
    cards()
    analytics(data, now)
    footer()
    print(f"{data['repos']} repos, {data['counted']} counted for languages:",
          data["languages"])
