#!/usr/bin/env python3
"""Builds the O2S-styled profile graphics in assets/ and the glyph table the
daily shark panel uses. Run locally: pip install fonttools brotli uharfbuzz"""
import json
import os
import re

from o2s_kit import (DIM, FONTS, INK, INK2, LIME, LINE, MUTED, PAPER, RAISED, SAND,
                     card, chips_row, svg, text, width, wrap)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets")
W = 1200

FIN = "M0,0 C4,-5 9,-13 17,-19 C15,-11 16,-5 20,0 Z"


def save(name, content):
    if re.search("[\u2013\u2014]", content):
        raise SystemExit(f"dash found in {name}")
    with open(os.path.join(OUT, name), "w") as f:
        f.write(content)


# ------------------------------------------------------------------ hero ----

CODE = [
    [("export const ", DIM), ("saif", PAPER), (" = {", DIM)],
    [("  role", LINE), (": ", DIM), ('"Co-founder & CTO"', PAPER), (",", DIM)],
    [("  company", LINE), (": ", DIM), ('"O2S Labs"', PAPER), (",", DIM)],
    [("  builds", LINE), (": ", DIM), ('"Secure business software"', PAPER), (",", DIM)],
    [("  method", LINE), (": ", DIM), ('"AI engineering teams"', PAPER), (",", DIM)],
    [("  studying", LINE), (": ", DIM), ('"Cybersecurity & Networks"', PAPER), (",", DIM)],
    [("  based", LINE), (": ", DIM), ('"New Cairo, Egypt"', PAPER), (",", DIM)],
    [("} ", DIM), ("as const", DIM), (";", DIM)],
]


