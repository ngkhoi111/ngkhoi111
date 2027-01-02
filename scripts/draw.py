"""Draw the profile in assets/ and write README.md, for wide and narrow screens, in dark and light.

A picture can only link to one page, so the profile is cut into pieces that sit together with no
gaps. Each piece opens its own page. To change words or links, edit the settings below.

Needs only Python and git. Run it with:  python scripts/draw.py
"""
import base64
import collections
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import subprocess
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cube

USER = "ngkhoi111"
ROOT = Path(__file__).resolve().parent.parent
ASSETS, KOI = ROOT / "assets", ROOT / "koi" / "koi.gif"
SEEN = ASSETS / "seen.txt"           # a fingerprint of what the pictures show, so nothing is redrawn without news

# ================================================================ edit these
# "both" shifts between the two while someone watches; "koi" or "cyberpunk" keeps one.
PALETTE = "both"
# How my contributions are drawn: "city" is a building per week, "blocks" is a 3D block per day, or "both".
YEAR = "city"
NAME = ["KHOI", "NGUYEN"]
LINKEDIN = "https://www.linkedin.com/in/khoi-anh-le-nguyen"
DEVPOST = "https://devpost.com/ngkhoi1110"
LOANWICK_PRIZE = "https://devpost.com/software/loan-wick"
VISION_PRIZE = "https://devpost.com/software/vision-os-4ckmq3"
KPMG = "https://github.com/Break-Through-Tech/KPMG-1F-ai-research-intelligence-agent-for-business-insight-translation"
LOANWICK = "https://github.com/minhle211/LoanWick-HackUTD26"
VISION = "https://github.com/yukevindai/VisionOS"
ACM = "https://github.com/dong-quan-tran/acm-online-learning-human-way"
# Label, value, and the page it opens. A row without a page opens my LinkedIn.
CARD = [
    ("khoi@uta", [
        ("Education", "UT Arlington, Business Analytics", ""),
        ("Honors", "President's List", ""),
        ("Fellowship", "Break Through Tech AI", "https://www.breakthroughtech.org/programs/#ai-program"),
        ("Research", "ACM, Online Learning", ACM),
    ]),
    ("Highlights", [
        ("KPMG", "Paid Industry Project", KPMG),
        ("LoanWick", "2nd Place, Goldman Sachs Track", LOANWICK),
        ("Vision OS", "Winner, Best Use of Notability", VISION),
    ]),
    ("Connect", [
        ("LinkedIn", "in/khoi-anh-le-nguyen", LINKEDIN),
        ("Devpost", "devpost.com/ngkhoi1110", DEVPOST),
        ("Location", "Arlington, TX", ""),
        ("Status", "Open to data and AI internships", ""),
    ]),
]
BOLD = {"Highlights"}                # the groups whose values stand out
# My open source work adds itself under Highlights, one row for each project: merged first, then newest.
STARS = 500                          # only projects at least this popular, so class and team projects stay out
OPEN_SOURCE = 4                      # the most rows to show
# Nicer names, with the company behind each. Any other project gets its owner's name in front.
PROJECTS = {"uber/causalml": "Uber CausalML", "pytorch/rl": "Meta PyTorch RL", "meta/prophet": "Meta Prophet", "meta/Ax": "Meta Ax",
            "microsoft/playwright": "Microsoft Playwright", "microsoft/FLAML": "Microsoft FLAML",
            "bytedance/deer-flow": "ByteDance DeerFlow", "bytedance/xgplayer": "ByteDance xgplayer",
            "GoogleCloudPlatform/gce-rescue": "Google GCE Rescue"}
# The work I want people to see first: badge, name, why it matters, two details, what it does, and its page.
# The first one gets the gold frame. The pictures are drawn in draw_kpmg, draw_loanwick and draw_vision.
PROUDEST = [
    ("briefcase", "KPMG AI Research Agent", "Paid industry project", "AI Research Intelligence Developer",
     "Break Through Tech AI Studio, since Aug 2026", ["An AI agent that reads research papers and", "turns them into cited business advice."], KPMG),
    ("medal", "LoanWick", "2nd Place", "Goldman Sachs Track", "HackUTD 2026", ["Catches one machine", "pledged on two loans."], LOANWICK_PRIZE),
    ("trophy", "Vision OS", "Winner", "Best Use of Notability", "Cal Hacks 13.0", ["Guides a blind user's hand", "to the object they need."], VISION_PRIZE),
]
# Any name in ICONS below works here.
TOOLS = ["Python", "SQL", "Power BI", "pandas", "NumPy", "scikit-learn", "matplotlib", "Jupyter",
         "PyTorch", "OpenCV", "YOLO", "Gemini", "ChromaDB", "Azure", "TypeScript", "Git"]
PALE = {"pandas", "DuckDB", "Hugging Face", "TypeScript"}      # icons whose white stays pale in light mode
# File types that count as code in the language chart. Data, images and docs are left out.
LANGUAGES = {".py": "Python", ".ipynb": "Jupyter", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
             ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".css": "CSS", ".html": "HTML",
             ".sql": "SQL", ".swift": "Swift", ".ps1": "PowerShell", ".sh": "Shell", ".r": "R", ".java": "Java"}
# ===========================================================================

