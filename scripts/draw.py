"""Draw the profile pictures in assets/, each in a dark and a light version.

  name   the pixel name, which regroups into a koi and back
  kpmg   the headline project: 100 papers in, one cited brief out
  log    a git log of real commits, and a pixel icon for each tool
  city   every building is a week, every lit window is a contribution
  days   the last year as 3D blocks, one per day
  stats  streaks, an activity radar and the languages in my own commits

Needs only Python and git. Run it with:  python scripts/draw.py
"""
import collections
import datetime as dt
import json
import math
import os
import random
import re
import subprocess
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

USER = "ngkhoi111"
ASSETS = Path(__file__).resolve().parent.parent / "assets"

# ================================================================ edit these
# "both" shifts between the two while someone watches; "koi" or "cyberpunk" keeps one.
PALETTE = "both"
NAME = ["KHOI", "NGUYEN"]
TAGLINE = "Business analytics at UT Arlington. Break Through Tech AI fellow."

# Work still in review, newest first: (commit, what it does, date)
IN_REVIEW = [
    ("fab75f4", "keep early stopping settings when Ax saves to JSON", "Dec 24"),
    ("956c318", "respect uncertainty=False in every Prophet panel", "Dec 24"),
]
# Finished work, newest first. A fourth item is a prize, shown in gold as a git tag.
DONE = [
    ("ce22637", "integrate the Research Desk for the KPMG project", "Nov 27"),
    ("026eb4d", "train an online MNIST baseline for ACM Research", "Nov 9"),
    ("b58749a", "build the LoanWick backend at HackUTD", "Nov 8", "Goldman Sachs 2nd place"),
    ("2f116e0", "track hands and objects for Vision OS", "Oct 24", "Notability winner"),
    ("fd830eb", "store paper embeddings in ChromaDB for KPMG", "Oct 3"),
    ("0d38e1e", "predict Airbnb Superhosts, AUC 0.82", "Aug 21"),
]
TOOLS = ["Python", "SQL", "Power BI", "pandas", "NumPy", "scikit-learn", "matplotlib", "Jupyter", "DuckDB", "Git",
         "PyTorch", "OpenCV", "MediaPipe", "YOLO", "Hugging Face", "Gemini", "ChromaDB", "Azure", "TypeScript", "React"]
TOOLS_PER_ROW = 10
PALE = {"pandas", "DuckDB", "Hugging Face", "TypeScript"}      # icons whose white stays pale in light mode
# File types that count as code in the language chart. Data, images and docs are left out.
LANGUAGES = {".py": "Python", ".ipynb": "Jupyter", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
             ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".css": "CSS", ".html": "HTML",
             ".sql": "SQL", ".swift": "Swift", ".ps1": "PowerShell", ".sh": "Shell", ".r": "R", ".java": "Java"}
# Headline project. Scores are (label, points), out of SCORE_MAX.
KPMG_TITLE = "KPMG AI Studio: AI Research Intelligence"
KPMG_LINE = "100 research papers in, one cited brief out. Each finding links back to its source."
SCORES, SCORE_MAX = [("First version", 17.5), ("Released version", 25)], 38
# ===========================================================================

PALETTES = {
    "koi": {
        "dark": dict(
            red="#EE4B34", name=["#EE4B34"], gold="#F2B84B", white="#F5EFEA", panda="#F5EFEA", mid="#8F6A66", fin="#BDB1AD",
            text="#E9E4E1", soft="#9A9092", line="#EE4B34", hollow="#0D1117",
            sky="#120C10", rings=["#1B0F13", "#291216", "#3D1518", "#5E1B1B"], sun="#EE4B34",
            far="#241519", wall=["#211A1F", "#261E23", "#1D171B"], pane="#3A2F35", lit=["#FFE7C4"], bars="#EE4B34",
            leaf=["#8C2A22", "#A8352A", "#6F211D"], trunk="#3A2226",
            street="#0B080A", kerb="#4A2A2B", plan="#F5EFEA", crane="#0B080A",
            heat=["#7A2A22", "#B53A2A", "#EE4B34", "#FFA48F"], empty="#24171B"),
        "light": dict(
            red="#D93A24", name=["#D93A24"], gold="#9A5F00", white="#2B2326", panda="#F6DAD4", mid="#C08A83", fin="#A3989A",
            text="#2B2326", soft="#6F6568", line="#D93A24", hollow="#FFFFFF",
            sky="#FFF6F4", rings=["#FFECE8", "#FFDDD6", "#FFC8BD", "#FBA899"], sun="#E2442E",
            far="#F6DAD4", wall=["#2F272B", "#372E32", "#292226"], pane="#51464B", lit=["#FFDDA6"], bars="#E2442E",
            leaf=["#D9503D", "#E87563", "#C23F2E"], trunk="#6B4A46",
            street="#2B2326", kerb="#5A4A4E", plan="#2B2326", crane="#2B2326",
            heat=["#E88E7C", "#D65F49", "#B33220", "#74190D"], empty="#F7E3DE"),
    },
    "cyberpunk": {
        "dark": dict(
            red="#FF2E88", name=["#FF2E88", "#1FE5F2"], gold="#FCEE0A", white="#1FE5F2", panda="#D9FBFF",
            mid="#7C5CFF", fin="#7C5CFF",
            text="#EDEBFF", soft="#9A94C7", line="#FF2E88", hollow="#0D1117",
            sky="#0B0620", rings=["#160B38", "#2A1058", "#4B1473", "#831A86"], sun="#FF2E88", bars="#831A86",
            far="#1D1146", wall=["#100A2E", "#140C38", "#0D0828"], pane="#2B1F5C", lit=["#1FE5F2", "#FCEE0A", "#FF7AB8"],
            leaf=["#0E8FA3", "#6A35D9", "#0B6F86"], trunk="#2B1F5C",
            street="#060314", kerb="#1FE5F2", plan="#1FE5F2", crane="#060314",
            heat=["#0E5C70", "#0F8FA3", "#1FE5F2", "#D6FCFF"], empty="#1A1140"),
        "light": dict(
            red="#E0106A", name=["#E0106A", "#0089A3"], gold="#C74A00", white="#0089A3", panda="#C9EEF5",
            mid="#8B6CF0", fin="#8B6CF0",
            text="#1E1246", soft="#665C93", line="#E0106A", hollow="#FFFFFF",
            sky="#F6F1FF", rings=["#EBDFFF", "#DDC8FF", "#CFA9FA", "#D98AE6"], sun="#FF2E88", bars="#D98AE6",
            far="#E0D3FA", wall=["#1E1246", "#251755", "#1A0F3D"], pane="#3D2D78", lit=["#4DEBF5", "#FCEE0A", "#FF9CCB"],
            leaf=["#12A5BA", "#8B6CF0", "#0D8CA0"], trunk="#4A3A85",
            street="#1E1246", kerb="#0FB5C9", plan="#1E1246", crane="#1E1246",
            heat=["#58B4C4", "#2495A8", "#006F85", "#00414F"], empty="#E6DBFB"),
    },
}
LOOP = 16        # seconds for the name to become a koi and return


