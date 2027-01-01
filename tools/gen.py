"""Builds the profile banner in two themes:

    assets/header-light.svg
    assets/header-dark.svg

The README shows one or the other to match the reader's GitHub theme.
Every word is converted to vector outlines from the bundled fonts, so the
banner looks identical on every device. Edit the TEXT block below, then run:

    pip install fonttools brotli
    python3 tools/gen.py
"""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
ASSETS = os.path.join(os.path.dirname(HERE), "assets")

# ---------------- TEXT ----------------
NAME = "PIERRE EMMANUEL GÉRARD"
STATUS = "OPEN TO UK GRADUATE ROLES, MAY 2027"
HEAD_1 = "I turn client workflows"
HEAD_2 = "into "
HEAD_2_ACCENT = "working software."
SUB = "Client-facing applied AI engineer. Founder and Technical Lead at Afryx Labs."
FACTS = ["LEEDS, UNITED KINGDOM", "BSC APPLIED AI, BRADFORD"]
LINK = "pierreankouane.dev"

# ---------------- THEMES ----------------
THEMES = {
    "light": dict(bg="#F3F0E8", ink="#1A1917", muted="#6E695F", rule="#D9D4C7",
                  accent="#B5562A", dot="#1A1917", dot_op=0.16, glow_op=0.20,
                  pill="#E9E4D8", live="#2F8F5B", btn="#1A1917", btn_ink="#F3F0E8"),
    "dark": dict(bg="#0E0E0D", ink="#F4F1EA", muted="#9A958A", rule="#2A2925",
                 accent="#FF8A4C", dot="#F4F1EA", dot_op=0.20, glow_op=0.26,
                 pill="#1B1A18", live="#4ADE80", btn="#F4F1EA", btn_ink="#0E0E0D"),
}


class PathFont:
    def __init__(self, filename):
        self.font = TTFont(os.path.join(FONTS, filename))
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.kern = {}
        self.class_kern = []
        if "GPOS" in self.font:
            for lookup in self.font["GPOS"].table.LookupList.Lookup:
                if lookup.LookupType not in (2, 9):
                    continue
                for sub in lookup.SubTable:
                    if lookup.LookupType == 9:
                        if sub.ExtensionLookupType != 2:
                            continue
                        sub = sub.ExtSubTable
                    if getattr(sub, "Format", None) == 1:
                        firsts = sub.Coverage.glyphs
                        for i, ps in enumerate(sub.PairSet):
                            for rec in ps.PairValueRecord:
                                v = rec.Value1
                                if v is not None and getattr(v, "XAdvance", 0):
                                    self.kern.setdefault((firsts[i], rec.SecondGlyph), v.XAdvance)
                    elif getattr(sub, "Format", None) == 2:
                        self.class_kern.append((set(sub.Coverage.glyphs),
                                                sub.ClassDef1.classDefs if sub.ClassDef1 else {},
                                                sub.ClassDef2.classDefs if sub.ClassDef2 else {},
                                                sub.Class1Record))

    def _k(self, a, b):
        if (a, b) in self.kern:
            return self.kern[(a, b)]
        for cov, cd1, cd2, recs in self.class_kern:
            if a in cov:
                try:
                    v = recs[cd1.get(a, 0)].Class2Record[cd2.get(b, 0)].Value1
                except (IndexError, AttributeError):
                    continue
                return getattr(v, "XAdvance", 0) or 0 if v is not None else 0
        return 0

    def layout(self, text, x, y, size, tracking=0.0):
        s = size / self.upm
        cx, prev, parts = x, None, []
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                continue
            if prev is not None:
                cx += self._k(prev, g) * s
            pen = SVGPathPen(self.glyphs)
            self.glyphs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            if pen.getCommands():
                parts.append(pen.getCommands())
            cx += self.glyphs[g].width * s + tracking * size
            prev = g
        return " ".join(parts), cx - x - (tracking * size if text else 0)

    def width(self, text, size, tracking=0.0):
        return self.layout(text, 0, 0, size, tracking)[1]

    def path(self, text, x, y, size, fill, tracking=0.0, anchor="start"):
        if anchor == "end":
            x -= self.width(text, size, tracking)
        d, _ = self.layout(text, x, y, size, tracking)
        return f'<path d="{d}" fill="{fill}"/>'


