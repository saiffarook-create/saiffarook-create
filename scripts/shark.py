#!/usr/bin/env python3
"""
Shark vs. contribution graph (O2S Labs panel).

Fetches a GitHub user's contribution calendar and renders an animated SVG
where a shark sweeps across the year and eats every green square.
Standard library only, so the GitHub Action needs no installs.

Usage:
  python3 scripts/shark.py --user saiffarook-create --out dist
  python3 scripts/shark.py --input seed.json --out dist      # offline
  seed.json: {"cells": [{"row", "col", "level", "count", "date"}, ...]}
"""
import argparse
import datetime
import json
import math
import os
import re
import sys
import urllib.request

# ---------------------------------------------------------------- data ----

LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

GQL = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { weekday date contributionCount contributionLevel } }
      }
    }
  }
}
"""


def fetch_graphql(user, token):
    body = json.dumps({"query": GQL, "variables": {"login": user}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "shark-graph",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    cells = []
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            cells.append({"row": day["weekday"], "col": col, "date": day["date"],
                          "count": day["contributionCount"],
                          "level": LEVELS.get(day["contributionLevel"], 0)})
    return cells


def fetch_html(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "shark-graph"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    tips = {}
    for tid, body in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        m = re.match(r"\s*(\d+)", body)
        tips[tid] = int(m.group(1)) if m else 0
    cells = []
    for td in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        m = re.search(r'id="(contribution-day-component-(\d+)-(\d+))"', td)
        lv = re.search(r'data-level="(\d)"', td)
        dt = re.search(r'data-date="([\d-]+)"', td)
        if m and lv:
            cells.append({"row": int(m.group(2)), "col": int(m.group(3)), "level": int(lv.group(1)),
                          "date": dt.group(1) if dt else "", "count": tips.get(m.group(1), 0)})
    if not cells:
        raise RuntimeError("no cells found in contributions page")
    return cells


def load_cells(args):
    if args.input:
        with open(args.input) as f:
            return json.load(f)["cells"]
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            return fetch_graphql(args.user, token)
        except Exception as e:  # fall back to the public page
            print(f"graphql failed ({e}); trying the public page", file=sys.stderr)
    return fetch_html(args.user)


# -------------------------------------------------------------- layout ----

W, H = 1200, 460
PITCH, CELL, RADIUS = 21, 16, 3.5
TOP = 108
SHARK_SCALE = 1.5
SPEED = 190.0          # px per second while hunting
EAT_FADE = 0.18        # s for a square to vanish
REGROW_GAP = 0.35      # s after the shark leaves before regrowth starts
REGROW_SWEEP = 1.3     # s for the regrowth wave to cross the grid
REGROW_POP = 0.35      # s for one square to pop back
TAIL_PAUSE = 0.8       # s of calm before the next lap
SAMPLE_DT = 1 / 24     # keyframe spacing for the shark
MAX_TILT = 42          # degrees

# O2S Labs brand: ink ground, lime highlight
PAPER, SAND, INK, INK2, LIME = "#F6F3EC", "#ECE7DB", "#131310", "#2B2A25", "#D3F23A"
LINE, DIM, TEAL, CORAL = "#CDC7B7", "#8C877B", "#6ED3C1", "#FF8A70"
EMPTY = "#22211C"


def mix(a, b, t):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


LEVEL_FILL = [EMPTY] + [mix(INK2, LIME, t) for t in (0.32, 0.55, 0.78, 1.0)]
SHARK_COLORS = {"top": "#9C9686", "bottom": "#DDD7C8", "belly": PAPER, "fin": "#827C6D",
                "line": INK, "mouth": INK, "bubble": SAND, "ring": LIME}

GLYPHS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "glyphs.json")))


def gtext(s, x, y, size, font="mono", fill=PAPER, anchor="start", track=0.0):
    """Lay out text from the pre-outlined brand glyph table."""
    table = GLYPHS[font]
    sc = size / 1000
    adv = [table.get(ch, table.get(" ", [500, ""]))[0] * sc for ch in s]
    w = sum(adv) + track * size * max(0, len(s) - 1)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    parts, cx = [], x
    for ch, a in zip(s, adv):
        d = table.get(ch, [0, ""])[1]
        if d:
            parts.append(f'<path transform="translate({cx:.1f} {y}) scale({sc:.4f})" d="{d}"/>')
        cx += a + track * size
    return f'<g fill="{fill}">{"".join(parts)}</g>'


def grid_left(ncols):
    return (W - (ncols * PITCH - (PITCH - CELL))) / 2


def cell_center(r, c, left):
    return left + c * PITCH + CELL / 2, TOP + r * PITCH + CELL / 2


# ---------------------------------------------------------------- path ----

def plan_route(cells, left):
    """Column sweep: left to right, zig-zagging through each column's food."""
    food = {}
    for cl in cells:
        if cl["level"] > 0:
            food.setdefault(cl["col"], []).append(cl["row"])
    mid_y = TOP + 3 * PITCH + CELL / 2
    y_min, y_max = TOP - 2, TOP + 6 * PITCH + CELL + 2

    pts, eat_idx = [], []
    cur_y = mid_y
    if food:
        first_col = min(food)
        cur_y = cell_center(min(food[first_col]), first_col, left)[1]
    cur_x = -40.0
    pts.append((cur_x, cur_y))

    def weave(x0, y0, x1, y1, amp):
        gap = x1 - x0
        if gap > 130:
            n = int(gap // 115)
            for k in range(1, n + 1):
                wx = x0 + gap * k / (n + 1)
                wy = y0 + (y1 - y0) * k / (n + 1) + (amp if k % 2 else -amp)
                pts.append((wx, max(y_min, min(y_max, wy))))

    for c in sorted(food):
        rows = sorted(food[c])
        top_y = cell_center(rows[0], c, left)[1]
        bot_y = cell_center(rows[-1], c, left)[1]
        if abs(cur_y - bot_y) < abs(cur_y - top_y):
            rows.reverse()
        x, y0 = cell_center(rows[0], c, left)
        weave(cur_x, cur_y, x, y0, 18)
        for r in rows:
            pts.append(cell_center(r, c, left))
            eat_idx.append((len(pts) - 1, r, c))
        cur_x, cur_y = pts[-1]

    end_x = W + 120.0
    weave(cur_x, cur_y, end_x, cur_y, 16)
    pts.append((end_x, cur_y))
    return pts, eat_idx


def catmull_rom(pts, samples=28):
    """Centripetal Catmull-Rom through pts. Returns dense polyline and the
    dense index of every control point."""
    ext = [(2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1])] + pts + \
          [(2 * pts[-1][0] - pts[-2][0], 2 * pts[-1][1] - pts[-2][1])]

    def tj(ti, a, b):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        return ti + max(d, 1e-6) ** 0.5

    dense, ctrl_idx = [], [0]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        for s in range(samples):
            t = t1 + (t2 - t1) * s / samples
            a1 = [((t1 - t) * p0[k] + (t - t0) * p1[k]) / (t1 - t0) for k in (0, 1)]
            a2 = [((t2 - t) * p1[k] + (t - t1) * p2[k]) / (t2 - t1) for k in (0, 1)]
            a3 = [((t3 - t) * p2[k] + (t - t2) * p3[k]) / (t3 - t2) for k in (0, 1)]
            b1 = [((t2 - t) * a1[k] + (t - t0) * a2[k]) / (t2 - t0) for k in (0, 1)]
            b2 = [((t3 - t) * a2[k] + (t - t1) * a3[k]) / (t3 - t1) for k in (0, 1)]
            c = [((t2 - t) * b1[k] + (t - t1) * b2[k]) / (t2 - t1) for k in (0, 1)]
            dense.append((c[0], c[1]))
        ctrl_idx.append(len(dense))
    dense.append(pts[-1])
    return dense, ctrl_idx