def theme(mode):
    """The colors for one mode. For "both", CSS variables that shift between the palettes."""
    if PALETTE != "both":
        return {**PALETTES[PALETTE][mode], "css": ""}
    first, second = PALETTES["koi"][mode], PALETTES["cyberpunk"][mode]
    names, pairs = {}, []
    for key in first:
        a, b = first[key], second[key]
        if isinstance(a, list):
            size = max(len(a), len(b))
            names[key] = [f"var(--{key}{i})" for i in range(size)]
            pairs += [(f"--{key}{i}", a[i % len(a)], b[i % len(b)]) for i in range(size)]
        else:
            names[key] = f"var(--{key})"
            pairs.append((f"--{key}", a, b))
    koi = "".join(f"{v}:{a};" for v, a, _ in pairs)
    neon = "".join(f"{v}:{b};" for v, _, b in pairs)
    # The change happens as the name turns into the koi, so everything moves together.
    names["css"] = (
        "".join(f"@property {v}{{syntax:'&lt;color&gt;';inherits:true;initial-value:{a}}}" for v, a, _ in pairs)
        + f"svg{{{koi}animation:palette {LOOP*2}s linear 3s infinite}}"
        + f"@keyframes palette{{0%,22%,78%,100%{{{koi}}}28%,72%{{{neon}}}}}")
    return names


THEMES = {mode: theme(mode) for mode in ("dark", "light")}
MONO = "font-family=\"ui-monospace,'Cascadia Code','SF Mono',Menlo,Consolas,monospace\""
SANS = "font-family=\"-apple-system,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\""

# 5x7 pixel letters, one group per row.
GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01110",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "111 010 010 010 010 010 111",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    " ": "00 00 00 00 00 00 00",
}

