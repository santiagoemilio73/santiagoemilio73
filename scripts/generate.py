#!/usr/bin/env python3
"""Draw every SVG in assets/ from the text below plus live public GitHub data.

Standard library only. Set GITHUB_TOKEN to avoid the anonymous API rate limit.
"""
import json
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
    ("status-light", "status_light", "EXPERIMENT",
     ["Keyboard controller that drives a", "RoboBoat status light over serial,",
      "with radar, sonar and draw modes."],
     "Python · pyserial"),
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


def header():
    grid = "".join(f'<path d="M{x} 1V259" />' for x in range(40, 900, 40))
    grid += "".join(f'<path d="M1 {y}H899" />' for y in range(40, 260, 40))
    route = "M560 196 C610 196 610 92 668 92 S735 168 782 150 S820 60 858 64"
    buoys = "".join(
        f'<circle cx="{x}" cy="{y}" r="5" fill="{c}" class="blink" '
        f'style="animation-delay:{d}s"/>'
        for x, y, c, d in [(668, 92, GREEN, 0), (782, 150, CYAN, .8), (858, 64, GREEN, 1.6)])
    body = (
        f'<g stroke="{LINE}" stroke-width=".6" opacity=".55">{grid}</g>'
        + text(48, 58, "~/santiago $ whoami", 14, DIM)
        + text(46, 130, "SANTIAGO", 56, TEXT, 'font-weight="700" textLength="300"')
        + text(346, 130, ".DEV", 56, GREEN, 'font-weight="700" textLength="150"')
        + f'<rect x="504" y="88" width="14" height="46" fill="{GREEN}" class="cursor"/>'
        + text(48, 172, "Learning to build software that moves real things.", 16, TEXT)
        + text(48, 216, "C++  /  PYTHON  /  ROS 2  /  LINUX", 13, CYAN, 'letter-spacing="2"')
        + f'<path d="{route}" fill="none" stroke="{LINE}" stroke-width="2"/>'
        + f'<path d="{route}" fill="none" stroke="{CYAN}" stroke-width="2" '
          'stroke-dasharray="6 10" class="flow"/>'
        + buoys
        + f'<circle r="6" fill="{TEXT}"><animateMotion dur="9s" repeatCount="indefinite" '
          f'path="{route}"/></circle>'
    )
    svg("header.svg", 900, 260, "SANTIAGO.DEV: learning to build software that moves real things",
        body,
        ".cursor{animation:b 1.1s steps(1) infinite}@keyframes b{50%{opacity:0}}"
        ".flow{animation:f 1.6s linear infinite}@keyframes f{to{stroke-dashoffset:-32}}"
        ".blink{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.3}}")


def terminal():
    rows = [
        ("$ cat now.log", None),
        ("[cpp]      ", "working from fundamentals toward USACO Silver"),
        ("[aoc]      ", "Advent of Code 2026 in C++, day 1 is up"),
        ("[lidar]    ", "separating moving objects from a static room"),
        ("[roboboat] ", "tooling for an autonomous surface vehicle"),
    ]
    body = f'<path d="M1 38H899" stroke="{LINE}"/>'
    body += "".join(f'<circle cx="{x}" cy="20" r="5" fill="{c}"/>'
                    for x, c in [(22, LINE), (40, CYAN), (58, GREEN)])
    body += text(450, 25, "currently-building", 12, DIM, 'text-anchor="middle"')
    for i, (tag, message) in enumerate(rows):
        line = (text(28, 72 + i * 28, tag, 14, GREEN if message else DIM,
                     'xml:space="preserve"'))
        if message:
            line += text(134, 72 + i * 28, message, 14)
        body += f'<g class="row" style="animation-delay:{i * .35}s">{line}</g>'
    svg("terminal.svg", 900, 205, "Currently building: " +
        "; ".join(m for _, m in rows if m), body,
        ".row{animation:in .5s ease-out backwards}@keyframes in{from{opacity:0}}")


def cards():
    for slug, repo, status, lines, tech in PROJECTS:
        colour = GREEN if status == "ONGOING" else CYAN
        pill = len(status) * 7.5 + 20
        body = (
            f'<rect x="1" y="1" width="418" height="3" fill="{colour}" opacity=".8"/>'
            + text(22, 40, repo, 19, TEXT, 'font-weight="700"')
            + f'<rect x="{398 - pill}" y="23" width="{pill}" height="22" rx="11" '
              f'fill="{PANEL}" stroke="{colour}"/>'
            + text(398 - pill / 2, 38, status, 11, colour, 'text-anchor="middle"')
            + "".join(text(22, 74 + i * 21, line, 13.5, DIM) for i, line in enumerate(lines))
            + f'<path d="M22 140H398" stroke="{LINE}"/>'
            + text(22, 165, tech, 12.5, GREEN)
        )
        svg(f"project-card-{slug}.svg", 420, 185, f"{repo} ({status.lower()})", body)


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
                   f'rx="5" fill="{GREEN if i % 2 == 0 else CYAN}"/>'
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
                 f'fill="{GREEN if count else LINE}"/>')
        if count:
            body += text(x + 11, 182 - h, str(count), 10, DIM, 'text-anchor="middle"')
    body += text(480, 207, f"{starts[0]:%b %d}", 10, DIM)
    body += text(865, 207, "this week", 10, DIM, 'text-anchor="end"')
    body += text(28, 224, f"{data['repos']} public source repos · "
                 f"updated {now:%Y-%m-%d}", 11, DIM)
    summary = ", ".join(f"{n} {s / total:.0%}" for n, s in top)
    svg("analytics.svg", 900, 245,
        f"Languages: {summary}. Public commits in the last {WEEKS} weeks: {sum(counts)}", body)


def footer():
    body = (text(28, 37, "santiago@dev:~$", 14, GREEN, 'textLength="126"')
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