def arc_lengths(dense):
    acc = [0.0]
    for i in range(1, len(dense)):
        acc.append(acc[-1] + math.hypot(dense[i][0] - dense[i - 1][0],
                                        dense[i][1] - dense[i - 1][1]))
    return acc


def point_at(dense, acc, s):
    """Position on the polyline at arc length s (binary search)."""
    if s <= 0:
        return dense[0]
    if s >= acc[-1]:
        return dense[-1]
    lo, hi = 0, len(acc) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if acc[m] <= s:
            lo = m
        else:
            hi = m
    seg = acc[hi] - acc[lo] or 1e-9
    f = (s - acc[lo]) / seg
    return (dense[lo][0] + (dense[hi][0] - dense[lo][0]) * f,
            dense[lo][1] + (dense[hi][1] - dense[lo][1]) * f)


# ----------------------------------------------------------------- svg ----

def shark_markup(t):
    """Side-view shark facing right, mouth at the local origin."""
    return f"""
  <g class="bob">
   <g transform="scale({SHARK_SCALE})">
    <g transform="translate(-41,-1.5)"><g class="tail">
      <path d="M1.5,-3.6 L-11,-17.5 Q-6.2,-6.5 -7,-0.6 Q-6.3,4.2 -10.2,11.2 L1.5,3.4 Z" fill="url(#skin)"/>
    </g></g>
    <path d="M-30,4.6 L-34.5,9 L-33.6,3.6 Z" fill="{t['fin']}"/>
    <path d="M11,-4 C9,-9 2,-11 -8,-11.5 L-12,-11.8 L-21,-24 Q-21,-16 -25.5,-11 C-31,-10 -37,-7.2 -41.5,-4.8 L-41.5,1.8 C-34,3.6 -24,6.6 -12,6.6 C-4,6.6 2,5.2 5,3.2 C8,1.6 11,-1 11,-4 Z" fill="url(#skin)"/>
    <path d="M9.4,0.6 C4,5.6 -10,7.4 -22,6 C-30,5 -37,3.3 -41.5,1.8 C-34,2.6 -24,3.2 -14,3 C-4,2.8 4,2.2 9.4,0.6 Z" fill="{t['belly']}"/>
    <path d="M-9,4 C-12,9 -16,13 -20.5,16.2 C-18.4,11 -17.2,7 -15.2,4.4 Z" fill="{t['fin']}"/>
    <g fill="none" stroke="{t['line']}" stroke-width="0.8" stroke-linecap="round" opacity="0.5">
      <path d="M-4.2,-5 q1.1,3 0,6.2"/><path d="M-6.8,-5.4 q1.1,3.2 0,6.6"/><path d="M-9.4,-5.7 q1.1,3.4 0,7"/>
    </g>
    <circle cx="4.2" cy="-5.8" r="1.6" fill="{INK}"/>
    <circle cx="4.7" cy="-6.3" r="0.55" fill="#fff"/>
    <g transform="translate(-3.4,1.1)"><g class="jaw">
      <path d="M0,0 L12.6,-1.4 L10.4,2.1 Z" fill="{t['mouth']}"/>
      <path d="M2.4,-0.25 l1,0.9 l1,-1 l1,0.9 l1,-1 l1,0.9 l1,-1 l1,0.9" fill="none" stroke="#fff" stroke-width="0.55" stroke-linejoin="round"/>
    </g></g>
   </g>
  </g>"""


