#!/usr/bin/env python3
"""
Shark vs. contribution graph.

Fetches a GitHub user's contribution calendar and renders an animated SVG
where a shark sweeps across the year and eats every green square.
Standard library only, so the GitHub Action needs no installs.

Usage:
  python3 scripts/shark.py --user saiffarook-create --out dist
  python3 scripts/shark.py --input seed.json --out dist      # offline
"""
import argparse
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
        weeks { contributionDays { weekday contributionLevel } }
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
            cells.append((day["weekday"], col, LEVELS.get(day["contributionLevel"], 0)))
    return cells


def fetch_html(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "shark-graph"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    cells = []
    for td in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        m = re.search(r"contribution-day-component-(\d+)-(\d+)", td)
        lv = re.search(r'data-level="(\d)"', td)
        if m and lv:
            cells.append((int(m.group(1)), int(m.group(2)), int(lv.group(1))))
    if not cells:
        raise RuntimeError("no cells found in contributions page")
    return cells


def load_cells(args):
    if args.input:
        with open(args.input) as f:
            return [tuple(c) for c in json.load(f)["cells"]]
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            return fetch_graphql(args.user, token)
        except Exception as e:  # fall back to the public page
            print(f"graphql failed ({e}); trying the public page", file=sys.stderr)
    return fetch_html(args.user)


# -------------------------------------------------------------- layout ----

PITCH, CELL, RADIUS = 16, 12, 2.5
LEFT, TOP, BOTTOM = 72, 44, 40
SPEED = 150.0          # px per second while hunting
EAT_FADE = 0.18        # s for a square to vanish
REGROW_GAP = 0.35      # s after the shark leaves before regrowth starts
REGROW_SWEEP = 1.3     # s for the regrowth wave to cross the grid
REGROW_POP = 0.35      # s for one square to pop back
TAIL_PAUSE = 0.8       # s of calm before the next lap
SAMPLE_DT = 1 / 24     # keyframe spacing for the shark
MAX_TILT = 42          # degrees

THEMES = {
    "light": {
        "empty": "#ebedf0",
        "levels": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "top": "#46667f", "bottom": "#7d9bb5", "belly": "#f3f7fa",
        "fin": "#3d5a72", "line": "#2f475b", "mouth": "#5b1b2a",
        "bubble": "#58a6d6", "ring": "#2da44e",
    },
    "dark": {
        "empty": "#161b22",
        "levels": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "top": "#6f8fae", "bottom": "#a9c2d8", "belly": "#e9f0f6",
        "fin": "#5d7c99", "line": "#2c4257", "mouth": "#3a0f1a",
        "bubble": "#79c0ff", "ring": "#39d353",
    },
}


def cell_center(r, c):
    return LEFT + c * PITCH + CELL / 2, TOP + r * PITCH + CELL / 2


# ---------------------------------------------------------------- path ----

def plan_route(cells, width):
    """Column sweep: left to right, zig-zagging through each column's food."""
    food = {}
    for r, c, lv in cells:
        if lv > 0:
            food.setdefault(c, []).append(r)
    mid_y = TOP + 3 * PITCH + CELL / 2
    y_min, y_max = TOP - 2, TOP + 6 * PITCH + CELL + 2

    pts, eat_idx = [], []
    cur_y = mid_y
    if food:
        first_col = min(food)
        cur_y = cell_center(min(food[first_col]), first_col)[1]
    pts.append((-24.0, cur_y))
    cur_x = -24.0

    for c in sorted(food):
        rows = sorted(food[c])
        top_y = cell_center(rows[0], c)[1]
        bot_y = cell_center(rows[-1], c)[1]
        if abs(cur_y - bot_y) < abs(cur_y - top_y):
            rows.reverse()
        x, y0 = cell_center(rows[0], c)
        # weave through long empty stretches so the glide looks like swimming
        gap = x - cur_x
        if gap > 110:
            n = int(gap // 95)
            for k in range(1, n + 1):
                wx = cur_x + gap * k / (n + 1)
                wy = (cur_y + (y0 - cur_y) * k / (n + 1)) + (14 if k % 2 else -14)
                pts.append((wx, max(y_min, min(y_max, wy))))
        for r in rows:
            pts.append(cell_center(r, c))
            eat_idx.append((len(pts) - 1, r, c))
        cur_x, cur_y = pts[-1]

    end_x = width + 84.0
    gap = end_x - cur_x
    if gap > 110:
        n = int(gap // 95)
        for k in range(1, n + 1):
            wx = cur_x + gap * k / (n + 1)
            wy = cur_y + (12 if k % 2 else -12)
            pts.append((wx, max(y_min, min(y_max, wy))))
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
   <g transform="scale(1.12)">
    <g transform="translate(-41,-1.5)"><g class="tail">
      <path d="M1.5,-3.6 L-11,-17.5 Q-6.2,-6.5 -7,-0.6 Q-6.3,4.2 -10.2,11.2 L1.5,3.4 Z" fill="url(#skin)"/>
    </g></g>
    <path d="M-30,4.6 L-34.5,9 L-33.6,3.6 Z" fill="{t['fin']}"/>
    <path d="M11,-4 C9,-9 2,-11 -8,-11.5 L-12,-11.8 L-21,-24 Q-21,-16 -25.5,-11 C-31,-10 -37,-7.2 -41.5,-4.8 L-41.5,1.8 C-34,3.6 -24,6.6 -12,6.6 C-4,6.6 2,5.2 5,3.2 C8,1.6 11,-1 11,-4 Z" fill="url(#skin)"/>
    <path d="M9.4,0.6 C4,5.6 -10,7.4 -22,6 C-30,5 -37,3.3 -41.5,1.8 C-34,2.6 -24,3.2 -14,3 C-4,2.8 4,2.2 9.4,0.6 Z" fill="{t['belly']}"/>
    <path d="M-9,4 C-12,9 -16,13 -20.5,16.2 C-18.4,11 -17.2,7 -15.2,4.4 Z" fill="{t['fin']}"/>
    <g fill="none" stroke="{t['line']}" stroke-width="0.8" stroke-linecap="round" opacity="0.55">
      <path d="M-4.2,-5 q1.1,3 0,6.2"/><path d="M-6.8,-5.4 q1.1,3.2 0,6.6"/><path d="M-9.4,-5.7 q1.1,3.4 0,7"/>
    </g>
    <circle cx="4.2" cy="-5.8" r="1.6" fill="#0b1220"/>
    <circle cx="4.7" cy="-6.3" r="0.55" fill="#fff"/>
    <g transform="translate(-3.4,1.1)"><g class="jaw">
      <path d="M0,0 L12.6,-1.4 L10.4,2.1 Z" fill="{t['mouth']}"/>
      <path d="M2.4,-0.25 l1,0.9 l1,-1 l1,0.9 l1,-1 l1,0.9 l1,-1 l1,0.9" fill="none" stroke="#fff" stroke-width="0.55" stroke-linejoin="round"/>
    </g></g>
   </g>
  </g>"""


def pct(t, total):
    return f"{max(0.0, min(100.0, t / total * 100)):.3f}%"


def render(cells, theme_name):
    t = THEMES[theme_name]
    ncols = max(c for _, c, _ in cells) + 1
    width = LEFT * 2 + ncols * PITCH - (PITCH - CELL)
    height = TOP + 7 * PITCH - (PITCH - CELL) + BOTTOM

    pts, eat_idx = plan_route(cells, width)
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
    # zero-phase smoothing so the shark leans into turns without lag
    sm = raw[:]
    for _ in range(2):
        for k in range(1, len(sm)):
            sm[k] = sm[k - 1] + 0.35 * (sm[k] - sm[k - 1])
        for k in range(len(sm) - 2, -1, -1):
            sm[k] = sm[k + 1] + 0.35 * (sm[k] - sm[k + 1])

    frames = []
    for k, (x, y) in enumerate(samples):
        tt = min(swim, k * SAMPLE_DT)
        frames.append(f"{pct(tt, total)}{{transform:translate({x:.1f}px,{y:.1f}px) rotate({sm[k]:.1f}deg)}}")
    ex, ey = samples[-1]
    frames.append(f"100%{{transform:translate({ex:.1f}px,{ey:.1f}px) rotate(0deg)}}")

    # --- squares ---
    rects, css = [], []
    for r, c, lv in sorted(cells, key=lambda x: (x[1], x[0])):
        x, y = LEFT + c * PITCH, TOP + r * PITCH
        rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" fill="{t["empty"]}"/>')
    food = [(r, c, lv) for r, c, lv in cells if lv > 0]
    span = max(1, ncols - 1)
    for i, (r, c, lv) in enumerate(food):
        x, y = LEFT + c * PITCH, TOP + r * PITCH
        te = eat_time[(r, c)]
        tg = regrow_start + REGROW_SWEEP * c / span
        rects.append(f'<rect id="f{i}" class="f" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}" fill="{t["levels"][lv]}"/>')
        css.append(
            f"@keyframes k{i}{{0%,{pct(te, total)}{{opacity:1;transform:scale(1)}}"
            f"{pct(te + EAT_FADE, total)},{pct(tg, total)}{{opacity:0;transform:scale(.15)}}"
            f"{pct(tg + REGROW_POP, total)},100%{{opacity:1;transform:scale(1)}}}}"
            f"#f{i}{{animation-name:k{i}}}"
        )

    # --- chomp rings and bubbles (shared keyframes, staggered by delay) ---
    fx = []
    for i, (r, c, lv) in enumerate(food):
        cx, cy = cell_center(r, c)
        fx.append(f'<circle class="ring" cx="{cx}" cy="{cy}" r="7" style="animation-delay:{eat_time[(r, c)]:.3f}s"/>')
    bubble_every = 0.55
    k = 1
    while k * bubble_every < swim - 0.3:
        tt = k * bubble_every
        bx, by = point_at(dense, acc, tt * SPEED)
        if 0 < bx < width:
            rr = 1.4 + (k % 3) * 0.6
            fx.append(f'<circle class="bub" cx="{bx - 36:.1f}" cy="{by - 10:.1f}" r="{rr:.1f}" style="animation-delay:{tt:.3f}s"/>')
        k += 1

    ring_end = pct(0.45, total)
    bub_end = pct(1.8, total)
    style = f"""
svg{{shape-rendering:geometricPrecision}}
.f,.ring{{transform-box:fill-box;transform-origin:center}}
.f{{animation:{total:.3f}s linear infinite}}
.shark{{animation:swim {total:.3f}s linear infinite}}
@keyframes swim{{{''.join(frames)}}}
.bob{{animation:bob 1.1s ease-in-out infinite alternate}}
@keyframes bob{{from{{transform:translateY(-1.3px)}}to{{transform:translateY(1.3px)}}}}
.tail{{animation:wag .42s ease-in-out infinite alternate}}
@keyframes wag{{from{{transform:rotate(-16deg)}}to{{transform:rotate(16deg)}}}}
.jaw{{animation:chomp .26s ease-in-out infinite alternate}}
@keyframes chomp{{from{{transform:scaleY(.2)}}to{{transform:scaleY(1.35)}}}}
.ring{{fill:none;stroke:{t['ring']};stroke-width:1.6;opacity:0;animation:ring {total:.3f}s ease-out infinite}}
@keyframes ring{{0%{{opacity:.9;transform:scale(.4)}}{ring_end}{{opacity:0;transform:scale(1.9)}}100%{{opacity:0}}}}
.bub{{fill:none;stroke:{t['bubble']};stroke-width:.9;opacity:0;animation:bub {total:.3f}s ease-out infinite}}
@keyframes bub{{0%{{opacity:0;transform:translate(0,0)}}{pct(0.15, total)}{{opacity:.75}}{bub_end}{{opacity:0;transform:translate(-4px,-22px)}}100%{{opacity:0}}}}
{''.join(css)}
"""
    start_x, start_y = samples[0]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="A shark swimming across a GitHub contribution graph, eating every green square">
<title>A shark eating my contribution graph</title>
<defs>
  <linearGradient id="skin" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{t['top']}"/><stop offset="1" stop-color="{t['bottom']}"/>
  </linearGradient>
</defs>
<style>{style}</style>
<g>{''.join(rects)}</g>
<g>{''.join(fx)}</g>
<g class="shark" style="transform:translate({start_x:.1f}px,{start_y:.1f}px)">{shark_markup(t)}
</g>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "saiffarook-create"))
    ap.add_argument("--input", help="offline JSON: {\"cells\": [[row, col, level], ...]}")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()

    cells = load_cells(args)
    os.makedirs(args.out, exist_ok=True)
    for name, fn in (("light", "shark.svg"), ("dark", "shark-dark.svg")):
        with open(os.path.join(args.out, fn), "w") as f:
            f.write(render(cells, name))
    eaten = sum(1 for c in cells if c[2] > 0)
    print(f"rendered {len(cells)} days, {eaten} squares for the shark")


if __name__ == "__main__":
    main()
