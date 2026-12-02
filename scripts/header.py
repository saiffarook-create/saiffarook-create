#!/usr/bin/env python3
"""Builds assets/header.svg and assets/divider.svg (animated, self-contained)."""
import os
import random

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")

W, H = 1000, 280
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif"

PHRASES = [
    "CTO @ O2S Labs, Cairo",
    "Secure business software, built fast",
    "AI engineering teams with real guardrails",
    "Cybersecurity & Networks @ UEL",
]
FS = 20            # typing font size
CW = FS * 0.6      # monospace advance
TX, TY = 64, 186   # typing baseline
TYPE, HOLD, DEL, GAP = 0.065, 2.3, 0.028, 0.4

SHARK = ("M11,-4 C9,-9 2,-11 -8,-11.5 L-12,-11.8 L-21,-24 Q-21,-16 -25.5,-11 "
         "C-31,-10 -37,-7.2 -41.5,-4.8 L-41.5,1.8 C-34,3.6 -24,6.6 -12,6.6 "
         "C-4,6.6 2,5.2 5,3.2 C8,1.6 11,-1 11,-4 Z "
         "M-9,4 C-12,9 -16,13 -20.5,16.2 C-18.4,11 -17.2,7 -15.2,4.4 Z")
TAIL = "M1.5,-3.6 L-11,-17.5 Q-6.2,-6.5 -7,-0.6 Q-6.3,4.2 -10.2,11.2 L1.5,3.4 Z"


def typing():
    """One clip rect + cursor driven by discrete SMIL keyframes."""
    events = []  # (time, chars, phrase index or -1)
    t = 0.0
    for i, p in enumerate(PHRASES):
        for n in range(len(p) + 1):
            events.append((t, n, i))
            t += TYPE
        t += HOLD
        for n in range(len(p) - 1, -1, -1):
            events.append((t, n, i))
            t += DEL
        events.append((t, 0, -1))
        t += GAP
    total = t
    kt = ";".join(f"{e[0] / total:.5f}" for e in events)
    start = TX + 2 * CW
    widths = ";".join(f"{e[1] * CW:.1f}" for e in events)
    xs = ";".join(f"{start + e[1] * CW:.1f}" for e in events)

    texts = []
    for i, p in enumerate(PHRASES):
        vis = ";".join("visible" if e[2] == i else "hidden" for e in events)
        texts.append(
            f'<text x="{start}" y="{TY}" textLength="{len(p) * CW:.1f}" lengthAdjust="spacingAndGlyphs" '
            f'visibility="hidden">{p.replace("&", "&amp;")}'
            f'<animate attributeName="visibility" dur="{total:.3f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vis}"/></text>'
        )
    return f"""
  <clipPath id="typeclip"><rect x="{start}" y="{TY - 24}" height="34" width="0">
    <animate attributeName="width" dur="{total:.3f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{widths}"/>
  </rect></clipPath>""", f"""
  <g font-family="{MONO}" font-size="{FS}">
    <text x="{TX}" y="{TY}" fill="#39d353" font-weight="700">&gt;</text>
    <g fill="#d5f3ff" clip-path="url(#typeclip)">{''.join(texts)}</g>
    <rect y="{TY - 17}" width="10" height="21" rx="1.5" fill="#5fd3ff" x="{start}">
      <animate attributeName="x" dur="{total:.3f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{xs}"/>
      <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.55;1" dur="0.9s" repeatCount="indefinite"/>
    </rect>
  </g>"""