def pct(t, total):
    return f"{max(0.0, min(100.0, t / total * 100)):.3f}%"


def stats(cells):
    days = sorted(cells, key=lambda c: (c["col"], c["row"]))
    total = sum(c.get("count", 0) for c in days)
    active = sum(1 for c in days if c.get("count", 0) > 0 or c["level"] > 0)
    best = run = 0
    for c in days:
        run = run + 1 if (c.get("count", 0) > 0 or c["level"] > 0) else 0
        best = max(best, run)
    ncols = max(c["col"] for c in days) + 1
    weekly = [0] * ncols
    for c in days:
        weekly[c["col"]] += c.get("count", 0) or (1 if c["level"] else 0)
    return total, active, best, weekly[-26:]


def render(cells, updated):
    t = SHARK_COLORS
    ncols = max(c["col"] for c in cells) + 1
    left = grid_left(ncols)

    pts, eat_idx = plan_route(cells, left)
    dense, ctrl = catmull_rom(pts)
    acc = arc_lengths(dense)
    swim = acc[-1] / SPEED
    regrow_start = swim + REGROW_GAP
    total = regrow_start + REGROW_SWEEP + REGROW_POP + TAIL_PAUSE
    eat_time = {(r, c): acc[ctrl[i]] / SPEED for i, r, c in eat_idx}

    # --- shark keyframes (position + tilt) ---
    n = int(swim / SAMPLE_DT) + 1
    samples = [point_at(dense, acc, min(acc[-1], k * SAMPLE_DT * SPEED)) for k in range(n + 1)]
    raw = []
    for k in range(len(samples)):
        a = samples[max(0, k - 1)]
        b = samples[min(len(samples) - 1, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ang = math.degrees(math.atan2(dy, abs(dx) + 1e-6)) if (dx or dy) else 0.0
        raw.append(max(-MAX_TILT, min(MAX_TILT, ang)))
    sm = raw[:]
    for _ in range(2):
        for k in range(1, len(sm)):
            sm[k] = sm[k - 1] + 0.35 * (sm[k] - sm[k - 1])
        for k in range(len(sm) - 2, -1, -1):
            sm[k] = sm[k + 1] + 0.35 * (sm[k] - sm[k + 1])
    frames = []
    for k, (x, y) in enumerate(samples):
        frames.append(f"{pct(min(swim, k * SAMPLE_DT), total)}{{transform:translate({x:.1f}px,{y:.1f}px) rotate({sm[k]:.1f}deg)}}")
    ex, ey = samples[-1]
    frames.append(f"100%{{transform:translate({ex:.1f}px,{ey:.1f}px) rotate(0deg)}}")

    # --- squares ---
    rects, css = [], []
    for cl in cells:
        x, y = left + cl["col"] * PITCH, TOP + cl["row"] * PITCH
        rects.append(f'<rect x="{x:.1f}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" fill="{EMPTY}"/>')
    food = [cl for cl in cells if cl["level"] > 0]
    span = max(1, ncols - 1)
    for i, cl in enumerate(food):
        r, c = cl["row"], cl["col"]
        x, y = left + c * PITCH, TOP + r * PITCH
        te = eat_time[(r, c)]
        tg = regrow_start + REGROW_SWEEP * c / span
        rects.append(f'<rect id="f{i}" class="f" x="{x:.1f}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" fill="{LEVEL_FILL[min(4, cl["level"])]}"/>')
        css.append(
            f"@keyframes k{i}{{0%,{pct(te, total)}{{opacity:1;transform:scale(1)}}"
            f"{pct(te + EAT_FADE, total)},{pct(tg, total)}{{opacity:0;transform:scale(.15)}}"
            f"{pct(tg + REGROW_POP, total)},100%{{opacity:1;transform:scale(1)}}}}"
            f"#f{i}{{animation-name:k{i}}}")

    fx = []
    for cl in food:
        cx, cy = cell_center(cl["row"], cl["col"], left)
        fx.append(f'<circle class="ring" cx="{cx:.1f}" cy="{cy}" r="9" style="animation-delay:{eat_time[(cl["row"], cl["col"])]:.3f}s"/>')
    k = 1
    while k * 0.55 < swim - 0.3:
        tt = k * 0.55
        bx, by = point_at(dense, acc, tt * SPEED)
        if 0 < bx < W:
            fx.append(f'<circle class="bub" cx="{bx - 50:.1f}" cy="{by - 14:.1f}" r="{1.8 + (k % 3) * 0.8:.1f}" style="animation-delay:{tt:.3f}s"/>')
        k += 1

    # --- panel chrome ---
    tot, active, streak, weekly = stats(cells)
    chrome = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{INK}" stroke="{INK2}"/>']
    chrome += [f'<path d="M{x} 1V{H - 1}" stroke="{INK2}" stroke-opacity=".35"/>' for x in range(100, W, 100)]
    chrome.append(f'<path d="M1 345H{W - 1}" stroke="{LIME}" stroke-opacity=".18"/>')
    chrome.append(f'<rect x="40" y="30" width="72" height="4" rx="2" fill="{LIME}"/>')
    chrome.append(gtext("CONTRIBUTIONS", 40, 82, 46, "display", PAPER))
    chrome.append(gtext("LAST 12 MONTHS", W - 40, 60, 14, "mono", SAND, "end", 0.14))
    cards = [("TOTAL", f"{tot:,}", LIME), ("ACTIVE DAYS", str(active), TEAL), ("LONGEST STREAK", str(streak), CORAL)]
    for i, (label, val, col) in enumerate(cards):
        x, y, w, h = 40 + i * 268, 292, 252, 112
        chrome.append(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" fill="{INK}" stroke="{INK2}"/>')
        chrome.append(f'<rect x="{x}" y="{y}" width="{w}" height="3" fill="{col}"/>')
        chrome.append(f'<circle cx="{x + w - 20}" cy="{y + 24}" r="4" fill="{col}"/>')
        chrome.append(gtext(label, x + 16, y + 30, 13, "mono", SAND, track=0.1))
        chrome.append(gtext(val, x + 16, y + 96, 62, "display", col))
    chrome.append(gtext("WEEKLY ACTIVITY \u00b7 26 WEEKS", 870, 300, 13, "mono", SAND, track=0.08))
    peak = max(weekly) or 1
    bw, bg = 8.5, 3.0
    bars = []
    for i, v in enumerate(weekly):
        x = 870 + i * (bw + bg)
        hgt = max(2.0, 78 * v / peak) if v else 2.0
        op = 1 if v else 0.35
        bars.append(f'<rect class="bar" style="animation-delay:{i * 0.04:.2f}s" x="{x:.1f}" y="{404 - hgt:.1f}" width="{bw}" height="{hgt:.1f}" fill="{LIME}" fill-opacity="{op}"/>')
    chrome.append("".join(bars))
    chrome.append(gtext(f"UPDATED {updated}", 40, 438, 12, "mono", DIM, track=0.14))
    chrome.append(gtext("A SHARK EATS EVERY SQUARE, DAILY", W - 40, 438, 12, "mono", DIM, "end", 0.14))

    style = f"""
.f,.ring,.bar{{transform-box:fill-box;transform-origin:center}}
.bar{{transform-origin:bottom;animation:grow 2.4s cubic-bezier(.2,.7,.2,1) both}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
.f{{animation:{total:.3f}s linear infinite}}
.shark{{animation:swim {total:.3f}s linear infinite}}
@keyframes swim{{{''.join(frames)}}}
.bob{{animation:bob 1.1s ease-in-out infinite alternate}}
@keyframes bob{{from{{transform:translateY(-1.5px)}}to{{transform:translateY(1.5px)}}}}
.tail{{animation:wag .42s ease-in-out infinite alternate}}
@keyframes wag{{from{{transform:rotate(-16deg)}}to{{transform:rotate(16deg)}}}}
.jaw{{animation:chomp .26s ease-in-out infinite alternate}}
@keyframes chomp{{from{{transform:scaleY(.2)}}to{{transform:scaleY(1.35)}}}}
.ring{{fill:none;stroke:{t['ring']};stroke-width:1.8;opacity:0;animation:ring {total:.3f}s ease-out infinite}}
@keyframes ring{{0%{{opacity:.95;transform:scale(.4)}}{pct(0.45, total)}{{opacity:0;transform:scale(1.9)}}100%{{opacity:0}}}}
.bub{{fill:none;stroke:{t['bubble']};stroke-width:1;opacity:0;animation:bub {total:.3f}s ease-out infinite}}
@keyframes bub{{0%{{opacity:0;transform:translate(0,0)}}{pct(0.15, total)}{{opacity:.6}}{pct(1.8, total)}{{opacity:0;transform:translate(-5px,-26px)}}100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
{''.join(css)}
"""
    sx, sy = samples[0]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">Contributions: {tot:,} in the last year</title>
<desc>A shark swims across the contribution graph and eats every lit square. Total {tot:,}, active days {active}, longest streak {streak}.</desc>
<defs>
  <linearGradient id="skin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['top']}"/><stop offset="1" stop-color="{t['bottom']}"/></linearGradient>
  <clipPath id="panel"><rect width="{W}" height="{H}" rx="16"/></clipPath>
</defs>
<style>{style}</style>
{''.join(chrome)}
<g>{''.join(rects)}</g>
<g clip-path="url(#panel)"><g>{''.join(fx)}</g>
<g class="shark" style="transform:translate({sx:.1f}px,{sy:.1f}px)">{shark_markup(t)}
</g></g>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "saiffarook-create"))
    ap.add_argument("--input", help="offline JSON of cells")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()

    cells = load_cells(args)
    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%-d %b %Y").upper()
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "shark.svg"), "w") as f:
        f.write(render(cells, updated))
    eaten = sum(1 for c in cells if c["level"] > 0)
    print(f"rendered {len(cells)} days, {eaten} squares for the shark")


if __name__ == "__main__":
    main()