PALETTES = {
    "koi": {
        "dark": dict(
            red="#EE4B34", label="#FF6B54", name=["#EE4B34"], gold="#F2B84B", white="#F5EFEA", panda="#F5EFEA", mid="#8F6A66",
            text="#F1ECE9", soft="#A79C9E", sky="#100C10", rim="#3A2226", empty="#24171B",
            heat=["#7A2A22", "#B53A2A", "#EE4B34", "#FFA48F"],
            far="#241519", ring="#3D1518", sun="#EE4B34", bars="#EE4B34",
            wall=["#211A1F", "#261E23", "#1D171B"], pane="#3A2F35", lit=["#FFE7C4"],
            leaf=["#8C2A22", "#A8352A", "#6F211D"], trunk="#3A2226", street="#0B080A", kerb="#4A2A2B"),
        "light": dict(
            red="#D93A24", label="#BE3420", name=["#D93A24"], gold="#9A5F00", white="#2B2326", panda="#F6DAD4", mid="#C08A83",
            text="#2B2326", soft="#6F6568", sky="#FFFBFA", rim="#EFD6D0", empty="#F7E3DE",
            heat=["#E88E7C", "#D65F49", "#B33220", "#74190D"],
            far="#F6DFDA", ring="#FFDDD6", sun="#E2442E", bars="#E2442E",
            wall=["#2F272B", "#372E32", "#292226"], pane="#51464B", lit=["#FFDDA6"],
            leaf=["#D9503D", "#E87563", "#C23F2E"], trunk="#6B4A46", street="#2B2326", kerb="#5A4A4E"),
    },
    "cyberpunk": {
        "dark": dict(
            red="#FF2E88", label="#1FE5F2", name=["#FF2E88", "#1FE5F2"], gold="#FCEE0A", white="#1FE5F2", panda="#D9FBFF", mid="#7C5CFF",
            text="#EFEDFF", soft="#A59FD0", sky="#0B0620", rim="#33237A", empty="#1A1140",
            heat=["#0E5C70", "#0F8FA3", "#1FE5F2", "#D6FCFF"],
            far="#1D1146", ring="#2A1058", sun="#FF2E88", bars="#831A86",
            wall=["#100A2E", "#140C38", "#0D0828"], pane="#2B1F5C", lit=["#1FE5F2", "#FCEE0A", "#FF7AB8"],
            leaf=["#0E8FA3", "#6A35D9", "#0B6F86"], trunk="#2B1F5C", street="#060314", kerb="#1FE5F2"),
        "light": dict(
            red="#E0106A", label="#00758C", name=["#E0106A", "#0089A3"], gold="#B54300", white="#0089A3", panda="#C9EEF5", mid="#8B6CF0",
            text="#1E1246", soft="#665C93", sky="#FBF9FF", rim="#DCCEFA", empty="#E6DBFB",
            heat=["#58B4C4", "#2495A8", "#006F85", "#00414F"],
            far="#E6DBFB", ring="#E6D6FF", sun="#FF2E88", bars="#D98AE6",
            wall=["#1E1246", "#251755", "#1A0F3D"], pane="#3D2D78", lit=["#4DEBF5", "#FCEE0A", "#FF9CCB"],
            leaf=["#12A5BA", "#8B6CF0", "#0D8CA0"], trunk="#4A3A85", street="#1E1246", kerb="#0FB5C9"),
    },
}


def theme(mode):
    """The colors for one mode. For "both", CSS variables that shift between the palettes."""
    if PALETTE != "both":
        return {**PALETTES[PALETTE][mode], "pairs": []}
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
    return {**names, "pairs": pairs}


def shifting(t, drawing):
    """The styles that move a drawing between the palettes. Only the colors it uses, so small pieces stay small."""
    pairs = [pair for pair in t["pairs"] if f"var({pair[0]})" in drawing]
    if not pairs:
        return ""
    koi, neon = "".join(f"{v}:{a};" for v, a, _ in pairs), "".join(f"{v}:{b};" for v, _, b in pairs)
    return ("".join(f"@property {v}{{syntax:'&lt;color&gt;';inherits:true;initial-value:{a}}}" for v, a, _ in pairs)
            + f"svg{{{koi}animation:palette 32s linear 3s infinite}}"
            + f"@keyframes palette{{0%,22%,78%,100%{{{koi}}}28%,72%{{{neon}}}}}")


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


ART = {
    "briefcase": """
        ....gggg....
        ....g..g....
        gggggggggggg
        gggggggggggg
        ggggg..ggggg
        ............
        ggggg..ggggg
        gggggggggggg
        gggggggggggg
        gggggggggggg""",
    "medal": """
        rrr......rrr
        .rrr....rrr.
        ..rrr..rrr..
        ...gggggg...
        ..gg...ggg..
        ..gggg.ggg..
        ..gg...ggg..
        ..gg.ggggg..
        ..gg...ggg..
        ...gggggg...""",
    "trophy": """
        ..gggggggg..
        gggggggggggg
        g.gggggggg.g
        g.gggggggg.g
        .gggggggggg.
        ...gggggg...
        .....gg.....
        .....gg.....
        ...gggggg...
        ..gggggggg..""",
    "truck": """
        .........rrrr...
        dddddddd.rrrrr..
        dddddddd.rwwrrr.
        dddddddd.rwwwrr.
        dddddddd.rrrrrrr
        dddddddd.rrrrrrr
        rrrrrrrrrrrrrrrr
        .www......www...
        wwwww....wwwww..
        wwwww....wwwww..
        .www......www...""",
    "mug": """
        ..w..w.....
        .w..w......
        ..w..w.....
        ...........
        rrrrrrrr...
        rrrrrrrrrr.
        rrrrrrrr.rr
        rrrrrrrr.rr
        rrrrrrrrrr.
        rrrrrrrr...
        .rrrrrr....""",
}