# 12x12 pixel icons: r red, w white, d a tone in between.
ICONS = {
    "Python": """
        ...rrrrr....
        ..rrrrrrr...
        ..rwrrrrr...
        ..rrrrrrr...
        ww....rrr...
        ..rrrrrrr...
        .rrrrrrr....
        .rrr........
        .rrrrrrrrr..
        ..rrrrrrrrr.
        ........rrr.
        .......rrr..""",
    "SQL": """
        ...wwwwww...
        .wwwwwwwwww.
        .wwwwwwwwww.
        .r.wwwwww.r.
        .rrr....rrr.
        .rrrrrrrrrr.
        .d.rrrrrr.d.
        .ddd....ddd.
        .dddddddddd.
        .r.dddddd.r.
        .rrrrrrrrrr.
        ...rrrrrr...""",
    "Power BI": """
        ........www.
        ........www.
        ........www.
        ....rrr.www.
        ....rrr.www.
        ....rrr.www.
        ....rrr.www.
        ddd.rrr.www.
        ddd.rrr.www.
        ddd.rrr.www.
        ddd.rrr.www.
        ddd.rrr.www.""",
    "pandas": """
        .rr......rr.
        rrrr....rrrr
        rrwwwwwwwwrr
        .wwwwwwwwww.
        wwwwwwwwwwww
        wwrrwwwwrrww
        wrrrwwwwrrrw
        wrrwwwwwwrrw
        wwwwwrrwwwww
        .wwwwwwwwww.
        ..wwwrrwww..
        ....wwww....""",
    "NumPy": """
        .....ww.....
        ...wwwwww...
        .wwwwwwwwww.
        .rrwwwwwwdd.
        .rrrrwwdddd.
        .rrrrrddddd.
        .rrrrrddddd.
        .rrrrrddddd.
        .rrrrrddddd.
        ..rrrrdddd..
        ....rrdd....
        ............""",
    "scikit-learn": """
        .ww......r..
        .ww.....r...
        .......r....
        ..ww..r..dd.
        ..ww.r...dd.
        ....r.......
        ww.r..dd....
        ww.r..dd....
        ..r......dd.
        .r.......dd.
        r....dd.....
        r....dd.....""",
    "PyTorch": """
        ......r.....
        .....rr.....
        ....rrr..w..
        ...rrrr.....
        ..rrr.rr.r..
        .rrr...rrr..
        .rr.....rrr.
        .rr.....rrr.
        .rr.....rr..
        .rrr...rrr..
        ..rrrrrrr...
        ....rrr.....""",
    "Jupyter": """
        ............
        ...rrrrrr...
        ..rrrrrrrr..
        .wwwwwwwwww.
        .rrrrrrrrrr.
        .rrrrrrddrr.
        .rrrrrrddrr.
        .wwwwwwwwww.
        .rrrrrrrrrr.
        ..dddddddd..
        ...rrrrrr...
        ............""",
    "ChromaDB": """
        ............
        ..wwww.rrr..
        .wwwwddrrrr.
        wwwwddddrrrr
        wwwwddddrrrr
        wwwwddddrrrr
        wwwwddddrrrr
        wwwwddddrrrr
        .wwwwddrrrr.
        ..wwww.rrr..
        ............
        ............""",
    "Azure": """
        ............
        ....wwww....
        ...wwwwww...
        ..wwwwwwwww.
        .wwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        .wwwwwwwwww.
        ............
        ...r..r..r..
        ..r..r..r...
        ............""",
    "Git": """
        .rr......rr.
        rrrr....rrrr
        rrrr....rrrr
        .rr......rr.
        .ww......ww.
        .ww.....www.
        .ww....www..
        .wwwwwwww...
        .wwwwww.....
        .rr.........
        rrrr........
        .rr.........""",
    "matplotlib": """
        ....dddd....
        ..ddrrdddd..
        .ddrrrrdddd.
        .drrrrrddwd.
        ddrrrrrdwwwd
        dddrrrrwwwwd
        ddddddrrwwdd
        dddddrrrdddd
        .dddrrrrddd.
        .ddddrrdddd.
        ..dddddddd..
        ....dddd....""",
    "DuckDB": """
        ...rrrrrr...
        ..rrrrrrrr..
        .rrrrrrrrrr.
        rrrwwwrrrrrr
        rrwwwwwrrrrr
        rrwwwwwrwwrr
        rrwwwwwrwwrr
        rrwwwwwrrrrr
        rrrwwwrrrrrr
        .rrrrrrrrrr.
        ..rrrrrrrr..
        ...rrrrrr...""",
    "OpenCV": """
        ....rrrr....
        ...rrrrrr...
        ...rr..rr...
        ...rr..rr...
        ....r..r....
        .wwww..d..d.
        wwwwwwdd..dd
        ww....dd..dd
        ww....dd..dd
        wwwwwwdddddd
        .wwww..dddd.
        ............""",
    "MediaPipe": """
        ....r..r....
        .r..d..d....
        .d..d..d..r.
        .d..d..d..d.
        .r..r..r..d.
        .d..d..d..r.
        .dd.d..d.dd.
        .ddddddddd..
        ..dddddddd.r
        ..ddddddddd.
        ...dddddd...
        ....wwww....""",
    "YOLO": """
        rrrr....rrrr
        r..........r
        r....ww....r
        r...wwww...r
        ....wwww....
        .....ww.....
        ...wwwwww...
        ..wwwwwwww..
        r.wwwwwwww.r
        r.wwwwwwww.r
        r..........r
        rrrr....rrrr""",
    "Hugging Face": """
        ...wwwwww...
        ..wwwwwwww..
        .wwwwwwwwww.
        .wwrwwwwrww.
        .wwrwwwwrww.
        .wwwwwwwwww.
        .wwrwwwwrww.
        .wwwrrrrwww.
        rr.wwwwww.rr
        rrr.wwww.rrr
        .rrr....rrr.
        ..rr....rr..""",
    "Gemini": """
        .....rw.....
        .....rw.....
        ....rrww....
        ....rrww....
        ..rrrrwwww..
        rrrrrrwwwwww
        ddddddrrrrrr
        ..ddddrrrr..
        ....ddrr....
        ....ddrr....
        .....dr.....
        .....dr.....""",
    "TypeScript": """
        rrrrrrrrrrrr
        rrrrrrrrrrrr
        rrrrrrrrrrrr
        rrrrrrrrrrrr
        rwwwwwrwwwwr
        rrrwrrrwrrrr
        rrrwrrrwrrrr
        rrrwrrrwwwwr
        rrrwrrrrrrwr
        rrrwrrrrrrwr
        rrrwrrrwwwwr
        rrrrrrrrrrrr""",
    "React": """
        ..ww....ww..
        ..w.w..w.w..
        ..w..ww..w..
        .wwwwwwwwww.
        w.w.w..w.w.w
        w..w.rr.w..w
        w..w.rr.w..w
        w.w.w..w.w.w
        .wwwwwwwwww.
        ..w..ww..w..
        ..w.w..w.w..
        ..ww....ww..""",
}