def hero():
    H = 615
    cyc, cps, gap, start = 20.0, 0.045, 0.22, 0.7
    fs, cw, lh = 20, 12.0, 33
    wx, wy, ww, wh = 150, 196, 900, 372
    gx, cx0, y0 = wx + 30, wx + 78, wy + 40 + 46

    body = [card(W, H)]
    body.append(text("SAIF FAROUK", 40, 54, 16, "mono", SAND, track=0.2))
    body.append(text("NEW CAIRO / EG", W - 40, 54, 16, "mono", SAND, "end", 0.2))
    body.append(text("HI, I'M SAIF", W / 2, 158, 96, "display", PAPER, "middle"))

    body.append(f'<rect x="{wx + .5}" y="{wy + .5}" width="{ww}" height="{wh}" rx="12" fill="{INK}" stroke="{INK2}"/>')
    body.append(f'<path d="M{wx} {wy + 40}H{wx + ww}" stroke="{INK2}"/>')
    for i in range(3):
        body.append(f'<circle cx="{wx + 22 + i * 16}" cy="{wy + 20}" r="4.5" fill="{INK2}"/>')
    body.append(text("SAIF.TS", W / 2, wy + 26, 14, "mono", DIM, "middle", 0.16))
    body.append(f'<path d="M{wx + 60} {wy + 40}V{wy + wh}" stroke="{INK2}"/>')

    css, code, covers = [], [], []
    t = start
    cursor_kf = []
    for i, toks in enumerate(CODE):
        y = y0 + i * lh
        body.append(text(str(i + 1), gx + 14, y, 16, "mono", MUTED, "end"))
        x = cx0
        for s, col in toks:
            code.append(text(s, x, y, fs, "mono", col))
            x += len(s) * cw
        n = sum(len(s) for s, _ in toks)
        d = n * cps
        a, b = t / cyc * 100, (t + d) / cyc * 100
        covers.append(f'<rect class="cv{i}" x="{cx0 - 2}" y="{y - 24}" width="{n * cw + 30}" height="{lh}" fill="{INK}"/>')
        css.append(f".cv{i}{{animation:cv{i} {cyc}s infinite}}"
                   f"@keyframes cv{i}{{0%,{a:.2f}%{{transform:translateX(0);animation-timing-function:steps({n},end)}}"
                   f"{b:.2f}%,94%{{transform:translateX({n * cw:.1f}px);animation-timing-function:linear}}"
                   f"96%,100%{{transform:translateX(0)}}}}")
        cursor_kf.append((a, cx0, y, f"steps({n},end)"))
        cursor_kf.append((b, cx0 + n * cw, y, "step-end"))
        t += d + gap
    kf = [f"0%{{transform:translate({cx0}px,{y0}px);animation-timing-function:step-end}}"]
    for p, x, y, tf in cursor_kf:
        kf.append(f"{p:.2f}%{{transform:translate({x:.1f}px,{y}px);animation-timing-function:{tf}}}")
    kf.append(f"96%,100%{{transform:translate({cx0}px,{y0}px)}}")
    css.append(f".cur{{animation:cur {cyc}s infinite}}@keyframes cur{{{''.join(kf)}}}")
    css.append(".blink{animation:blink 1s step-end infinite}@keyframes blink{50%{opacity:0}}")
    css.append(f".code{{animation:fade {cyc}s infinite}}@keyframes fade{{0%,93%{{opacity:1}}95%,96%{{opacity:0}}97%,100%{{opacity:1}}}}")

    body.append(f'<g clip-path="url(#win)"><g class="code">{"".join(code)}{"".join(covers)}</g>'
                f'<g class="cur"><rect class="blink" x="1" y="-19" width="11" height="24" rx="1.5" fill="{LIME}"/></g></g>')

    # a fin patrols the waterline under the window
    body.append(f'<path d="M{wx} {H - 22}H{wx + ww}" stroke="{INK2}"/>')
    body.append(f'<g class="fin"><g transform="translate({wx + 10},{H - 22})"><g class="flip">'
                f'<path d="{FIN}" fill="{SAND}" transform="translate(-10,0)"/></g></g></g>')
    css.append(f".fin{{animation:patrol 14s ease-in-out infinite}}"
               f"@keyframes patrol{{0%,2%{{transform:translateX(0)}}48%,52%{{transform:translateX({ww - 20}px)}}98%,100%{{transform:translateX(0)}}}}"
               ".flip{animation:flip 14s linear infinite}"
               "@keyframes flip{0%,49%{transform:scaleX(-1)}51%,99%{transform:scaleX(1)}100%{transform:scaleX(-1)}}")
    defs = f'<clipPath id="win"><rect x="{wx + 61}" y="{wy + 41}" width="{ww - 62}" height="{wh - 42}"/></clipPath>'
    return svg(W, H, "Saif Farouk. Co-founder and CTO of O2S Labs, based in New Cairo.",
               "".join(body), "".join(css),
               "A code window types out facts about Saif: co-founder and CTO of O2S Labs, builds secure business "
               "software with AI engineering teams, studies Cybersecurity and Networks, based in New Cairo, Egypt.", defs)


# --------------------------------------------------------------- sections ----

def section(num, title, h=160):
    nw = width(num, 18, "mono", 0.1)
    gx = W / 2 - (nw + 12 + 28) / 2
    body = [card(W, h),
            text(num, gx, 52, 18, "mono", SAND, track=0.1),
            f'<path d="M{gx + nw + 12:.1f} 46H{gx + nw + 40:.1f}" stroke="{SAND}" stroke-width="1.6"/>',
            text(title, W / 2, 116, 64, "display", PAPER, "middle"),
            f'<path d="M480 136H720" stroke="{INK2}"/>',
            f'<g class="mk"><path d="{FIN}" transform="translate(484,136) scale(.85)" fill="{LIME}"/></g>']
    style = (".mk{animation:glide 9s cubic-bezier(.65,0,.35,1) infinite}"
             "@keyframes glide{0%,8%{transform:translateX(0)}46%,54%{transform:translateX(200px)}92%,100%{transform:translateX(0)}}")
    return svg(W, h, f"{num} {title}", "".join(body), style)