def n(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"{extra}/>'


def text(x, y, words, fill, size=15, extra="", font=SANS):
    words = words.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{n(x)}" y="{n(y)}" font-size="{size}" fill="{fill}" {font}{extra}>{words}</text>'


END, MIDDLE, STRONG = ' text-anchor="end"', ' text-anchor="middle"', ' font-weight="600"'
LINK = ' class="a"'                                      # underlined, because it opens a page


# ------------------------------------------------------------ data from GitHub
def fetch(url, **head):
    """The text of a page. Tries three times, because GitHub drops a request now and then."""
    for wait in (5, 20, None):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-city", **head}), timeout=30).read().decode("utf-8")
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def fetch_days():
    """Return {date: contributions} for the last year, from the public page."""
    page = fetch(f"https://github.com/users/{USER}/contributions")
    cells = re.findall(r'data-date="([\d-]+)" id="([^"]+)"', page)
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page))
    if len(cells) < 300 or len(tips) < 300:
        raise SystemExit("The contribution page changed shape; keeping the old picture.")
    days = {}
    for date, cell in cells:
        count = re.match(r"([\d,]+) contribution", tips.get(cell, ""))
        days[dt.date.fromisoformat(date)] = int(count[1].replace(",", "")) if count else 0
    return days


def ask(path):
    token = os.environ.get("GITHUB_TOKEN")
    return json.loads(fetch("https://api.github.com/" + path, **({"Authorization": "Bearer " + token} if token else {})))


def search(kind, query):
    """Everything a GitHub search finds, up to the 1000 it allows."""
    items, page = [], 1
    while True:
        found = ask(f"search/{kind}?q={query}&per_page=100&page={page}")
        if found["incomplete_results"]:
            raise SystemExit("GitHub search timed out; keeping the old picture.")
        items += found["items"]
        if len(items) >= min(found["total_count"], 1000) or not found["items"]:
            return items, found["total_count"]
        page += 1


def files_changed(job):
    """Every file touched by these commits. Fetches history only, never file contents."""
    repo, commits = job
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        for attempt in range(3):                          # one dropped connection should not cost the whole picture
            folder = f"{temp}/{attempt}"
            if not subprocess.run(["git", "clone", "--quiet", "--bare", "--filter=blob:none", f"https://github.com/{repo}.git", folder],
                                  timeout=120, env=env).returncode:
                break
            time.sleep(5)
        listed = subprocess.run(["git", "-C", folder, "diff-tree", "--stdin", "--root", "-r", "--no-renames", "--name-only", "--no-commit-id"],
                                input="\n".join(commits) + "\n", check=True, timeout=60, env=env, capture_output=True, text=True, encoding="utf-8")
    return listed.stdout.splitlines()


def fetch_activity():
    """Public activity from GitHub search, and my own commits in each repo."""
    commits, total = search("commits", f"author:{USER}")
    repos = collections.defaultdict(list)
    for commit in commits:
        repos[commit["repository"]["full_name"]].append(commit["sha"])
    count = lambda query: search("issues", query)[1]
    radar = [("Commits", total), ("Pull requests", count(f"author:{USER}+type:pr")),
             ("Reviews", count(f"reviewed-by:{USER}+-author:{USER}+type:pr")),
             ("Issues", count(f"author:{USER}+type:issue")), ("Repos", len(repos))]
    return radar, sorted((repo, sorted(shas)) for repo, shas in repos.items())


def fetch_languages(repos):
    """The languages of the files in my own commits."""
    with ThreadPoolExecutor(5) as pool:
        names = [name for listed in pool.map(files_changed, repos) for name in listed]
    return collections.Counter(LANGUAGES[end] for name in names if (end := Path(name).suffix.lower()) in LANGUAGES)


def fetch_open_source():
    """The Highlights rows for my work on well-known projects. Work that was turned down drops out."""
    projects = collections.defaultdict(lambda: ([], []))            # merged, in review
    for pull in search("issues", f"author:{USER}+type:pr+-user:{USER}")[0]:
        # Meta and PyTorch merge through their own tools, which close the request and label it instead.
        labeled = pull["state"] == "closed" and "merged" in [label["name"].lower() for label in pull["labels"]]
        if pull["pull_request"].get("merged_at") or labeled:
            projects[pull["repository_url"].split("/repos/")[1]][0].append(pull)
        elif pull["state"] == "open" and not pull.get("draft"):
            projects[pull["repository_url"].split("/repos/")[1]][1].append(pull)
    rows = []
    for name, (merged, waiting) in projects.items():
        if ask(f"repos/{name}")["stargazers_count"] < STARS:
            continue
        newest = max(merged or waiting, key=lambda pull: pull["closed_at"] or pull["created_at"])
        kind = "Code" if re.match(r"\W*(feat|add|new|support|implement|introduce|docs?)\b", newest["title"], re.I) else "Fix"
        value, page = f"Merged Open Source {kind}" if merged else f"{kind} in review", newest["html_url"]
        if len(merged + waiting) > 1:                               # one row covers several, so it opens the list of them
            value, page = f"{len(merged)} Merged PRs", f"https://github.com/{name}/pulls?q=author%3A{USER}"
            if not merged:
                value = f"{len(waiting)} PRs in review"
            elif waiting:
                value = f"{len(merged)} Merged PR{'s' * (len(merged) > 1)}, {len(waiting)} in review"
        owner, repo = name.split("/")
        label = PROJECTS.get(name) or f"{owner.title() if owner.islower() else owner} {repo}"
        rows.append((bool(merged), newest["closed_at"] or newest["created_at"], label if len(label) <= 20 else label[:19] + "…", value, page))
    return [row[2:] for row in sorted(rows, reverse=True)[:OPEN_SOURCE]]