SERIF_I = PathFont("InstrumentSerif-Italic.woff")
SANS = PathFont("Inter-Regular.otf")
SANS_M = PathFont("Inter-Medium.otf")
SANS_B = PathFont("Inter-Bold.ttf")

W, H, M = 1200, 500, 64


def build(name, t):
    p = []
    # background: paper, a soft glow and a dot grid that fades out to the left
    p.append(
        "<defs>"
        f'<radialGradient id="glow" cx="{W - 120}" cy="60" r="620" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="{t["glow_op"]}"/>'
        f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="fade" cx="{W - 60}" cy="40" r="560" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.3" fill="{t["dot"]}" fill-opacity="{t["dot_op"]}"/></pattern>'
        f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
        f'<clipPath id="r"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
        "</defs>")
    p.append('<g clip-path="url(#r)">')
    p.append(f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#glow)"/>')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#m)"/>')
    p.append("</g>")
    p.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="23.5" fill="none" stroke="{t["rule"]}"/>')

    # top row: name mark on the left, status pill on the right
    p.append(f'<rect x="{M}" y="59" width="14" height="14" rx="3" fill="{t["accent"]}"/>')
    p.append(SANS_M.path(NAME, M + 26, 71, 14, t["ink"], tracking=0.14))
    sw = SANS_M.width(STATUS, 12.5, tracking=0.12)
    pw = sw + 52
    px = W - M - pw
    p.append(f'<rect x="{px:.1f}" y="48" width="{pw:.1f}" height="36" rx="18" fill="{t["pill"]}" stroke="{t["rule"]}"/>')
    p.append(f'<circle cx="{px + 20:.1f}" cy="66" r="4.5" fill="{t["live"]}"/>')
    p.append(SANS_M.path(STATUS, px + 34, 70.5, 12.5, t["ink"], tracking=0.12))

    # headline, sized to fill the measure
    size = 92
    while SANS_B.width(HEAD_1, size, tracking=-0.035) > W - 2 * M - 40:
        size -= 1
    p.append(SANS_B.path(HEAD_1, M - 3, 218, size, t["ink"], tracking=-0.035))
    w_into = SANS_B.width(HEAD_2, size, tracking=-0.035) + size * 0.14
    p.append(SANS_B.path(HEAD_2.strip(), M - 3, 218 + size * 1.1, size, t["ink"], tracking=-0.035))
    p.append(SERIF_I.path(HEAD_2_ACCENT, M - 3 + w_into, 218 + size * 1.1, size * 1.2,
                          t["accent"], tracking=-0.01))

    # sub line
    p.append(SANS.path(SUB, M, 382, 22, t["muted"]))

    # bottom row: facts on the left, link button on the right
    p.append(f'<rect x="{M}" y="414" width="{W - 2 * M}" height="1" fill="{t["rule"]}"/>')
    x = M
    for i, fact in enumerate(FACTS):
        if i:
            p.append(f'<circle cx="{x + 14:.1f}" cy="453" r="2" fill="{t["muted"]}"/>')
            x += 28
        p.append(SANS_M.path(fact, x, 458, 12.5, t["muted"], tracking=0.12))
        x += SANS_M.width(fact, 12.5, tracking=0.12)
    label = LINK + "  \u2192"
    lw = SANS_M.width(label, 15)
    bw = lw + 40
    p.append(f'<rect x="{W - M - bw:.1f}" y="434" width="{bw:.1f}" height="38" rx="19" fill="{t["btn"]}"/>')
    p.append(SANS_M.path(label, W - M - bw + 20, 458.5, 15, t["btn_ink"]))

    title = "Pierre Emmanuel Gérard. " + HEAD_1 + " " + HEAD_2 + HEAD_2_ACCENT
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="{title}"><title>{title}</title>' + "".join(p) + "</svg>\n")
    assert "\u2014" not in svg
    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"header-{name}.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    return out, size


if __name__ == "__main__":
    for name, theme in THEMES.items():
        print(*build(name, theme))