def footer():
    h = 88
    body = [card(W, h), f'<path d="M480 26H720" stroke="{INK2}"/>',
            f'<rect class="mk" x="480" y="24" width="48" height="4" rx="2" fill="{LIME}"/>',
            text("NEW CAIRO  ·  SAIF FAROUK  ·  O2S LABS", W / 2, 64, 18, "mono", SAND, "middle", 0.2)]
    style = (".mk{animation:glide 9s cubic-bezier(.65,0,.35,1) infinite}"
             "@keyframes glide{0%,8%{transform:translateX(0)}46%,54%{transform:translateX(192px)}92%,100%{transform:translateX(0)}}")
    return svg(W, h, "New Cairo. Saif Farouk. O2S Labs.", "".join(body), style)


# ------------------------------------------------------------ how I build ----

def label_rule(s, y, x0=40, x1=W - 40):
    tw = width(s, 15, "mono", 0.22)
    return (text(s, W / 2, y + 5, 15, "mono", SAND, "middle", 0.22)
            + f'<path d="M{x0} {y}H{W / 2 - tw / 2 - 18:.0f}M{W / 2 + tw / 2 + 18:.0f} {y}H{x1}" stroke="{INK2}"/>')


def feature_cards(items, y, h, numbered, css, prefix):
    out = []
    n = len(items)
    gap = 16
    cw = (W - 80 - gap * (n - 1)) / n
    for i, (title, desc) in enumerate(items):
        x = 40 + i * (cw + gap)
        out.append(card(cw, h, RAISED if numbered else INK, INK2, 14, x, y))
        mid = x + cw / 2
        ty = y + 46
        if numbered:
            num = f"0{i + 1}"
            nw = width(num, 16, "mono", 0.1)
            bx = mid - (nw + 12 + 40) / 2
            out.append(text(num, bx, y + 42, 16, "mono", SAND, track=0.1))
            out.append(f'<rect class="{prefix}{i}" x="{bx + nw + 12:.1f}" y="{y + 35}" width="40" height="4" rx="2" fill="{LIME}"/>')
            css.append(f".{prefix}{i}{{transform-box:fill-box;transform-origin:left;animation:{prefix} 9s ease-in-out infinite;animation-delay:{i * 3}s}}")
            ty = y + 92
        else:
            ty = y + 58
        out.append(text(title, mid, ty, 38, "display", PAPER, "middle"))
        for j, line in enumerate(wrap(desc, 21, cw - 48)):
            out.append(text(line, mid, ty + 40 + j * 29, 21, "sans", LINE, "middle"))
    return "".join(out)


def how_i_build():
    H = 720
    css = [".bar{}", "@keyframes bar{0%{transform:scaleX(.25);opacity:.5}10%,30%{transform:scaleX(1);opacity:1}40%,100%{transform:scaleX(.25);opacity:.5}}"]
    body = [card(W, H),
            text("AI writes most of my code.", W / 2, 76, 30, "sans", PAPER, "middle"),
            text("I set up and run the process that makes it safe to ship.", W / 2, 116, 30, "sans", PAPER, "middle"),
            label_rule("THE PROCESS", 172)]
    body.append(feature_cards([
        ("OWNED LANES", "Every agent owns one part of the codebase and one job."),
        ("INDEPENDENT REVIEW", "A second agent reviews every change before it merges."),
        ("PROOF BEFORE DONE", "Nothing is called done without the test output."),
    ], 200, 210, True, css, "bar"))
    body.append(label_rule("SECURE BY DEFAULT", 460))
    body.append(feature_cards([
        ("ROW-LEVEL SECURITY", "The database decides who can see which rows, not the app."),
        ("MONEY AS INTEGERS", "Prices in minor units, with one rounding rule."),
        ("TIMEOUTS ARE UNKNOWN", "A payment timeout is never assumed failed or paid."),
    ], 488, 190, False, css, "x"))
    return svg(W, H, "How I build", "".join(body), "".join(css),
               "AI writes most of my code. I set up and run the process that makes it safe to ship. "
               "The process: owned lanes, independent review, proof before done. Secure by default: "
               "row-level security, money as integers, timeouts treated as unknown.")