# ------------------------------------------------- blocks: each draws at x, y, w
def draw_name(t, x, y, w):
    """The pixel name, whose pixels gather when the page opens, with git-koi swimming over it."""
    rng, step = random.Random(5), w / 35                       # NGUYEN is 35 pixels wide
    out = []
    for row, word in enumerate(NAME):
        left = x
        for letter in word:
            glyph = GLYPHS[letter].split()
            for r, bits in enumerate(glyph):
                out += [rect(left + c * step, y + (row * 9 + r) * step, step * .88, step * .88, t["name"][row % len(t["name"])],
                             f' class="p" style="--x:{rng.randint(-90, 90)}px;--y:{rng.randint(-70, 70)}px"')
                        for c, bit in enumerate(bits) if bit == "1"]
            left += (len(glyph[0]) + 1) * step
    return "".join(out)


def draw_koi(x, y, w):
    if not KOI.exists():
        return ""
    data = base64.b64encode(KOI.read_bytes()).decode()
    return f'<image x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(w)}" href="data:image/gif;base64,{data}"/>'


def draw_card(t, x, y, w, line, size):
    """Label, dotted line, value, cut into one piece for each page the rows open: [name, page, words, top, drawing].
    The words sit on a stroke of the background color, which hides the dots behind them."""
    gap, up, cuts = 20, line // 2 + 5, []
    hide = f' style="paint-order:stroke;stroke:{t["sky"]};stroke-width:10px"'
    for title, rows in CARD:
        top = y - up
        if cuts:
            y += gap
        drawing = f'<path d="M{n(x)} {n(y-5)}H{n(x+w)}" stroke="{t["rim"]}"/>' + text(x, y, title, t["text"], size, STRONG + hide, MONO)
        for label, value, page in rows:
            y += line
            weight = END + (STRONG if title in BOLD else "")
            drawing += (f'<path d="M{n(x)} {n(y-3)}H{n(x+w)}" stroke="{t["mid"]}" stroke-width="1.4" stroke-dasharray="1.4 6" opacity=".7"/>'
                        + text(x, y, label, t["label"], size, hide, MONO) + text(x + w, y, value, t["text"], size, weight + hide, MONO))
            if page:                                                # again on top, because the stroke would cover the underline
                drawing += text(x + w, y, value, t["text"], size, weight + LINK, MONO)
            words = f"{label}: {value}."
            if cuts and cuts[-1][1] == (page or LINKEDIN):          # the row above opens the same page, so keep them together
                cuts[-1][2] += " " + words
                cuts[-1][4] += drawing
            else:
                name = re.sub(r"\W+", "-", label.lower()).strip("-")
                while name in [cut[0] for cut in cuts]:             # two projects can share a name, but not a file
                    name += "-2"
                cuts.append([name, page or LINKEDIN, words, top, drawing])
            top, drawing = y + line - up, ""
        y += line
    return cuts


def pixels(t, art, x, y, cell, pale=False):
    """Pixel art, one path for each ink."""
    out = []
    for ink, fill in (("r", t["red"]), ("w", t["panda"] if pale else t["white"]), ("d", t["mid"]), ("g", t["gold"])):
        d = "".join(f"M{n(x+c*cell)} {n(y+r*cell)}h{cell}v{cell}h-{cell}z"
                    for r, line in enumerate(art.split()) for c, ch in enumerate(line) if ch == ink)
        if d:
            out.append(f'<path d="{d}" fill="{fill}" shape-rendering="crispEdges"/>')
    return "".join(out)


def draw_tools(t, x, y, w, across):
    slot, out = w / across, []
    for i, tool in enumerate(TOOLS):
        mid, top = x + slot * (i % across + .5), y + i // across * 100
        out.append(pixels(t, ICONS[tool], mid - 24, top, 4, tool in PALE) + text(mid, top + 72, tool, t["text"], 14, MIDDLE))
    return "".join(out)


def link(t, path):
    """The gold dashes that flow through all three project pictures."""
    return f'<path class="flow" d="{path}" fill="none" stroke="{t["gold"]}" stroke-width="1.6" stroke-dasharray="5 4"/>'