def n(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"{extra}/>'


def text(x, y, words, size, fill, extra="", font=MONO):
    words = words.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{n(x)}" y="{n(y)}" font-size="{size}" fill="{fill}" {font}{extra}>{words}</text>'


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<style>text{{font-variant-ligatures:none}}{style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>')


# --------------------------------------------------------------------- name
NAME_W, NAME_H, PITCH = 920, 400, 20


def name_pixels(t):
    out = []
    for row, word in enumerate(NAME):
        x = 8
        for letter in word:
            glyph = GLYPHS[letter].split()
            for r, bits in enumerate(glyph):
                out += [(x + c * PITCH, 6 + row * 9 * PITCH + r * PITCH, t["name"][row % len(t["name"])])
                        for c, bit in enumerate(bits) if bit == "1"]
            x += (len(glyph[0]) + 1) * PITCH
    return out


def koi_pixels(t):
    """A koi seen from above, facing left, on a finer grid than the letters."""
    cell, cols, rows, mid = 14, 64, 24, 11.5
    spine = lambda x: mid + 2.0 * math.sin(x / 52 * 5.4 + .5)
    # Side fins as tilted ellipses: x, distance from spine, length, width, tilt.
    fins = [(21.5, 7.2, 5.1, 2.1, .85), (35, 4.6, 3.4, 1.3, .6)]

    def colour(col, row):
        x, off = col - 3, row - spine(col - 3)
        side = abs(off)
        if x < 0:
            return None
        if x <= 15:
            half = 4.7 * math.sqrt(max(0, 1 - ((15 - x) / 16) ** 2))
        else:
            half = 1.1 + 3.6 * math.cos(min(1, (x - 15) / 29) * math.pi / 2) ** .9
        if x <= 44 and side <= half:
            if x in (6, 7) and 2 < side < 3.1:
                return t["hollow"]                                  # eyes
            red = (x - 11.5) ** 2 / 12 + off ** 2 / 5 < 1            # crown
            red |= (x - 20) ** 2 / 26 + (off + 1.6) ** 2 / 13 < 1    # shoulder
            red |= (x - 31.5) ** 2 / 17 + (off - 1.2) ** 2 / 8 < 1   # back
            red |= (x - 40) ** 2 / 7 + off ** 2 / 8 < 1              # tail base
            return t["red"] if red else t["white"]
        if x > 43:                                                  # tail fan
            reach = x - 43
            outer, fork = 1 + reach * .52 + .035 * reach ** 2, (reach - 7) * .95
            return t["fin"] if reach <= 15 and fork < side <= outer and side < 8.4 else None
        for fx, fy, long, thin, tilt in fins:
            dx, dy = x - fx, side - fy
            along, across = dx * math.cos(tilt) + dy * math.sin(tilt), dy * math.cos(tilt) - dx * math.sin(tilt)
            if (along / long) ** 2 + (across / thin) ** 2 <= 1:
                return t["fin"]
        return None

    return [(8 + c * cell, r * cell, ink) for c in range(cols) for r in range(rows) if (ink := colour(c, r))]


def draw_name(t):
    rng = random.Random(5)
    shows = [name_pixels(t), koi_pixels(t)]
    total = max(map(len, shows))
    slots = []
    for show in shows:
        order = sorted(range(len(show)), key=lambda i: (show[i][0], show[i][1]))
        full = [show[i] + (1,) for i in order]
        # Extra pixels tuck in behind one that is already on screen.
        extra = [rng.choice(full)[:3] + (0,) for _ in range(total - len(full))]
        slots.append(sorted(full + extra, key=lambda p: (p[0], p[1])))
    body = []
    for a, b in zip(*slots):
        sx, sy = 8 + rng.randrange(36) * PITCH, 6 + rng.randrange(16) * PITCH
        late = a[0] / NAME_W * 1.1 + rng.uniform(0, .5)
        body.append(
            f'<rect width="18" height="18" style="--x:{a[0]}px;--y:{a[1]}px;--c:{a[2]};--o:{a[3]};'
            f'--X:{b[0]}px;--Y:{b[1]}px;--C:{b[2]};--O:{b[3]};--sx:{sx}px;--sy:{sy}px;'
            f'animation-delay:{late:.2f}s,{3+late*.6:.2f}s"/>')
    style = """
rect{fill:var(--c);opacity:var(--o);transform:translate(var(--x),var(--y)) scale(1);
animation:gather 1.7s steps(9) both,swim LOOPs cubic-bezier(.6,0,.25,1) infinite}
@keyframes gather{from{transform:translate(var(--sx),var(--sy)) scale(1);opacity:.55}}
@keyframes swim{0%,44%,100%{transform:translate(var(--x),var(--y)) scale(1);fill:var(--c);opacity:var(--o)}
56%,88%{transform:translate(var(--X),var(--Y)) scale(.72);fill:var(--C);opacity:var(--O)}}
"""
    tag = text(8, 376, TAGLINE, 26, t["text"], font=SANS)
    return svg(NAME_W, NAME_H, "".join(body) + tag, t["css"] + style.replace("LOOP", str(LOOP)))


# --------------------------------------------------------------------- kpmg
def draw_kpmg(t):
    w, h, edge = 1200, 330, 36
    out = [rect(0, 0, w, h, t["sky"], ' rx="10"'),
           text(edge, 56, KPMG_TITLE, 30, t["text"], ' font-weight="600"', SANS),
           text(edge, 90, KPMG_LINE, 20, t["text"], font=SANS)]

    # One hundred papers. The gold ones are the sources behind the brief.
    sheet = lambda x, y: f"M{x} {y}h9l5 5v13h-14z"
    cited = [(5, 3), (13, 1), (18, 4), (16, 2)]
    spot = lambda c, r: (edge + c * 20, 134 + r * 31)
    plain = "".join(sheet(*spot(c, r)) for r in range(5) for c in range(20) if (c, r) not in cited)
    out.append(f'<path d="{plain}" fill="{t["mid"]}" opacity=".6"/>')

    # The brief: each finding carries a gold citation, joined to its paper.
    bx, by, bw, bh = 560, 126, 220, 170
    lines = []
    for i, (c, r) in enumerate(sorted(cited, key=lambda s: s[1])):
        x, y = spot(c, r)
        fy = by + 30 + i * 36
        lines.append(f'<path class="cite" d="M{x+16} {y+9}C{x+80} {y+9} {bx-70} {fy+6} {bx-3} {fy+6}"/>')
        out.append(f'<path d="{sheet(x, y)}" fill="{t["gold"]}"/>')
    out.append(f'<g fill="none" stroke="{t["gold"]}" stroke-width="2" stroke-dasharray="6 5">{"".join(lines)}</g>')
    out.append(f'<path d="M{bx} {by}h{bw-26}l26 26v{bh-26}h-{bw}z" fill="{t["hollow"]}" stroke="{t["text"]}" stroke-width="3"/>')
    for i, long in enumerate((130, 112, 140, 96)):
        fy = by + 30 + i * 36
        out += [rect(bx + 18, fy, 12, 12, t["gold"]), rect(bx + 42, fy, long, 5, t["text"]),
                rect(bx + 42, fy + 10, long * .66, 5, t["soft"])]

    # The scores, one square per point.
    sx, cell = 860, 16
    for i, (label, points) in enumerate(SCORES):
        y, fill = 144 + i * 84, t["red"] if i == len(SCORES) - 1 else t["mid"]
        out.append(text(sx, y, label, 19, t["text"], font=SANS))
        out.append(text(w - edge, y, f"{n(points)} of {SCORE_MAX}", 19, t["text"], ' text-anchor="end" font-weight="600"', SANS))
        for k in range(SCORE_MAX):
            x, sy = sx + (k % 19) * cell, y + 14 + (k // 19) * cell
            out.append(rect(x, sy, 13, 13, t["far"]))
            if points > k:
                out.append(rect(x, sy, 13 * min(1, points - k), 13, fill))
    out.append(text(sx, 306, "Answer completeness on the same 8 questions", 15, t["soft"], font=SANS))
    return svg(w, h, "".join(out), t["css"] + ".cite{animation:flow 1.6s linear infinite}@keyframes flow{to{stroke-dashoffset:-22}}")


# ---------------------------------------------------------------------- log
def draw_log(t):
    w, main, side, step = 1200, 22, 58, 46
    out = [text(8, 30, "$ git log --graph", 21, t["soft"])]
    rows = [(c, True) for c in IN_REVIEW] + [(c, False) for c in DONE]
    y_of = lambda i: 78 + i * step
    first_done, last = y_of(len(IN_REVIEW)), y_of(len(rows) - 1)
    out.append(f'<path d="M{main} {first_done}V{last}" stroke="{t["line"]}" stroke-width="4"/>')
    if IN_REVIEW:
        low = y_of(len(IN_REVIEW) - 1)
        out.append(f'<path d="M{side} {y_of(0)}V{low}C{side} {low+30} {main} {first_done-30} {main} {first_done}" '
                   f'stroke="{t["mid"]}" stroke-width="4" fill="none"/>')
    for i, ((sha, message, date, *prize), open_) in enumerate(rows):
        y, x = y_of(i), side if open_ else main
        ink = t["mid"] if open_ else t["gold"] if prize else t["line"]
        out.append(rect(x - 8, y - 8, 16, 16, t["hollow"] if open_ else ink, f' stroke="{ink}" stroke-width="4"'))
        ref = ""
        if i == len(IN_REVIEW):
            ref = f'<tspan fill="{t["red"]}">(HEAD -&gt; main) </tspan>'
        elif prize:
            ref = f'<tspan fill="{t["gold"]}">(tag: {prize[0]}) </tspan>'
        elif open_:
            ref = f'<tspan fill="{t["soft"]}">(in review) </tspan>'
        safe = message.replace("&", "&amp;")
        out.append(f'<text x="92" y="{y+7}" font-size="21" fill="{t["text"]}" {MONO}>'
                   f'<tspan fill="{t["soft"]}">{sha}</tspan> <tspan dx="8">{ref}</tspan>{safe}</text>')
        out.append(text(w - 8, y + 7, date, 21, t["soft"], ' text-anchor="end"'))

    top = last + 78
    out.append(text(8, top, "$ ls tools", 21, t["soft"]))
    colours = {"r": t["red"], "w": t["white"], "d": t["mid"]}
    gap, tile, tall, cell = (w - 16) / TOOLS_PER_ROW, 88, 142, 5
    for i, tool in enumerate(TOOLS):
        mid, y = 8 + gap * (i % TOOLS_PER_ROW + .5), top + 24 + i // TOOLS_PER_ROW * tall
        out.append(rect(mid - tile / 2, y, tile, tile, t["sky"], f' rx="14" stroke="{t["far"]}" stroke-width="2"'))
        x0, y0 = mid - 6 * cell, y + tile / 2 - 6 * cell
        for ink, fill in colours.items():
            fill = t["panda"] if ink == "w" and tool in PALE else fill
            d = "".join(f"M{n(x0+c*cell)} {n(y0+r*cell)}h{cell}v{cell}h-{cell}z"
                        for r, line in enumerate(ICONS[tool].split()) for c, ch in enumerate(line) if ch == ink)
            out.append(f'<path d="{d}" fill="{fill}" shape-rendering="crispEdges"/>')
        out.append(text(mid, y + tile + 25, tool, 18, t["text"], ' text-anchor="middle"', SANS))
    return svg(w, top + 24 + math.ceil(len(TOOLS) / TOOLS_PER_ROW) * tall, "".join(out), t["css"])


# --------------------------------------------------------------------- city
W, GROUND, STREET, EDGE = 1200, 440, 46, 36
FORECAST_WEEKS, MAX_ROWS, FLOOR = 4, 19, 13


def fetch_days():
    """Return {date: contributions} for the last year, from the public page."""
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "profile-city"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    cells = re.findall(r'data-date="([\d-]+)" id="([^"]+)"', page)
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page))
    if len(cells) < 300 or len(tips) < 300:
        raise SystemExit("The contribution page changed shape; keeping the old pictures.")
    days = {}
    for date, cell in cells:
        count = re.match(r"([\d,]+) contribution", tips.get(cell, ""))
        days[dt.date.fromisoformat(date)] = int(count[1].replace(",", "")) if count else 0
    return days


def by_week(days):
    """Weekly totals from Sunday, starting at the first week with any activity."""
    weeks = {}
    for day, count in sorted(days.items()):
        week = day - dt.timedelta(days=(day.weekday() + 1) % 7)
        weeks[week] = weeks.get(week, 0) + count
    first = next((w for w, count in weeks.items() if count), min(weeks))
    return [(w, count) for w, count in weeks.items() if w >= first]


def skyline(t):
    """Hazy Dallas in the distance, with Reunion Tower. Decoration, not data."""
    g, d = GROUND, []
    for x, w, h in [(84, 46, 52), (136, 34, 88), (174, 50, 66), (304, 40, 104), (348, 30, 78),
                    (382, 44, 132), (430, 36, 96), (470, 54, 70), (528, 32, 112), (564, 48, 60)]:
        d.append(f"M{x} {g}v{-h}h{w}v{h}z")
    d.append(f"M382 {g-132}l22 -30l22 30z M304 {g-104}l40 -20v20z M528 {g-112}h12v-22h8v22h12z")
    d.append("".join(f"M{x} {g}v-128h4v128z" for x in (254, 261, 268)))
    return (f'<g fill="{t["far"]}"><path d="{"".join(d)}"/><circle cx="263" cy="{g-140}" r="17"/>'
            f'<path d="M262 {g-157}h2v-14h-2z"/></g>')


def park(t, x, w, rng):
    """A week with no contributions: a tree, or a lamp."""
    g, cx = GROUND, x + w / 2
    kind, leaf = rng.choice(["round", "round", "pine", "pair", "lamp"]), rng.choice(t["leaf"])
    if kind == "round":
        r = rng.uniform(7.5, 10)
        return rect(cx - 1.2, g - 16, 2.4, 16, t["trunk"]) + f'<circle cx="{n(cx)}" cy="{n(g-16-r*.6)}" r="{n(r)}" fill="{leaf}"/>'
    if kind == "pine":
        h = rng.uniform(26, 36)
        return (rect(cx - 1.2, g - 8, 2.4, 8, t["trunk"])
                + f'<path d="M{n(cx)} {n(g-h)}l8 {n(h*.45)}h-4l6 {n(h*.4)}h-20l6 {n(-h*.4)}h-4z" fill="{leaf}"/>')
    if kind == "pair":
        return (f'<circle cx="{n(cx-5)}" cy="{g-7}" r="7" fill="{leaf}"/>'
                f'<circle cx="{n(cx+5)}" cy="{g-9}" r="8.5" fill="{t["leaf"][0]}"/>')
    return (f'<circle cx="{n(cx)}" cy="{g-29}" r="9" fill="{t["lit"][0]}" opacity=".25"/>'
            + rect(cx - 1, g - 27, 2, 27, t["trunk"]) + f'<circle cx="{n(cx)}" cy="{g-29}" r="3.4" fill="{t["lit"][0]}"/>')


def roof(x, w, top, rows, fill, t, rng):
    cx = x + w / 2
    if rows >= 15:
        return (f'<path d="M{n(x+3)} {n(top+.5)}v-8.5h{n(w-6)}v8.5z M{n(cx-4)} {n(top-8)}v-7h8v7z" fill="{fill}"/>'
                + rect(cx - .9, top - 38, 1.8, 24, fill) + f'<circle cx="{n(cx)}" cy="{n(top-39)}" r="2.2" fill="{t["lit"][0]}"/>')
    kind = rng.choice(["tank", "slope", "box", "mast"]) if rows > 4 else "slope"
    if kind == "tank":
        return (f'<path d="M{n(cx-6)} {n(top-6)}h12v-9l-6 -5l-6 5z M{n(cx-5)} {n(top)}v-7h1.6v7z '
                f'M{n(cx+3.4)} {n(top)}v-7h1.6v7z" fill="{fill}"/>')
    if kind == "slope":
        return f'<path d="M{n(x)} {n(top+.5)}l{n(w)} -9v9z" fill="{fill}"/>'
    if kind == "box":
        return rect(x + 4, top - 6, w * .4, 6.5, fill)
    return rect(cx - .8, top - 17, 1.6, 17.5, fill)


def floors(count, peak):
    return 3 + round(count / peak * (MAX_ROWS - 3))


def building(t, x, w, count, peak, per, index, rng):
    rows, lit, cols, pad = floors(count, peak), math.ceil(count / per), 2, 5
    while cols * rows < lit:
        cols += 1
    top, pane_w = GROUND - rows * FLOOR - 6, (w - pad * 2 - (cols - 1) * 3) / cols
    spots = [(c, r) for r in range(rows) for c in range(cols)]
    on = set(rng.sample(spots, lit))
    pane = lambda c, r: f"M{n(x+pad+c*(pane_w+3))} {n(top+6+r*FLOOR)}h{n(pane_w)}v7.5h{n(-pane_w)}z"
    fill = rng.choice(t["wall"])
    return (rect(x, top, w, GROUND - top, fill) + roof(x, w, top, rows, fill, t, rng)
            + f'<path d="{"".join(pane(*s) for s in spots if s not in on)}" fill="{t["pane"]}"/>'
            + f'<path class="lit" style="animation-delay:{index*.055:.2f}s" '
              f'd="{"".join(pane(*s) for s in spots if s in on)}" fill="{rng.choice(t["lit"])}"/>')


def scaffolding(t, x0, slot, w, average, peak):
    """The coming weeks at the recent average, as unfinished buildings."""
    h, out = floors(average, peak) * FLOOR + 6, []
    for i in range(FORECAST_WEEKS):
        x = x0 + i * slot
        beams = "".join(f"M{n(x)} {GROUND-h+f}h{n(w)}" for f in range(26, h, 26))
        out.append(f'<path d="M{n(x)} {GROUND}v{-h}h{n(w)}v{h}M{n(x)} {GROUND-h}{beams}" fill="none" '
                   f'stroke="{t["plan"]}" stroke-width="1.6" stroke-dasharray="4 4"/>')
    cx, top = x0 + 2.5 * slot + w / 2, GROUND - h - 74
    out.append(f'<g stroke="{t["crane"]}" stroke-width="2.6" fill="none"><path d="M{n(cx)} {GROUND}V{n(top)}'
               f'M{n(cx-78)} {n(top+12)}H{n(cx+30)}M{n(cx)} {n(top)}L{n(cx-70)} {n(top+12)}M{n(cx)} {n(top)}L{n(cx+28)} {n(top+12)}"/>'
               f'<path stroke-width="1.4" d="M{n(cx-60)} {n(top+12)}v40"/></g>'
               + rect(cx + 18, top + 12, 12, 9, t["crane"]) + rect(cx - 66, top + 52, 12, 8, t["crane"]))
    return "".join(out)


def draw_city(t, weeks):
    total, peak = sum(c for _, c in weeks), max(1, max(c for _, c in weeks))
    per = max(1, math.ceil(peak / 60))                    # contributions per window
    slot = (W - EDGE * 2) / (len(weeks) + FORECAST_WEEKS)
    wide, height = slot - 2.5, GROUND + STREET
    sun = [f'<circle cx="905" cy="{GROUND-70}" r="{r}" fill="{c}"/>'
           for r, c in zip([640, 490, 350, 232, 138], t["rings"] + [t["sun"]])]
    # Neon bars across the sun, thicker toward the ground. In koi colors they match the sun.
    bars = "".join(rect(760, GROUND - 150 + i * 24, 290, 3 + i * 2, t["bars"]) for i in range(6))
    sun.append(f'<clipPath id="s"><circle cx="905" cy="{GROUND-70}" r="138"/></clipPath><g clip-path="url(#s)">{bars}</g>')
    city, months, seen = [], [], set()
    for i, (week, count) in enumerate(weeks):
        rng, x = random.Random(week.isoformat()), EDGE + i * slot
        city.append(building(t, x, wide, count, peak, per, i, rng) if count else park(t, x, wide, rng))
        if week.day <= 7 and week.month not in seen:
            seen.add(week.month)
            months.append(text(x, GROUND + 30, week.strftime("%b"), 17, "#B9ADAF", font=SANS))
    recent = [c for _, c in weeks[-8:]]
    when = "in the last year" if len(weeks) > 51 else f"since {weeks[0][0]:%B}"
    window = "one contribution" if per == 1 else f"{per} contributions"
    body = (f'<clipPath id="f"><rect width="{W}" height="{height}" rx="10"/></clipPath><g clip-path="url(#f)">'
            f'{rect(0, 0, W, height, t["sky"])}{"".join(sun)}{skyline(t)}{"".join(city)}'
            f'{scaffolding(t, EDGE + len(weeks) * slot, slot, wide, sum(recent) / len(recent), peak)}'
            f'{rect(0, GROUND, W, STREET, t["street"])}{rect(0, GROUND, W, 3, t["kerb"])}{"".join(months)}'
            f'{text(W - EDGE, GROUND + 30, "forecast", 17, "#F5EFEA", " text-anchor=" + chr(34) + "end" + chr(34), SANS)}'
            f'{text(EDGE, 58, f"{total} contributions {when}", 30, t["text"], " font-weight=" + chr(34) + "600" + chr(34), SANS)}'
            f'{text(EDGE, 90, f"Each building is a week. Each lit window is {window}.", 20, t["text"], "", SANS)}</g>')
    return svg(W, height, body, t["css"] + ".lit{animation:on .5s steps(3) both}@keyframes on{from{opacity:0}}")


# --------------------------------------------------------------------- days
def draw_days(t, days):
    """The last year seen from above, one block per day. Height and color both show the count."""
    w, h, left, back, tallest = 1200, 370, 78, 232, 112
    slot, lean, deep = (w - left - 39) / 53, 6, 12            # one week right; one day down and to the left
    wide, front = slot - 2.5, .82
    start, peak = min(days), max(1, max(days.values()))
    best = max(days, key=lambda day: (days[day], day))
    flat, blocks, months, seen, label = [], [], [], set(), ""
    for day, count in sorted(days.items(), key=lambda item: ((item[0] - start).days % 7, item[0])):
        week, row = divmod((day - start).days, 7)
        x, y = left + week * slot - (row + 1) * lean, back + (row + 1) * deep          # front left corner
        dx, dy = lean * front, deep * front
        if row == 0 and day.day <= 7 and day.month not in seen:
            seen.add(day.month)
            months.append(text(left + week * slot - 7 * lean, back + 7 * deep + 32, day.strftime("%b"), 17, t["soft"], font=SANS))
        if not count:
            flat.append(f"M{n(x)} {n(y)}h{n(wide)}l{n(dx)} {n(-dy)}h{n(-wide)}z")
            continue
        up = 4 + (tallest - 4) * count / peak
        ink = t["heat"][min(3, int(4 * math.sqrt(count / peak)))]
        side = f"M{n(x+wide)} {n(y)}v{n(-up)}l{n(dx)} {n(-dy)}v{n(up)}z"
        blocks.append(
            f'<g class="b" style="animation-delay:{week*.022:.2f}s"><path fill="{ink}" d="M{n(x)} {n(y)}v{n(-up)}l{n(dx)} {n(-dy)}h{n(wide)}v{n(up)}l{n(-dx)} {n(dy)}z"/>'
            f'<path opacity=".14" d="M{n(x)} {n(y)}v{n(-up)}h{n(wide)}v{n(up)}z"/><path opacity=".42" d="{side}"/></g>')
        if day == best:
            spot = min(x + wide / 2 + dx, w - 80)
            label = text(spot, y - up - dy - 10, f"{count} on {day:%b} {day.day}", 17, t["text"], ' text-anchor="middle" font-weight="600"', SANS)
    body = (rect(0, 0, w, h, t["sky"], ' rx="10"') + text(36, 56, "A year, day by day", 30, t["text"], ' font-weight="600"', SANS)
            + text(36, 90, "Each block is a day. The taller it is, the more I contributed.", 20, t["text"], font=SANS)
            + f'<path d="{"".join(flat)}" fill="{t["empty"]}"/>' + "".join(blocks) + label + "".join(months))
    return svg(w, h, body, t["css"] + ".b{transform-box:fill-box;transform-origin:50% 100%;animation:rise .7s cubic-bezier(.2,.8,.3,1) both}"
                                      "@keyframes rise{from{transform:scaleY(0)}}")


# -------------------------------------------------------------------- stats
def search(kind, query, page=1):
    head = {"User-Agent": "profile-city"}
    if os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    url = f"https://api.github.com/search/{kind}?q={query}&per_page=100&page={page}"
    found = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30))
    if found["incomplete_results"]:
        raise SystemExit("GitHub search timed out; keeping the old stats.")
    return found