# ------------------------------------------------------------------- work ----

def arrow(x, y, col):
    return f'<path d="M{x} {y}H{x + 20}M{x + 13} {y - 6}L{x + 20} {y}L{x + 13} {y + 6}" stroke="{col}" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


def work_featured():
    H = 396
    body = [card(W, H),
            f'<g clip-path="url(#clip)"><rect class="sw" x="-420" y="0" width="420" height="{H}" fill="url(#sg)"/></g>',
            text("01  ·  LIVE SITE  ·  PRODUCTION", W / 2, 66, 16, "mono", SAND, "middle", 0.2),
            text("ARIAN747.COM", W / 2, 146, 80, "display", PAPER, "middle"),
            text("Personal brand site and admin CMS for a senior security leader,", W / 2, 196, 25, "sans", PAPER, "middle"),
            text("built and run end to end on Cloudflare Workers and Supabase.", W / 2, 232, 25, "sans", PAPER, "middle"),
            chips_row(["6 VULNERABILITIES FIXED", "2 REVIEW ROUNDS", "DMARC + DNSSEC", "NEXT.JS 15"], W / 2, 288, True)]
    lw = width("VISIT THE SITE", 17, "mono", 0.2)
    body.append(text("VISIT THE SITE", W / 2 - 16, 346, 17, "mono", SAND, "middle", 0.2))
    body.append(arrow(W / 2 + lw / 2 - 4, 340, SAND))
    defs = (f'<clipPath id="clip"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
            f'<linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="{PAPER}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{PAPER}" stop-opacity=".07"/><stop offset="1" stop-color="{PAPER}" stop-opacity="0"/></linearGradient>')
    style = ".sw{animation:sw 8s ease-in-out infinite}@keyframes sw{0%{transform:translateX(0)}58%,100%{transform:translateX(1620px)}}"
    return svg(W, H, "arian747.com, live production site",
               "".join(body), style,
               "Featured live site: arian747.com, a personal brand site and admin CMS for a senior security leader, "
               "on Cloudflare Workers and Supabase. 6 vulnerabilities fixed across 2 review rounds, DMARC and DNSSEC, Next.js 15.", defs)


LOCK = '<path d="M{x} {y}v-3.2a3.9 3.9 0 0 1 7.8 0V{y}" fill="none" stroke="{c}" stroke-width="2.2" stroke-linecap="round"/><rect x="{x2}" y="{y}" width="15" height="11" rx="2.4" fill="{c}"/>'
OPEN = '<path d="M{x} {y}v-3.2a3.9 3.9 0 0 1 7.8 0" fill="none" stroke="{c}" stroke-width="2.2" stroke-linecap="round"/><rect x="{x2}" y="{y}" width="15" height="11" rx="2.4" fill="{c}"/>'

PROJECTS = [
    ("PRIVATE PROJECT", "TRIVNIX PRICING", "Pricing and booking rules for a hotel platform. 708 tests.", ["TYPESCRIPT", "POSTGRES"]),
    ("PRIVATE PROJECT", "MULTI-TENANT ENGINE", "White-label booking engine. Every tenant isolated by Postgres RLS.", ["RLS", "LEDGER"]),
    ("PRIVATE PROJECT", "STUDENT DIGITAL ID", "Mobile student ID with a real backend and OIDC sign-in.", ["EXPO", "NODE"]),
    ("PRIVATE PROJECT", "SECURITY APP DEMO", "Security alerts in plain language, in English and Arabic.", ["EXPO", "RTL"]),
    ("PRIVATE PROJECT", "LAUNCH FILMS", "Brand films written as code and rendered frame by frame.", ["CHROME", "FFMPEG"]),
    ("PUBLIC  ·  TEAM", "PHISHING DETECTION", "Seven models on a deduplicated dataset. LightGBM at F1 0.946.", ["PYTHON", "LIGHTGBM"]),
]