def page(t, x, y, w, h, marked):
    """A sheet with a folded corner. The marked line gets a gold square."""
    rows = int((h - 16) / 24)
    out = [f'<path d="M{x} {y}h{w-12}l12 12v{h-12}h-{w}z" fill="none" stroke="{t["text"]}" stroke-width="2" stroke-linejoin="round"/>']
    for i in range(rows):
        top = y + 14 + i * 24
        out.append(rect(x + 9, top, 8, 8, t["gold"] if i in marked else t["mid"]) + rect(x + 23, top, (w - 34) * (1, .8, .9, .7)[i % 4], 3, t["text"])
                   + rect(x + 23, top + 6, (w - 34) * .6, 3, t["mid"]))
    return "".join(out)


def draw_kpmg(t):
    """Many papers in, one brief out, and each finding tied to its paper. 310 by 120."""
    sheet = lambda c, r: f"M{c*15} {4+r*23}h7l4 4v11h-11z"
    cited = [(7, 0), (4, 1), (9, 2), (2, 3)]
    plain = "".join(sheet(c, r) for r in range(5) for c in range(11) if (c, r) not in cited)
    lines = "".join(f"M{c*15+13} {4+r*23+8}C{c*15+60} {4+r*23+8} 160 {18+i*24+4} 197 {18+i*24+4}" for i, (c, r) in enumerate(cited))
    return (f'<path d="{plain}" fill="{t["mid"]}" opacity=".6"/><path d="{"".join(sheet(*at) for at in cited)}" fill="{t["gold"]}"/>'
            + link(t, lines) + page(t, 200, 4, 108, 112, range(4)))


def draw_loanwick(t):
    """Two loans that both point at the same truck. 196 by 120."""
    return (link(t, "M62 30C92 30 84 62 108 62M62 90C92 90 84 66 108 66") + page(t, 2, 4, 56, 48, [0]) + page(t, 2, 68, 56, 48, [0])
            + pixels(t, ART["truck"], 114, 38, 5))


def draw_vision(t):
    """A tracked hand, guided to the mug the camera has found. 196 by 120."""
    corners = "M112 24v-12h12M184 12h12v12M196 80v12h-12M124 92h-12v-12"
    return (link(t, "M52 66C70 34 86 44 106 52") + pixels(t, ICONS["MediaPipe"], 0, 58, 5) + pixels(t, ART["mug"], 128, 26, 5)
            + f'<path d="{corners}" fill="none" stroke="{t["gold"]}" stroke-width="3"/>')


def draw_words(t, x, y, project, big=False):
    """The badge sits beside the name and the reason it matters, so the win reads first. 140 tall."""
    badge, name, why, role, where, lines, _ = project
    return (pixels(t, ART[badge], x, y + 4, 3.4) + text(x + 52, y + 17, name, t["text"], 20 if big else 17, STRONG + LINK)
            + text(x + 52, y + 38, why, t["gold"], 17 if big else 16, STRONG) + text(x, y + 68, role, t["text"], 14, STRONG)
            + text(x, y + 88, where, t["soft"], 14) + "".join(text(x, y + 114 + i * 20, line, t["text"], 14) for i, line in enumerate(lines)))


def draw_proudest(t, x, y, w, narrow):
    """KPMG in a gold frame, then the two wins, which stack on narrow screens. Three drawings."""
    picture = lambda draw, x, y, scale: f'<g transform="translate({n(x)} {n(y)}) scale({scale})">{draw(t)}</g>'
    kpmg, *wins = PROUDEST
    tall = 328 if narrow else 188
    frame = f'<rect x="{x}" y="{y}" width="{w}" height="{tall}" rx="10" fill="{t["gold"]}" fill-opacity=".05" stroke="{t["gold"]}" stroke-width="2"/>'
    out = [frame + (picture(draw_kpmg, x + 17, y + 18, 1.12) + draw_words(t, x + 17, y + 170, kpmg, True) if narrow else
                    picture(draw_kpmg, x + 24, y + 25, 1.15) + draw_words(t, x + 408, y + 24, kpmg, True))]
    for i, (draw, project) in enumerate(zip((draw_loanwick, draw_vision), wins)):
        left, top = (x, y + tall + 30 + i * 164) if narrow else (x + i * 385, y + tall + 30)
        out.append(picture(draw, left, top + 16, .86) + draw_words(t, left + 188, top, project))
    return out


def draw_languages(t, x, y, w, counts):
    total, ranked = max(1, sum(counts.values())), counts.most_common()
    rows = ranked[:4] + ([("Other", sum(c for _, c in ranked[4:]))] if len(ranked) > 4 else [])
    out, left, long = [], x + 96, w - 96 - 52
    for i, (name, count) in enumerate(rows):
        base, share = y + i * 36, count / total
        out += [text(x, base, name, t["text"]), rect(left, base - 10, long, 10, t["empty"]), rect(left, base - 10, long * share, 10, t["red"]),
                text(x + w, base, "<1%" if share < .005 else f"{share:.0%}", t["text"], 15, END)]
    return "".join(out)