def files_changed(job):
    """Every file touched by these commits. Fetches history only, never file contents."""
    repo, commits = job
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        subprocess.run(["git", "clone", "--quiet", "--bare", "--filter=blob:none", f"https://github.com/{repo}.git", folder],
                       check=True, timeout=120, env=env)
        listed = subprocess.run(["git", "-C", folder, "diff-tree", "--stdin", "--root", "-r", "--no-renames", "--name-only", "--no-commit-id"],
                                input="\n".join(commits) + "\n", check=True, timeout=60, env=env, capture_output=True, text=True, encoding="utf-8")
    return listed.stdout.splitlines()


def fetch_work():
    """Public activity from GitHub search, and the languages of the files in my own commits."""
    commits, page = [], 1
    while True:
        found = search("commits", f"author:{USER}", page)
        commits += found["items"]
        if len(commits) >= min(found["total_count"], 1000) or not found["items"]:       # search stops at 1000
            break
        page += 1
    repos = collections.defaultdict(list)
    for commit in commits:
        repos[commit["repository"]["full_name"]].append(commit["sha"])
    with ThreadPoolExecutor(5) as pool:
        names = [name for listed in pool.map(files_changed, repos.items()) for name in listed]
    count = lambda query: search("issues", query)["total_count"]
    return {
        "radar": [("Commits", found["total_count"]), ("Pull requests", count(f"author:{USER}+type:pr")),
                  ("Reviews", count(f"reviewed-by:{USER}+-author:{USER}+type:pr")),
                  ("Issues", count(f"author:{USER}+type:issue")), ("Repos", len(repos))],
        "merged": count(f"author:{USER}+type:pr+is:merged"),
        "languages": collections.Counter(LANGUAGES[end] for name in names if (end := Path(name).suffix.lower()) in LANGUAGES),
    }