def bubbles(rng, n=16):
    out = []
    for i in range(n):
        x = rng.uniform(30, W - 30)
        r = rng.uniform(1.6, 4.2)
        dur = rng.uniform(7, 13)
        delay = -rng.uniform(0, dur)
        drift = rng.uniform(-24, 24)
        out.append(
            f'<circle cx="{x:.0f}" cy="{H + 10}" r="{r:.1f}" class="b" '
            f'style="--d:{drift:.0f}px;animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        )
    return "".join(out)


def rays():
    out = []
    for i, (x, w, d) in enumerate([(110, 70, 7), (290, 110, 9), (470, 60, 6.5), (640, 120, 10), (900, 80, 8)]):
        out.append(
            f'<polygon points="{x},0 {x + w},0 {x + w * 2.3 + 60},{H} {x + 40},{H}" fill="url(#ray)" '
            f'class="ray" style="animation-duration:{d}s;animation-delay:-{i * 1.7:.1f}s"/>'
        )
    return "".join(out)


def sonar():
    cx, cy = 835, 148
    blips = [(-52, -38, 0.12), (64, 22, 0.47), (-20, 78, 0.73), (30, -86, 0.9)]
    b = []
    for dx, dy, ph in blips:
        b.append(
            f'<circle cx="{cx + dx}" cy="{cy + dy}" r="3.2" fill="#39d353" opacity="0">'
            f'<animate attributeName="opacity" dur="4s" begin="{ph * 4:.2f}s" repeatCount="indefinite" '
            f'values="0;1;0.15;0" keyTimes="0;0.04;0.6;1"/></circle>'
        )
    return f"""
  <g transform="translate({cx},{cy})" fill="none" stroke="#5fd3ff">
    <circle r="40" stroke-opacity=".16"/><circle r="78" stroke-opacity=".13"/><circle r="116" stroke-opacity=".1"/>
    <path d="M-116,0 H116 M0,-116 V116" stroke-opacity=".07"/>
    <circle r="12" class="ping" stroke-width="1.5"/><circle r="12" class="ping p2" stroke-width="1.5"/>
    <g class="sweep"><path d="M0,0 L116,0 A116,116 0 0 0 82,-82 Z" fill="url(#sweep)" stroke="none"/>
      <line x1="0" y1="0" x2="116" y2="0" stroke="#8fe6ff" stroke-opacity=".7" stroke-width="1.4"/></g>
    <circle r="3" fill="#8fe6ff" stroke="none"/>
  </g>
  {''.join(b)}"""


def header():
    rng = random.Random(747)
    clip, typed = typing()
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Saif Farouk. CTO at O2S Labs. Secure business software, built fast with AI engineering teams.">
<title>Saif Farouk</title>
<defs>
  <linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#0e4c6e"/><stop offset=".45" stop-color="#082a45"/><stop offset="1" stop-color="#030d1a"/>
  </linearGradient>
  <radialGradient id="glow" cx=".28" cy="-.1" r=".9">
    <stop offset="0" stop-color="#4cc3ff" stop-opacity=".35"/><stop offset="1" stop-color="#4cc3ff" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#bfefff" stop-opacity=".13"/><stop offset="1" stop-color="#bfefff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="-1">
    <stop offset="0" stop-color="#5fd3ff" stop-opacity=".0"/><stop offset="1" stop-color="#5fd3ff" stop-opacity=".28"/>
  </linearGradient>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="900" y2="0">
    <stop offset="0" stop-color="#ffffff"/><stop offset=".42" stop-color="#ffffff"/>
    <stop offset=".5" stop-color="#7fe0ff"/><stop offset=".58" stop-color="#ffffff"/><stop offset="1" stop-color="#ffffff"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-700 0;700 0" dur="5.5s" repeatCount="indefinite"/>
  </linearGradient>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  {clip}
</defs>
<style>
.ray{{animation:ray ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top}}
@keyframes ray{{0%{{opacity:.35;transform:skewX(-4deg)}}100%{{opacity:1;transform:skewX(5deg)}}}}
.b{{fill:none;stroke:#a8e8ff;stroke-opacity:.45;stroke-width:1.2;animation:rise linear infinite}}
@keyframes rise{{0%{{transform:translate(0,0);opacity:0}}10%{{opacity:1}}100%{{transform:translate(var(--d),-{H + 30}px);opacity:.2}}}}
.wave{{animation:drift 7s linear infinite}}.wave.w2{{animation-duration:11s;animation-direction:reverse}}
@keyframes drift{{from{{transform:translateX(0)}}to{{transform:translateX(-160px)}}}}
.ping{{animation:ping 3s ease-out infinite;opacity:0}}.ping.p2{{animation-delay:1.5s}}
@keyframes ping{{0%{{transform:scale(1);opacity:.75}}100%{{transform:scale(9.6);opacity:0}}}}
.ping{{vector-effect:non-scaling-stroke}}
.sweep{{animation:spin 4s linear infinite}}
@keyframes spin{{from{{transform:rotate(0deg)}}to{{transform:rotate(360deg)}}}}
.cruise{{animation:cruise 19s linear infinite}}
@keyframes cruise{{from{{transform:translate(-160px,226px) scale(2.1)}}to{{transform:translate(1180px,204px) scale(2.1)}}}}
.sbob{{animation:sbob 2.4s ease-in-out infinite alternate}}
@keyframes sbob{{from{{transform:translateY(-3px) rotate(-2deg)}}to{{transform:translateY(3px) rotate(2deg)}}}}
.stail{{animation:wag .6s ease-in-out infinite alternate}}
@keyframes wag{{from{{transform:rotate(-14deg)}}to{{transform:rotate(14deg)}}}}
.fadein{{animation:fadein 1.2s ease-out both}}
@keyframes fadein{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#sea)"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
  {rays()}
  <g fill="none" stroke="#9fe6ff" stroke-linecap="round">
    <path class="wave" stroke-opacity=".28" stroke-width="2" d="{wave_path(-160, W + 320, 10, 80, 7)}"/>
    <path class="wave w2" stroke-opacity=".16" stroke-width="1.5" d="{wave_path(-160, W + 320, 20, 80, 5)}"/>
  </g>
  <g class="cruise"><g class="sbob" fill="#010d18" fill-opacity=".85">
    <path d="{SHARK}"/><g transform="translate(-41,-1.5)"><path class="stail" d="{TAIL}"/></g>
  </g></g>
  {sonar()}
  {bubbles(rng)}
  <g class="fadein">
    <text x="{TX}" y="80" font-family="{MONO}" font-size="15" fill="#5fd3ff" fill-opacity=".85">~/saif $ whoami</text>
    <text x="{TX - 3}" y="140" font-family="{SANS}" font-size="60" font-weight="800" letter-spacing="-1" fill="url(#shine)">Saif Farouk</text>
  </g>
  {typed}
  <text x="{TX}" y="232" font-family="{SANS}" font-size="14.5" fill="#8cc4dc" letter-spacing=".3">Booking platforms  ·  Internal tools  ·  Client portals  ·  English &amp; Arabic</text>
  <rect width="{W}" height="{H}" rx="18" fill="none" stroke="#5fd3ff" stroke-opacity=".18"/>
</g>
</svg>
"""
    return svg


def wave_path(x0, x1, y, period, amp):
    d = [f"M{x0},{y}"]
    x = x0
    up = True
    while x < x1:
        d.append(f"q{period / 4},{-amp if up else amp} {period / 2},0")
        up = not up
        x += period / 2
    return " ".join(d)


def divider():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 36" width="1000" height="36" role="img" aria-label="Animated wave divider">
<defs>
  <linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1000" y2="0">
    <stop offset="0" stop-color="#1f8fc4"/><stop offset=".5" stop-color="#2ea86a"/><stop offset="1" stop-color="#1f8fc4"/>
  </linearGradient>
  <linearGradient id="fade" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".15" stop-color="#fff"/>
    <stop offset=".85" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <mask id="m"><rect width="1000" height="36" fill="url(#fade)"/></mask>
</defs>
<style>
.w{{animation:d 3s linear infinite}}
@keyframes d{{from{{transform:translateX(0)}}to{{transform:translateX(-80px)}}}}
.fin{{animation:swim 12s linear infinite}}
@keyframes swim{{0%{{transform:translate(-40px,0)}}100%{{transform:translate(1040px,0)}}}}
.fb{{animation:fb 1.5s ease-in-out infinite alternate}}
@keyframes fb{{from{{transform:translateY(-1.5px)}}to{{transform:translateY(1.5px)}}}}
</style>
<g mask="url(#m)">
  <path class="w" d="{wave_path(-80, 1160, 22, 80, 6)}" fill="none" stroke="url(#g)" stroke-width="2.2" stroke-linecap="round"/>
</g>
<g class="fin"><g class="fb"><path d="M-9,22 C-6,14 -1,7 6,3 C4,10 5,17 9,22 Z" fill="#4f7391"/></g></g>
</svg>
"""


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "header.svg"), "w") as f:
        f.write(header())
    with open(os.path.join(OUT, "divider.svg"), "w") as f:
        f.write(divider())
    print("wrote assets/header.svg and assets/divider.svg")