def draw_radar(t, cx, cy, size, counts):
    """Rings at 1, 10, 100 and 1000, so one issue and a hundred commits fit on the same chart."""
    top = max(3, math.ceil(math.log10(max(1, max(v for _, v in counts)))))
    reach = lambda v: size * (1 + math.log10(v)) / (top + 1) if v else 0
    turn = [math.radians(-90 + 360 / len(counts) * i) for i in range(len(counts))]
    at = lambda i, far: (cx + far * math.cos(turn[i]), cy + far * math.sin(turn[i]))
    shape = lambda fars: "M" + "L".join("{} {}".format(*map(n, at(i, far))) for i, far in enumerate(fars)) + "z"
    grid = "".join(shape([size * ring / (top + 1)] * len(counts)) for ring in range(1, top + 2))
    out = [f'<path d="{grid}" fill="none" stroke="{t["mid"]}" opacity=".45"/>',
           f'<path d="{shape([reach(v) for _, v in counts])}" fill="{t["red"]}" fill-opacity=".35" stroke="{t["red"]}" stroke-width="2" stroke-linejoin="round"/>']
    for i, (label, value) in enumerate(counts):
        x, y = at(i, size + 12)
        side = MIDDLE if abs(x - cx) < 9 else "" if x > cx else END
        y += 0 if y < cy - size else 12 if y > cy + size / 2 else 5
        out.append(f'<text x="{n(x)}" y="{n(y)}" font-size="15" fill="{t["text"]}"{side} {SANS}>{label} <tspan font-weight="600">{value:,}</tspan></text>')
    return "".join(out)


# My contributions as a city or as blocks. YEAR at the top picks which.
SCALE, GROUND, STREET, MAX_ROWS, FLOOR = .69, 300, 58, 15, 13


def by_week(days):
    """Weekly totals, from Sunday."""
    weeks = {}
    for day, count in sorted(days.items()):
        week = day - dt.timedelta(days=(day.weekday() + 1) % 7)
        weeks[week] = weeks.get(week, 0) + count
    return list(weeks.items())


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


def draw_city(t, y, w, pad, days, weeks):
    """Every building is a week and every lit window is a contribution, with the months along the street."""
    wide, edge, weeks = w / SCALE, pad / SCALE, by_week(days)[-weeks:]
    peak = max(1, max(count for _, count in weeks))
    per = max(1, math.ceil(peak / 48))                    # contributions per window
    slot, sun = (wide - edge * 2) / len(weeks), wide * .74
    out = [f'<circle cx="{n(sun)}" cy="{GROUND-60}" r="{r}" fill="{c}"/>' for r, c in ((205, t["ring"]), (128, t["sun"]))]
    # Neon bars across the sun, thicker toward the ground. In koi colors they match the sun.
    bars = "".join(rect(sun - 140, GROUND - 136 + i * 24, 280, 3 + i * 2, t["bars"]) for i in range(6))
    out.append(f'<clipPath id="s"><circle cx="{n(sun)}" cy="{GROUND-60}" r="128"/></clipPath><g clip-path="url(#s)">{bars}</g>' + skyline(t))
    months, seen = [], set()
    for i, (week, count) in enumerate(weeks):
        rng, x = random.Random(week.isoformat()), edge + i * slot
        out.append(building(t, x, slot - 2.5, count, peak, per, i, rng) if count else park(t, x, slot - 2.5, rng))
        if week.day <= 7 and week.month not in seen:
            seen.add(week.month)
            months.append(text(min(x * SCALE, w - pad - 26), y + (GROUND + STREET / 2) * SCALE + 6, week.strftime("%b"), "#CFC6CB", 14))
    window = "a contribution" if per == 1 else f"{per} contributions"
    return (text(pad, y + 4, f"Each building is a week. Each lit window is {window}.", t["soft"], 14)
            + f'<clipPath id="g"><rect width="{n(wide)}" height="{GROUND}"/></clipPath><g transform="translate(0 {n(y)}) scale({SCALE})">'
              f'<g clip-path="url(#g)">{"".join(out)}</g>{rect(0, GROUND, wide, STREET, t["street"])}{rect(0, GROUND, wide, 3, t["kerb"])}</g>{"".join(months)}')


def draw_year(t, x, y, w, days, weeks):
    """The latest weeks as 3D blocks, one per day, with y at the back edge. Height and color both show the count."""
    lean, deep, tallest = 4.5, 9, 84                      # one day is this far left and down
    slot = (w - 7 * lean) / weeks
    wide, dx, dy = slot - 2, lean * .8, deep * .8
    start = max(days) - dt.timedelta(days=(max(days).weekday() + 1) % 7, weeks=weeks - 1)
    days = {day: count for day, count in days.items() if day >= start}
    peak, best = max(1, max(days.values())), max(days, key=lambda day: (days[day], day))
    flat, blocks, months, seen, label = [], [], [], set(), ""
    for day, count in sorted(days.items(), key=lambda item: ((item[0] - start).days % 7, item[0])):
        week, row = divmod((day - start).days, 7)
        left, low = x + 7 * lean + week * slot - (row + 1) * lean, y + (row + 1) * deep       # front left corner
        if row == 0 and day.day <= 7 and day.month not in seen:
            seen.add(day.month)
            months.append(text(x + week * slot, y + 7 * deep + 26, day.strftime("%b"), t["soft"], 14))
        if not count:
            flat.append(f"M{n(left)} {n(low)}h{n(wide)}l{n(dx)} {n(-dy)}h{n(-wide)}z")
            continue
        up = 4 + (tallest - 4) * count / peak
        ink = t["heat"][min(3, int(4 * math.sqrt(count / peak)))]
        blocks.append(
            f'<g class="b" style="animation-delay:{week*.03:.2f}s"><path fill="{ink}" d="M{n(left)} {n(low)}v{n(-up)}l{n(dx)} {n(-dy)}h{n(wide)}v{n(up)}l{n(-dx)} {n(dy)}z"/>'
            f'<path opacity=".14" d="M{n(left)} {n(low)}v{n(-up)}h{n(wide)}v{n(up)}z"/><path opacity=".42" d="M{n(left+wide)} {n(low)}v{n(-up)}l{n(dx)} {n(-dy)}v{n(up)}z"/></g>')
        if day == best:
            label = text(min(left + wide / 2 + dx, x + w - 44), low - up - dy - 8, f"{count} on {day:%b} {day.day}", t["text"], 14, MIDDLE + STRONG)
    return f'<path d="{"".join(flat)}" fill="{t["empty"]}"/>{"".join(blocks)}{label}{"".join(months)}'