def longest_streak(days):
    best = run = 0
    for _, count in sorted(days.items()):
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def draw_radar(t, cx, cy, size, counts):
    """Rings at 1, 10, 100 and 1000, so one issue and a hundred commits fit on the same chart."""
    top = max(3, math.ceil(math.log10(max(1, max(v for _, v in counts)))))
    reach = lambda v: size * (1 + math.log10(v)) / (top + 1) if v else 0
    turn = [math.radians(-90 + 360 / len(counts) * i) for i in range(len(counts))]
    at = lambda i, far: (cx + far * math.cos(turn[i]), cy + far * math.sin(turn[i]))
    shape = lambda fars: "M" + "L".join("{} {}".format(*map(n, at(i, far))) for i, far in enumerate(fars)) + "z"
    grid = "".join(shape([size * ring / (top + 1)] * len(counts)) for ring in range(1, top + 2))
    grid += "".join("M{} {}L{} {}".format(n(cx), n(cy), *map(n, at(i, size))) for i in range(len(counts)))
    marks = [reach(v) for _, v in counts]
    out = [f'<path d="{grid}" fill="none" stroke="{t["mid"]}" stroke-width="1.2" opacity=".5"/>',
           f'<path d="{shape(marks)}" fill="{t["red"]}" fill-opacity=".32" stroke="{t["red"]}" stroke-width="2.5" stroke-linejoin="round"/>']
    for i, ((label, value), far) in enumerate(zip(counts, marks)):
        x, y = at(i, far)
        out.append(rect(x - 5, y - 5, 10, 10, t["red"], f' stroke="{t["sky"]}" stroke-width="2"'))
        x, y = at(i, size + 16)
        side = "middle" if abs(x - cx) < 9 else "start" if x > cx else "end"
        y += -2 if y < cy - size else 14 if y > cy + size / 2 else 6
        out.append(f'<text x="{n(x)}" y="{n(y)}" font-size="19" fill="{t["text"]}" text-anchor="{side}" {SANS}>'
                   f'{label} <tspan font-weight="600">{value:,}</tspan></text>')
    return "".join(out)


