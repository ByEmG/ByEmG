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
PLACE = "LEEDS, UNITED KINGDOM"
HEAD = ["I turn client workflows", "into working software."]
SUB = "Client-facing applied AI engineer. Founder and Technical Lead at Afryx Labs."
STATUS = "OPEN TO UK GRADUATE ROLES FROM MAY 2027"
LINK = "PIERREANKOUANE.DEV"

# ---------------- THEMES ----------------
THEMES = {
    "light": dict(bg="#F5F3EE", ink="#161615", muted="#75716A", rule="#DEDAD0"),
    "dark": dict(bg="#111110", ink="#F2F0EA", muted="#8F8B83", rule="#2B2A27"),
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


SANS = PathFont("Inter-Regular.otf")
SANS_M = PathFont("Inter-Medium.otf")
SANS_B = PathFont("Inter-Bold.ttf")

W, H, M = 1200, 460, 64


def build(name, t):
    p = [f'<rect width="{W}" height="{H}" rx="16" fill="{t["bg"]}"/>']

    # top row
    p.append(SANS_M.path(NAME, M, 76, 13, t["ink"], tracking=0.14))
    p.append(SANS_M.path(PLACE, W - M, 76, 13, t["muted"], tracking=0.14, anchor="end"))

    # headline
    size = 88
    for i, line in enumerate(HEAD):
        p.append(SANS_B.path(line, M - 3, 194 + i * size * 1.08, size, t["ink"], tracking=-0.035))

    # sub line
    p.append(SANS.path(SUB, M, 352, 21, t["muted"]))

    # bottom row
    p.append(f'<rect x="{M}" y="388" width="{W - 2 * M}" height="1" fill="{t["rule"]}"/>')
    p.append(SANS_M.path(STATUS, M, 424, 13, t["muted"], tracking=0.14))
    p.append(SANS_M.path(LINK, W - M, 424, 13, t["ink"], tracking=0.14, anchor="end"))

    title = "Pierre Emmanuel Gérard. " + " ".join(HEAD)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="{title}"><title>{title}</title>' + "".join(p) + "</svg>\n")
    assert "\u2014" not in svg
    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"header-{name}.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    return out


if __name__ == "__main__":
    for name, theme in THEMES.items():
        print(build(name, theme))