# ------------------------------------------------------------------- pieces
STYLE = (".a{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}"
         ".p{animation:gather 1.5s cubic-bezier(.16,1,.3,1) both}@keyframes gather{from{transform:translate(var(--x),var(--y));opacity:.3}}"
         ".flow{animation:flow 1.4s linear infinite}@keyframes flow{to{stroke-dashoffset:-18}}"
         ".lit{animation:on .5s steps(3) both}@keyframes on{from{opacity:0}}"
         ".b{transform-box:fill-box;transform-origin:50% 100%;animation:rise .7s cubic-bezier(.16,1,.3,1) both}@keyframes rise{from{transform:scaleY(0)}}")


def tile(t, w, h):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="11.5" fill="{t["sky"]}" stroke="{t["rim"]}"/>'


def draw_pieces(t, narrow, days, work):
    """Every piece as (name, page, words, picture), in reading order. A piece is a window onto a larger drawing, so edges line up.

    Wide: my name (362) and the card (448) side by side, with the 20 GitHub puts between them, over a panel of the
    same total width, 830. That fits the column on a GitHub profile once the window is 1280 wide. Narrow: everything stacks.
    """
    # Narrow pictures are drawn large and GitHub shrinks them to fit. Rows stay taller than a line of text, or gaps would show.
    zoom, gap = (1.5, 20) if narrow else (1, 20)

    def cut(name, page, words, drawing, x, top, w, h, extra=""):
        return name, page, words, (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {top} {w} {h}" width="{n(w*zoom)}" height="{n(h*zoom)}" preserveAspectRatio="none">'
            f'<style>{shifting(t, drawing)}{STYLE}{extra}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{drawing}</svg>')

    # My name, then the card, one piece for each page it opens. Both tiles are as tall as the card's rows need.
    lines, gaps = sum(1 + len(rows) for _, rows in CARD) - 1, (len(CARD) - 1) * 20
    if narrow:
        pieces = [cut("name", LINKEDIN, NAME_WORDS, tile(t, 430, 210) + draw_name(t, 65, 36, 300), 0, 0, 430, 210)]
        w, h, first = 430, 44 + lines * 34 + gaps + 34, -gap
        cuts = draw_card(t, 24, 44, w - 48, 34, 15)
    else:
        w, h, first = 448, 46 + lines * 24 + gaps + 30, 0
        name = tile(t, 362, h) + draw_name(t, 36, h // 2 - 65, 290) + draw_koi(26, h // 2 - 155, 310)
        pieces = [cut("name", LINKEDIN, NAME_WORDS, name, 0, 0, 362, h)]
        cuts = draw_card(t, 24, 46, w - 48, 24, 14)
    tops = [first] + [top for *_, top, _ in cuts[1:]] + [h]
    for (name, page, words, _, drawing), top, bottom in zip(cuts, tops, tops[1:]):
        pieces.append(cut("card-" + name, page, words, tile(t, w, h) + drawing, 0, top, w, bottom - top))

    # The panel below.
    w, pad = (430, 24) if narrow else (830, 40)
    inner, y, rules, body = w - pad * 2, 0, [], []

    def section(height, drawing, title="", note=""):
        """A rule, a heading and a drawing. Moves y down to where the next section starts."""
        nonlocal y
        if y:
            rules.append(f"M{pad} {y}H{w-pad}")
        body.append((text(pad, y + 48, title, t["text"], 18, STRONG) if title else "")
                    + (text(w - pad, y + 48, note, t["soft"], 14, END) if note else "") + drawing)
        y += height

    weeks = 26 if narrow else 53
    shown = sorted(days)[-(weeks * 7):]
    total = f"{sum(days[day] for day in shown)} contributions"

    def year(title, second):
        """The street ends one pixel past its section, so it hides the rule below it."""
        if YEAR != "blocks":
            section(316, draw_city(t, y + 70, w, pad, days, weeks), title, total)
        if YEAR != "city":
            section(296, draw_year(t, pad, y + 176, inner, days, weeks), second if YEAR == "both" else title, total)

    solve = "My best Rubik's Cube solve, in seconds"
    if narrow:
        kpmg, loanwick, vision = draw_proudest(t, pad, 72, inner, True)
        section(768, kpmg, "What I'm proudest of")
        section(484, draw_tools(t, pad, y + 80, inner, 4), "Tools")
        section(280, draw_languages(t, pad, y + 94, inner, work["languages"]), "Languages in my commits")
        year("My last six months", "Day by day")
        section(440, cube.draw_cube(90, y + 22, 250) + cube.draw_timer(t, 95, y + 294, 12) + text(w / 2, y + 408, solve, t["text"], 15, MIDDLE))
        wins = [(0, 416, w, 166), (0, 582, w, 176)]
    else:
        kpmg, loanwick, vision = draw_proudest(t, pad, 74, inner, False)
        section(466, kpmg, "What I'm proudest of")
        section(284, draw_tools(t, pad - 14, y + 80, inner + 28, 8), "Tools")
        section(298, draw_languages(t, pad, y + 94, 330, work["languages"]) + text(pad + 420, y + 48, "Activity", t["text"], 18, STRONG)
                + draw_radar(t, pad + 552, y + 170, 84, work["radar"]), "Languages in my commits", "log scale")
        year("My year", "Day by day")
        section(282, cube.draw_cube(pad + 42, y + 16, 250) + cube.draw_timer(t, pad + 398, y + 78, 13) + text(pad + 398, y + 206, solve, t["text"], 16))
        wins = [(0, 278, w // 2, 178), (w // 2, 278, w // 2, 178)]
    back = tile(t, w, y) + f'<path d="{"".join(rules)}" stroke="{t["rim"]}"/>'
    low, rest = wins[0][1], wins[1][1] + wins[1][3]                 # 10 above a rule, so no line is split between two pieces
    pages = [(re.sub(r"\W+", "-", name.lower()), page, f"{name}. {why}: {role}, {where}. {' '.join(lines)}")
             for _, name, why, role, where, lines, page in PROUDEST]
    pieces.append(cut(*pages[0], back + body[0], 0, -gap, w, low + gap))
    pieces += [cut(*page, back + drawing, *window) for page, drawing, window in zip(pages[1:], (loanwick, vision), wins)]
    pieces.append(cut("stats", f"https://github.com/{USER}?tab=repositories", STATS_WORDS, back + "".join(body[1:]), 0, rest, w, y - rest,
                      cube.style(12 if narrow else 13)))
    return pieces


NAME_WORDS = "Khoi Nguyen."
STATS_WORDS = ("The tools I use, the languages in my commits, my GitHub activity, my year of contributions as a city with a building "
               "for each week, and a Rubik's Cube solving itself in 7.59 seconds, my personal best.")


def write_readme(pieces):
    """Stack the pieces. A line break after each one keeps the order on any screen."""
    names, out = [name for name, *_ in pieces], ["<!-- Written by scripts/draw.py. Change the words and links there. -->\n<p>"]
    last_row = [name for name in names if name.startswith("card-")][-1]
    for name, page, words, _ in pieces:
        file = lambda size, mode: f"assets/{name}-{size}-{mode}.svg"
        place = "left" if name == "name" else "top"
        # My name floats beside the card, and the two wins share a line, so neither is followed by a break.
        end = {"name": "", names[-3]: "", names[-1]: "", last_row: '<br clear="all">'}.get(name, "<br>")
        out.append(f'<a href="{page}"><picture><source media="(max-width: 1279px) and (prefers-color-scheme: dark)" srcset="{file("narrow", "dark")}">'
                   f'<source media="(max-width: 1279px)" srcset="{file("narrow", "light")}"><source media="(prefers-color-scheme: dark)" srcset="{file("wide", "dark")}">'
                   f'<img align="{place}" src="{file("wide", "light")}" alt="{words}"></picture></a>{end}'
                   + ("" if name == names[-3] else "\n"))
    links = [("<b>KPMG AI Research Agent</b>", KPMG), ("LoanWick", LOANWICK), ("Vision&nbsp;OS", VISION), ("ACM&nbsp;Research", ACM), ("LinkedIn", LINKEDIN)]
    row = " &nbsp;·&nbsp;\n  ".join(f'<a href="{page}">{name}</a>' for name, page in links)
    (ASSETS.parent / "README.md").write_text(out[0] + "\n" + "".join(out[1:]) + f'</p>\n\n<p align="center">\n  {row}\n</p>\n', encoding="utf-8", newline="\n")


if __name__ == "__main__":
    days, (radar, repos), rows = fetch_days(), fetch_activity(), fetch_open_source()
    sources = [file.read_bytes() for file in (*sorted(Path(__file__).parent.glob("*.py")), KOI) if file.exists()]
    seen = hashlib.sha256(repr((sorted(days.items()), radar, repos, rows, sources)).encode()).hexdigest()
    if SEEN.exists() and SEEN.read_text() == seen:
        print("Nothing new since the last drawing.")
        raise SystemExit
    work = {"radar": radar, "languages": fetch_languages(repos)}
    dict(CARD)["Highlights"].extend(rows)
    ASSETS.mkdir(parents=True, exist_ok=True)
    drawn = set()
    for mode, t in THEMES.items():
        for size in ("wide", "narrow"):
            pieces = draw_pieces(t, size == "narrow", days, work)
            for name, *_, picture in pieces:
                file = ASSETS / f"{name}-{size}-{mode}.svg"
                file.write_text(picture, encoding="utf-8", newline="\n")
                drawn.add(file)
    for old in set(ASSETS.glob("*.svg")) - drawn:                   # a piece that was renamed or removed
        old.unlink()
    write_readme(pieces)
    SEEN.write_text(seen)
    print(f"Drew {sum(days.values())} contributions in {len(pieces)} pieces.")
