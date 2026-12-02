"""O2S Labs brand kit for SVG: colours and text turned into vector outlines.

Build-time only (needs fonttools + uharfbuzz). Text becomes <path> so the
brand fonts look identical in every browser, the way GitHub shows images.
"""
import io
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

PAPER, SAND, INK, LIME = "#F6F3EC", "#ECE7DB", "#131310", "#D3F23A"
INK2, MUTED, LINE, LIME_DEEP = "#2B2A25", "#5A564D", "#CDC7B7", "#B9D81F"
RAISED = "#1A1A16"   # ink tint for raised cards
DIM = "#8C877B"      # paper/ink tint for quiet text on ink

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_FILES = {
    "display": "big-shoulders-display-latin-700-normal.woff2",
    "sans": "geist-sans-latin-400-normal.woff2",
    "sans5": "geist-sans-latin-500-normal.woff2",
    "mono": "jetbrains-mono-latin-400-normal.woff2",
}


class Face:
    def __init__(self, path):
        tt = TTFont(path)
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        self.tt = TTFont(io.BytesIO(buf.getvalue()))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.hbfont = hb.Font(hb.Face(buf.getvalue()))

    def shape(self, s):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True, "liga": False, "calt": False})
        return buf.glyph_infos, buf.glyph_positions

    def width(self, s, size, track=0.0):
        _, pos = self.shape(s)
        sc = size / self.upem
        return sum(p.x_advance for p in pos) * sc + track * size * max(0, len(pos) - 1)

    def path(self, s, x, y, size, track=0.0):
        infos, pos = self.shape(s)
        sc = size / self.upem
        d, cx = [], x
        for info, p in zip(infos, pos):
            name = self.order[info.codepoint]
            pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            tp = TransformPen(pen, (sc, 0, 0, -sc, cx + p.x_offset * sc, y - p.y_offset * sc))
            self.glyphs[name].draw(tp)
            g = pen.getCommands()
            if g:
                d.append(g)
            cx += p.x_advance * sc + track * size
        return " ".join(d)


FONTS = {k: Face(os.path.join(HERE, "fonts", v)) for k, v in FONT_FILES.items()}


def text(s, x, y, size, font="sans", fill=PAPER, anchor="start", track=0.0, extra=""):
    f = FONTS[font]
    w = f.width(s, size, track)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    d = f.path(s, x, y, size, track)
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def width(s, size, font="sans", track=0.0):
    return FONTS[font].width(s, size, track)


def wrap(s, size, maxw, font="sans"):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, size, font) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def svg(w, h, title, body, style="", desc="", defs=""):
    rm = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    d = f"<desc>{desc}</desc>" if desc else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t"><title id="t">{title}</title>{d}'
            f"<style>{style}{rm}</style>{('<defs>' + defs + '</defs>') if defs else ''}{body}</svg>\n")


def card(w, h, fill=INK, stroke=INK2, rx=16, x=0, y=0):
    return f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>'


def chip(label, x, y, lime=False, size=15):
    """Chip with its left edge at x and vertical centre at y. Returns (svg, width)."""
    tw = width(label, size, "mono", 0.12)
    w, h = tw + 28, 36
    bg, fg, st = (LIME, INK, LIME) if lime else (INK, SAND, INK2)
    out = (f'<rect x="{x}" y="{y - h / 2}" width="{w:.1f}" height="{h}" rx="7" fill="{bg}" stroke="{st}" stroke-width="1.2"/>'
           + text(label, x + 14, y + size * 0.36, size, "mono", fg, track=0.12))
    return out, w


def chips_row(labels, cx, y, lime_first=False, size=15, gap=10):
    widths = [width(l, size, "mono", 0.12) + 28 for l in labels]
    total = sum(widths) + gap * (len(labels) - 1)
    x, out = cx - total / 2, []
    for i, l in enumerate(labels):
        s, w = chip(l, x, y, lime_first and i == 0, size)
        out.append(s)
        x += w + gap
    return "".join(out)