def work_private():
    cw, ch, gap = 387.3, 300, 18
    H = ch * 2 + gap + 2
    body = []
    for i, (tag, title, desc, chips) in enumerate(PROJECTS):
        x, y = 1 + (i % 3) * (cw + 18.4), 1 + (i // 3) * (ch + gap)
        g = [f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="16" fill="{INK}"/>',
             f'<rect x="1.5" y="1.5" width="{cw - 3}" height="{ch - 3}" rx="14.5" fill="none" stroke="{INK2}" stroke-width="3" class="pc"/>']
        tw = width(tag, 15, "mono", 0.18)
        lx = cw / 2 - (tw + 26) / 2
        icon = OPEN if tag.startswith("PUBLIC") else LOCK
        g.append(icon.format(x=f"{lx + 3.6:.1f}", y=36, x2=f"{lx:.1f}", c=LINE))
        g.append(text(tag, lx + 26, 46, 15, "mono", LINE, track=0.18))
        g.append(text(title, cw / 2, 100, 40, "display", PAPER, "middle"))
        for j, line in enumerate(wrap(desc, 21, cw - 56)):
            g.append(text(line, cw / 2, 140 + j * 29, 21, "sans", LINE, "middle"))
        g.append(chips_row(chips, cw / 2, ch - 44, size=14))
        body.append(f'<g transform="translate({x:.1f} {y})">{"".join(g)}</g>')
    style = ".pc{stroke-dasharray:16.9 11.3;animation:march 12s linear infinite}@keyframes march{to{stroke-dashoffset:-169}}"
    return svg(W, H, "Six project cards", "".join(body), style,
               "Project cards: " + "; ".join(f"{t}: {d}" for _, t, d, _ in PROJECTS))


# ------------------------------------------------------------------ stack ----

SI = os.environ.get("SIMPLE_ICONS", "/home/claude/work/fonts/si/package/icons")
STACK = [
    ("typescript", "#3178C6", "TYPESCRIPT", "WEB AND APIS"),
    ("javascript", "#F7DF1E", "JAVASCRIPT", "FRONT END"),
    ("python", "#FFD43B", "PYTHON", "ML AND SCRIPTS"),
    ("html5", "#E34F26", "HTML AND CSS", "INTERFACES"),
    ("gnubash", PAPER, "BASH", "COMMAND LINE"),
    (None, "#5391FE", "POWERSHELL", "WINDOWS SCRIPTS", "PS"),
    ("nextdotjs", PAPER, "NEXT.JS", "SITES AND CMS"),
    ("react", "#61DAFB", "REACT", "INTERFACES"),
    ("nodedotjs", "#5FA04E", "NODE.JS", "BACKEND APIS"),
    ("expo", PAPER, "EXPO", "MOBILE APPS"),
    ("tailwindcss", "#38BDF8", "TAILWIND", "STYLING"),
    ("supabase", "#3FCF8E", "SUPABASE", "AUTH AND STORAGE"),
    ("postgresql", "#699ECA", "POSTGRESQL", "RLS AND LEDGERS"),
    ("cloudflareworkers", "#F38020", "WORKERS", "ON CLOUDFLARE"),
    ("vercel", PAPER, "VERCEL", "HOSTING"),
    (None, "#45BA4B", "PLAYWRIGHT", "END-TO-END TESTS", "PW"),
    ("k6", "#9B7EF8", "K6", "LOAD TESTS"),
    ("githubactions", "#2088FF", "GITHUB ACTIONS", "CI"),
    ("git", "#F05032", "GIT", "VERSION CONTROL"),
    ("scikitlearn", "#F7931E", "SCIKIT-LEARN", "CLASSICAL ML"),
    (None, "#9BC53D", "LIGHTGBM", "GRADIENT BOOSTING", "LGB"),
    (None, "#3FA9F5", "XGBOOST", "GRADIENT BOOSTING", "XGB"),
    ("pandas", "#B39DDB", "PANDAS", "DATA WRANGLING"),
    ("streamlit", "#FF4B4B", "STREAMLIT", "ML DEMOS"),
    (None, "#F2C811", "POWER BI", "DASHBOARDS", "BI"),
    ("threedotjs", PAPER, "THREE.JS", "3D AND MOTION"),
    ("ffmpeg", "#5CB85C", "FFMPEG", "VIDEO RENDERING"),
    ("googlechrome", "#4285F4", "HEADLESS CHROME", "FRAME RENDERS"),
    ("claude", "#D97757", "CLAUDE CODE", "AI ENGINEERING"),
    ("cisco", "#1BA0D7", "PACKET TRACER", "NETWORK LABS"),
]


def icon_path(slug):
    s = open(os.path.join(SI, f"{slug}.svg")).read()
    return re.search(r'<path d="([^"]+)"', s).group(1)


def stack():
    tw, th = 384, 116
    rows = (len(STACK) + 2) // 3
    H = 12 + rows * (th + 8) + 4
    cyc = len(STACK) * 2
    on = 100 / len(STACK)
    body = [card(W, H)]
    css = [f".hl{{opacity:0;animation:step {cyc}s ease-in-out infinite}}"
           f"@keyframes step{{0%,{on * .8:.2f}%{{opacity:1}}{on:.2f}%,100%{{opacity:0}}}}"]
    for i, item in enumerate(STACK):
        slug, col, name, cap = item[:4]
        x, y = 12 + (i % 3) * (tw + 8), 12 + (i // 3) * (th + 8)
        g = [f'<rect x=".5" y=".5" width="{tw - 1}" height="{th - 1}" rx="14" fill="{INK}" stroke="{INK2}"/>',
             f'<rect class="hl" style="animation-delay:{i * 2}s" x=".5" y=".5" width="{tw - 1}" height="{th - 1}" rx="14" fill="none" stroke="{LIME}" stroke-width="1.6"/>',
             f'<rect x="20" y="22" width="72" height="72" rx="17" fill="{INK2}"/>']
        if slug:
            g.append(f'<path transform="translate(35.8 37.8) scale(1.68)" d="{icon_path(slug)}" fill="{col}"/>')
        else:
            g.append(text(item[4], 56, 66, 24 if len(item[4]) < 3 else 20, "mono", col, "middle"))
        g.append(text(name, 112, 62, 34, "display", PAPER))
        g.append(text(cap, 113, 88, 15, "mono", LINE, track=0.2))
        body.append(f'<g transform="translate({x} {y})">{"".join(g)}</g>')
    return svg(W, H, "Technology stack", "".join(body), "".join(css),
               f"{len(STACK)} tools: " + ", ".join(f"{it[2].title()} ({it[3].lower()})" for it in STACK) + ".")


# ------------------------------------------------------------ glyph table ----

def glyph_table():
    """Outlines at 1000 units for the shark panel, so the daily job needs no fonts."""
    sets = {"display": "0123456789,ABCDEFGHIJKLMNOPQRSTUVWXYZ", "mono": "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,/:·"}
    table = {}
    for font, chars in sets.items():
        f = FONTS[font]
        table[font] = {}
        for ch in chars:
            d = f.path(ch, 0, 0, 1000)
            table[font][ch] = [round(f.width(ch, 1000), 1), d]
    with open(os.path.join(ROOT, "scripts", "glyphs.json"), "w") as fh:
        json.dump(table, fh, separators=(",", ":"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save("hero.svg", hero())
    for n, t in [("01", "ABOUT ME"), ("02", "HOW I BUILD"), ("03", "SELECTED WORK"),
                 ("04", "STACK"), ("05", "ACTIVITY"), ("06", "GET IN TOUCH")]:
        save(f"section-{n}.svg", section(n, t))
    save("how-i-build.svg", how_i_build())
    save("work-featured.svg", work_featured())
    save("work-private.svg", work_private())
    save("stack.svg", stack())
    save("footer.svg", footer())
    glyph_table()
    print("built", sorted(os.listdir(OUT)))