def draw_stats(t, days, work):
    w, h, edge = 1200, 400, 36
    made = dict(work["radar"])["Pull requests"]
    out = [rect(0, 0, w, h, t["sky"], ' rx="10"'), text(edge, 56, "GitHub in numbers", 30, t["text"], ' font-weight="600"', SANS),
           text(edge, 90, "Public activity, redrawn every night.", 20, t["text"], font=SANS)]
    facts = [(sum(1 for c in days.values() if c), "days with a", "contribution"),
             (longest_streak(days), "days in a row,", "my longest streak"),
             (work["merged"], "pull requests", f"merged, of {made:,}")]
    for i, (value, *lines) in enumerate(facts):
        y = 176 + i * 82
        out.append(text(edge + 78, y, f"{value:,}", 46, t["red"], ' text-anchor="end" font-weight="600"', SANS))
        out += [text(edge + 96, y - 20 + k * 24, line, 19, t["text"], font=SANS) for k, line in enumerate(lines)]

    out.append(draw_radar(t, 524, 216, 126, work["radar"]))
    out.append(text(524, 374, "Each ring is ten times the one inside it", 16, t["soft"], ' text-anchor="middle"', SANS))

    # Languages, one square for every five percent.
    left, bar, cell, squares = 822, 938, 9, 20
    total, ranked = max(1, sum(work["languages"].values())), work["languages"].most_common()
    rows = ranked[:5] + ([("Other", sum(c for _, c in ranked[5:]))] if len(ranked) > 5 else [])
    out.append(text(left, 90, "Languages in the code I changed", 20, t["text"], font=SANS))
    for i, (name, count) in enumerate(rows):
        y, full, share = 134 + i * 40, squares * count / total, 100 * count / total
        out.append(text(left, y, name, 19, t["text"], font=SANS))
        out.append(text(w - edge, y, "<1%" if share < .5 else f"{share:.0f}%", 19, t["text"], ' text-anchor="end" font-weight="600"', SANS))
        for k in range(squares):
            x = bar + k * cell
            out.append(rect(x, y - 14, cell - 2, 16, t["empty"]))
            if full > k:
                out.append(rect(x, y - 14, (cell - 2) * min(1, full - k), 16, t["red"]))
    out.append(text(left, 374, "Counted by files changed in my commits", 16, t["soft"], font=SANS))
    return svg(w, h, "".join(out), t["css"])


def save(name, draw, *data):
    for mode, t in THEMES.items():
        (ASSETS / f"{name}-{mode}.svg").write_text(draw(t, *data), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ASSETS.mkdir(parents=True, exist_ok=True)
    save("name", draw_name)
    save("kpmg", draw_kpmg)
    save("log", draw_log)
    days = fetch_days()
    save("city", draw_city, by_week(days))
    save("days", draw_days, days)
    save("stats", draw_stats, days, fetch_work())       # last: it needs the most from GitHub
    print(f"Drew {sum(days.values())} contributions.")
