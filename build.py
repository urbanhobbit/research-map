#!/usr/bin/env python3
"""Build a research map: every paper a dot, grouped into the themes you name, linked to the papers
that share its topic.

    pip install pyyaml
    python3 build.py              # reads papers.yaml and themes.yaml, writes site/
    python3 build.py --out docs   # another output folder

site/research-map.js is the whole map in one file (data, styles and code). Put it on any page with
one line, <script src="research-map.js"></script>, and the map appears where the line is.
site/index.html is a plain page that shows it.

Links between papers come from the words their titles and abstracts share (TF-IDF cosine
similarity: each paper's three closest papers, if close enough). themes.yaml can cut a link or
add one by hand; or links: links.yaml there takes every link, with its reason, from that file. The layout is computed here, once, so every visitor sees the same picture.
themes.yaml picks one of four layouts: bubbles (each theme its own bubble), overlap (two or three
overlapping circles, so a paper can sit in two themes at once), network (each theme a hub, each
paper on a line from its hub, its short name beside it) or partition (the papers fill one oval, a cell
each, with the paper's name in it; this one is laid out in the browser, by src/partition.js; open: themes
shows the themes first and a theme's papers, with sketches, on a click). With timeline: beside it also lays out the map
and a compact timeline side by side, and with where: it adds buttons that light up the papers set in
one place.
"""
import argparse
import json
import math
import random
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

# the template's version; a new one also gets an entry in CHANGELOG.md and a git tag (v1.0.0)
VERSION = "1.3.0"

try:
    import yaml
except ImportError:
    sys.exit("build.py needs PyYAML: pip install pyyaml")

HERE = Path(__file__).resolve().parent
TOPK, FLOOR = 3, 0.10   # links: each paper's 3 closest papers, if their similarity is at least FLOOR
SHAPES = {"svg", "g", "path", "line", "polyline", "polygon", "rect", "circle", "ellipse", "text"}  # in a sketch
ADDED = 0.2             # strength given to a link added by hand, or listed in a links file
STRONG = 0.4            # and to one marked strong there
COLORS = ["#0b4f6c", "#5f8a3a", "#c2563f", "#5a5ea8", "#a8003b", "#7b5e8f", "#b07d1a", "#2f7f7a"]

# English stop words: the list scikit-learn uses (BSD-3-Clause; from the Glasgow Information Retrieval
# Group), plus words common to every abstract
STOP = set("""
    a about above across after afterwards again against all almost alone along already also although
    always am among amongst amoungst amount an and another any anyhow anyone anything anyway anywhere
    are around as at back be became because become becomes becoming been before beforehand behind being
    below beside besides between beyond bill both bottom but by call can cannot cant co con could
    couldnt cry de describe detail do done down due during each eg eight either eleven else elsewhere
    empty enough etc even ever every everyone everything everywhere except few fifteen fifty fill find
    fire first five for former formerly forty found four from front full further get give go had has
    hasnt have he hence her here hereafter hereby herein hereupon hers herself him himself his how
    however hundred i ie if in inc indeed interest into is it its itself keep last latter latterly least
    less ltd made many may me meanwhile might mill mine more moreover most mostly move much must my
    myself name namely neither never nevertheless next nine no nobody none noone nor not nothing now
    nowhere of off often on once one only onto or other others otherwise our ours ourselves out over own
    part per perhaps please put rather re same see seem seemed seeming seems serious several she should
    show side since sincere six sixty so some somehow someone something sometime sometimes somewhere
    still such system take ten than that the their them themselves then thence there thereafter thereby
    therefore therein thereupon these they thick thin third this those though three through throughout
    thru thus to together too top toward towards twelve twenty two un under until up upon us very via
    was we well were what whatever when whence whenever where whereafter whereas whereby wherein
    whereupon wherever whether which while whither who whoever whole whom whose why will with within
    without would yet you your yours yourself yourselves
    paper papers study studies findings results using use used approach new propose article provide
    based research evidence
""".split())
TOKEN = re.compile(r"\b[^\W\d_](?:[^\W\d_]|-)+\b")  # words of two or more letters, in any alphabet


def fail(msg):
    sys.exit("research-map: " + msg)


def plain(s):
    """Markdown-ish text to plain text: drop *emphasis*, [links](url) and extra spaces."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", str(s or ""))
    s = re.sub(r"[*_`]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# --- reading and checking the two files ----------------------------------------------------------

def read_yaml(path):
    try:
        return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        fail(f"{Path(path).name}: file not found")
    except yaml.YAMLError as e:
        m = getattr(e, "problem_mark", None)
        where = f" (line {m.line + 1})" if m else ""
        fail(f"{Path(path).name}{where}: this is not valid YAML. A common cause is a title with a colon "
             f"in it: put the title in quotes, like title: \"Who Answers? Bias in Surveys\". Details: {e}")


def load(papers_path, themes_path, extra=None):
    pdoc, tdoc = read_yaml(papers_path), read_yaml(themes_path)
    if extra and isinstance(tdoc, dict):
        tdoc.update(extra)  # settings the demo page adds to an example file
    papers_path, themes_path = Path(papers_path).name, Path(themes_path).name  # for messages
    if not isinstance(pdoc, dict) or not isinstance(pdoc.get("papers"), list) or not pdoc["papers"]:
        fail(f"{papers_path}: expected a list of papers under 'papers:'")
    if not isinstance(tdoc, dict) or not isinstance(tdoc.get("themes"), list) or not tdoc["themes"]:
        fail(f"{themes_path}: expected a list of themes under 'themes:'")
    papers, themes = pdoc["papers"], tdoc["themes"]
    for i, p in enumerate(papers):
        if not isinstance(p, dict):
            fail(f"{papers_path}: paper {i + 1} is not a set of fields (key:, title:, ...)")
        if p.get("key") in (None, ""):
            fail(f"{papers_path}: paper {i + 1} has no key")
        p["key"] = str(p["key"])
        if not p.get("title"):
            fail(f"{papers_path}: paper '{p['key']}' has no title")
        a = p.get("authors") or []
        p["authors"] = [x.strip() for x in a.split(",") if x.strip()] if isinstance(a, str) else [str(x) for x in a]
    keys = [p["key"] for p in papers]
    dup = [k for k, c in Counter(keys).items() if c > 1]
    if dup:
        fail(f"{papers_path}: keys used twice: {', '.join(dup)}")
    layout = str(tdoc.get("layout") or "bubbles").strip().lower()
    if layout not in ("bubbles", "overlap", "network", "partition"):
        fail(f"{themes_path}: layout should be bubbles, overlap, network or partition, not {tdoc.get('layout')!r}")
    if layout == "overlap" and len(themes) > 3:
        fail(f"{themes_path}: layout: overlap draws two or three overlapping circles, and you have {len(themes)} "
             f"themes. Merge some themes, or use layout: bubbles")
    first = str(tdoc.get("open") or "papers").strip().lower()
    if first not in ("papers", "themes"):
        fail(f"{themes_path}: open should be papers or themes, not {tdoc.get('open')!r}")
    if first == "themes" and layout != "partition":
        fail(f"{themes_path}: open: themes only works with layout: partition")
    theme_of = {}
    for t, th in enumerate(themes):
        if not isinstance(th, dict) or th.get("name") in (None, ""):
            fail(f"{themes_path}: theme {t + 1} has no name")
        th["name"] = str(th["name"])
        c = th.get("color")
        if c is not None and not re.fullmatch(r"#[0-9a-fA-F]{3,8}|[a-zA-Z]{3,20}", str(c)):
            fail(f"{themes_path}: the color of '{th['name']}' should look like '#0b4f6c' or 'teal', not {c!r}")
        ps = th.get("papers") or []
        if not isinstance(ps, list):
            fail(f"{themes_path}: the papers of '{th['name']}' should be a list, like [key1, key2]")
        th["papers"] = [str(k) for k in ps]
        for k in th["papers"]:
            if k in theme_of:
                fail(f"{themes_path}: '{k}' is in two themes ({themes[theme_of[k]]['name']}, {th['name']}). "
                     f"To show a paper in two themes, set layout: overlap or layout: network and list it under "
                     f"also: in the second theme")
            theme_of[k] = t
        also = th.get("also") or []
        if not isinstance(also, list):
            fail(f"{themes_path}: also: of '{th['name']}' should be a list, like [key1, key2]")
        if also and layout in ("bubbles", "partition"):
            fail(f"{themes_path}: '{th['name']}' has also:, which only works with layout: overlap or layout: network")
        th["also"] = [str(k) for k in also]
    missing = [k for k in keys if k not in theme_of]
    unknown = [k for k in theme_of if k not in set(keys)]
    if missing:
        fail(f"{themes_path}: these papers have no theme yet: {', '.join(missing)}")
    if unknown:
        fail(f"{themes_path}: these keys are not in {papers_path}: {', '.join(unknown)}")
    if any(not th["papers"] for th in themes):
        fail(f"{themes_path}: every theme needs at least one paper")
    for p in papers:
        p["theme"] = theme_of[p["key"]]
        p["themes"] = [p["theme"]]
    byk = {p["key"]: p for p in papers}
    for t, th in enumerate(themes):
        for k in th["also"]:
            if k not in byk:
                fail(f"{themes_path}: also: of '{th['name']}' lists '{k}', which is not in {papers_path}")
            if t in byk[k]["themes"]:
                fail(f"{themes_path}: '{k}' is listed twice in '{th['name']}'")
            byk[k]["themes"] = sorted(byk[k]["themes"] + [t])
    numeric = [int(p["year"]) for p in papers if str(p.get("year", "")).strip().isdigit()]
    latest = max(numeric) if numeric else 2026
    for p in papers:
        y = str(p.get("year", "")).strip()
        p["ynum"] = int(y) if y.isdigit() else latest   # "forthcoming" sits with the latest year
        p["ylabel"] = y if y.isdigit() else y.capitalize()
        # posted: the year a published paper first came out as a working paper (optional); the timeline
        # shows that year too when you point at the paper
        ps = str(p.get("posted", "")).strip()
        if ps and not ps.isdigit():
            fail(f"{papers_path}: posted: of '{p['key']}' should be a year, like 2022, not {p.get('posted')!r}")
        # status: published, working, or revise (revise and resubmit: striped with layout: partition, a
        # working paper everywhere else)
        status = str(p.get("status", "published")).strip().lower()
        p["revise"] = status.startswith(("revise", "r&r"))
        working = p["working"] = status.startswith("work") or p["revise"]
        p["posted"] = int(ps) if ps and not working and int(ps) < p["ynum"] else None
        # where: the place or places a paper is about (optional), for the Where buttons
        w = p.get("where") or []
        if isinstance(w, dict):
            fail(f"{papers_path}: where: of '{p['key']}' should be a place or a list of places, like [Brazil, Mexico]")
        p["where"] = list(dict.fromkeys(plain(x) for x in (w if isinstance(w, list) else [w]) if plain(x)))
        # start: where a paper starts on the partition map, [across, down] from 0 to 1 (optional)
        st = p.get("start")
        if st is not None and not (isinstance(st, list) and len(st) == 2 and all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in st)):
            fail(f"{papers_path}: start: of '{p['key']}' should be two numbers between 0 and 1, like [0.4, 0.38]")
    return pdoc, tdoc, papers, themes, layout


def places(papers, tdoc, themes_path="themes.yaml"):
    """The Where buttons. themes.yaml, where: all gives a button for every place named in papers.yaml (the
    place with most papers first); a list gives those places, in that order. Without where:, no buttons."""
    want = tdoc.get("where")
    if want in (None, False, "", [], "off", "none"):
        return []
    n = Counter(w for p in papers for w in p["where"])
    if not n:
        fail(f"{themes_path}: where: is set, but no paper in papers.yaml has where: (like where: [Brazil, Mexico])")
    if want is True or str(want).strip().lower() in ("all", "on", "yes"):
        return sorted(n, key=lambda w: (-n[w], w))
    if not isinstance(want, list):
        fail(f"{themes_path}: where: should be all or a list of places, like [Brazil, Mexico], not {want!r}")
    want = [plain(w) for w in want]
    unknown = [w for w in want if w not in n]
    if unknown:
        fail(f"{themes_path}: where: lists {', '.join(unknown)}, but no paper in papers.yaml has that place. "
             f"Places in papers.yaml: {', '.join(sorted(n))}")
    return want


# --- links from shared words ----------------------------------------------------------------------

def tfidf(docs, ignore=()):
    """One sparse vector per text: words and two-word phrases (stop words dropped first), kept if two or
    more texts use them; weight (1 + log count) x smoothed idf, scaled to length one."""
    toks = []
    for d in docs:
        w = [x for x in TOKEN.findall(d.lower()) if x not in STOP and x not in ignore]
        toks.append(Counter(w + [a + " " + b for a, b in zip(w, w[1:])]))
    n = len(docs)
    df = Counter(t for c in toks for t in c)
    idf = {t: math.log((1 + n) / (1 + k)) + 1 for t, k in df.items() if k >= 2}
    vecs = []
    for c in toks:
        v = {t: (1 + math.log(k)) * idf[t] for t, k in c.items() if t in idf}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({t: x / norm for t, x in v.items()})
    return vecs


def read_links(papers, path):
    """The links of a links file (themes.yaml, links:): [paper, paper, why, strong], strong optional."""
    if not path.is_file():
        fail(f"themes.yaml, links: the file '{path.name}' is not there")
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    except yaml.YAMLError as e:
        fail(f"{path.name}: {e}")
    if not isinstance(doc, list):
        fail(f"{path.name}: should be a list, one line per link: - [paper, paper, what connects them]")
    idx, out = {p["key"]: i for i, p in enumerate(papers)}, {}
    for item in doc:
        if not isinstance(item, list) or not 3 <= len(item) <= 4 or not str(item[2] or "").strip():
            fail(f"{path.name}: a link is [paper, paper, what connects them] or [paper, paper, what connects them, strong], not {item!r}")
        for k in item[:2]:
            if k not in idx:
                fail(f"{path.name}: '{k}' is not in papers.yaml")
        a, b = sorted(idx[k] for k in item[:2])
        if a == b or (a, b) in out:
            fail(f"{path.name}: {item[0]} and {item[1]} are " + ("the same paper" if a == b else "linked twice"))
        if len(item) == 4 and item[3] != "strong":
            fail(f"{path.name}: the fourth item of a link can only be strong, not {item[3]!r}")
        out[(a, b)] = [a, b, STRONG if len(item) == 4 else ADDED, plain(item[2])]
    return [out[k] for k in sorted(out)]


def links(papers, tdoc, home=HERE):
    if tdoc.get("links"):
        for k in ("cut", "add", "ignore_words"):
            if tdoc.get(k):
                fail(f"themes.yaml: {k}: fixes links made from shared words; with links: {tdoc['links']}, edit that file instead")
        return read_links(papers, home / str(tdoc["links"]))
    docs = [f"{plain(p['title'])}. {plain(p['title'])}. {plain(p.get('summary'))} {plain(p.get('abstract'))}"
            for p in papers]
    V = tfidf(docs, {str(w).lower() for w in tdoc.get("ignore_words") or []})
    n = len(papers)
    S = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            a, b = (V[i], V[j]) if len(V[i]) < len(V[j]) else (V[j], V[i])
            S[i][j] = S[j][i] = sum(x * b[t] for t, x in a.items() if t in b)
    topic = {}
    for i in range(n):
        for j in sorted(range(n), key=lambda j: -S[i][j])[:TOPK]:
            if j != i and S[i][j] >= FLOOR:
                a, b = sorted((i, j))
                topic[(a, b)] = round(S[a][b], 3)
    idx = {p["key"]: i for i, p in enumerate(papers)}

    def pair(x, y, where):
        for k in (x, y):
            if k not in idx:
                fail(f"themes.yaml, {where}: '{k}' is not in papers.yaml")
        return tuple(sorted((idx[x], idx[y])))

    for item in tdoc.get("cut") or []:
        topic.pop(pair(item[0], item[1], "cut"), None)
    why = {}
    for item in tdoc.get("add") or []:
        pr = pair(item[0], item[1], "add")
        topic[pr] = max(topic.get(pr, 0), ADDED)
        why[pr] = str(item[2]) if len(item) > 2 else ""

    def shared(a, b):  # the words two linked papers share most, shown when you point at a link
        w = sorted(((x * V[b][t], t) for t, x in V[a].items() if t in V[b]), reverse=True)[:3]
        return ", ".join(t for _, t in w)

    return [[a, b, s, why.get((a, b)) or shared(a, b)] for (a, b), s in sorted(topic.items())]


# --- layout ---------------------------------------------------------------------------------------

def bubbles(papers, themes, E, W=1000, H=440, g=21, dot=8, pad=12, grow=0.56, tall=False):
    """Each theme a bubble whose area grows with its number of papers, its dots packed inside. The bubbles
    start on a ring in the order of themes.yaml (so list related themes next to each other), lean toward
    the themes they share links with, and never overlap. A dot linked to another theme sits on the side
    of its bubble that faces that theme. tall=True turns the ring on its side for narrow screens."""
    nt, th = len(themes), [p["theme"] for p in papers]
    cnt = [th.count(t) for t in range(nt)]
    rb = [g * grow * math.sqrt(c) + dot + pad for c in cnt]
    Wt = [[0] * nt for _ in range(nt)]
    for a, b, s, _ in E:
        if th[a] != th[b]:
            Wt[th[a]][th[b]] += 1
            Wt[th[b]][th[a]] += 1
    # starting places: a ring with a flat top (2 themes: side by side; 3: two above, one below; ...)
    ang = [math.radians(-90 - 180 / nt + 360 * t / nt) for t in range(nt)] if nt > 1 else [0.0]
    ring = 0 if nt == 1 else (2 * max(rb) + 70) / (2 * math.sin(math.pi / nt))
    if tall:  # the same ring, transposed: what was across is now down
        S0 = [[W / 2 + 0.8 * ring * math.sin(a), H / 2 + ring * math.cos(a)] for a in ang]
    else:
        S0 = [[W / 2 + ring * math.cos(a), H / 2 + 0.8 * ring * math.sin(a)] for a in ang]
    room = 34 if tall else 16  # tall: room between stacked bubbles for a name
    C = [c[:] for c in S0]
    for _ in range(1500):
        F = [[0.06 * (S0[a][0] - C[a][0]), 0.06 * (S0[a][1] - C[a][1])] for a in range(nt)]
        for a in range(nt):
            for b in range(nt):
                if a == b:
                    continue
                dx, dy = C[b][0] - C[a][0], C[b][1] - C[a][1]
                dist = math.hypot(dx, dy) or 1e-6
                F[a][0] += 0.0003 * Wt[a][b] * dx
                F[a][1] += 0.0003 * Wt[a][b] * dy
                over = rb[a] + rb[b] + room - dist
                if over > 0:
                    F[a][0] -= 0.5 * over * dx / dist
                    F[a][1] -= 0.5 * over * dy / dist
        for a in range(nt):
            C[a][0] += F[a][0]
            C[a][1] += F[a][1]
    if not tall:  # inside the box (the tall box is sized to fit afterwards)
        for a in range(nt):
            C[a][0] = min(max(C[a][0], rb[a] + 8), W - rb[a] - 8)
    # dots inside each bubble
    rng = random.Random(5)
    P = [[C[t][0] + rng.gauss(0, 6), C[t][1] + rng.gauss(0, 6)] for t in th]
    n = len(P)
    for _ in range(900):
        F = [[0.05 * (C[th[i]][0] - P[i][0]), 0.05 * (C[th[i]][1] - P[i][1])] for i in range(n)]
        for a, b, s, _ in E:
            if th[a] != th[b]:
                for x, y in ((a, b), (b, a)):
                    dx, dy = C[th[y]][0] - P[x][0], C[th[y]][1] - P[x][1]
                    d = math.hypot(dx, dy) or 1e-6
                    F[x][0] += 4 * s * dx / d
                    F[x][1] += 4 * s * dy / d
        for i in range(n):
            for j in range(i + 1, n):
                dx, dy = P[i][0] - P[j][0], P[i][1] - P[j][1]
                d = math.hypot(dx, dy) or 1e-6
                if d < g + 2:
                    f = 0.6 * (g + 2 - d) / d
                    F[i][0] += f * dx
                    F[i][1] += f * dy
                    F[j][0] -= f * dx
                    F[j][1] -= f * dy
        for i in range(n):
            P[i][0] += F[i][0]
            P[i][1] += F[i][1]
            t = th[i]
            dx, dy = P[i][0] - C[t][0], P[i][1] - C[t][1]
            r, lim = math.hypot(dx, dy), rb[t] - dot - pad * 0.6
            if r > lim:
                P[i] = [C[t][0] + dx / r * lim, C[t][1] + dy / r * lim]
    # then pull apart any dots still too close, keeping each inside its bubble
    for _ in range(400):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx, dy = P[i][0] - P[j][0], P[i][1] - P[j][1]
                d = math.hypot(dx, dy)
                if d < g - 0.5:
                    if d < 1e-6:
                        dx, dy, d = 1.0, 0.0, 1.0
                    f = (g - d) / d / 2
                    P[i][0] += f * dx; P[i][1] += f * dy
                    P[j][0] -= f * dx; P[j][1] -= f * dy
                    moved = True
        for i in range(n):
            t = th[i]
            dx, dy = P[i][0] - C[t][0], P[i][1] - C[t][1]
            r, lim = math.hypot(dx, dy), rb[t] - dot - pad * 0.6
            if r > lim:
                P[i] = [C[t][0] + dx / r * lim, C[t][1] + dy / r * lim]
        if not moved:
            break
    # theme names
    labels = []
    for t in range(nt):
        size = round(min(16.5, 12.5 + 0.36 * cnt[t]), 1)
        name = themes[t]["name"]
        if len(name) > (16 if tall else 22):  # two lines, split at the space nearest the middle
            cut = min((i for i, ch in enumerate(name) if ch == " "), key=lambda i: abs(i - len(name) / 2), default=None)
            lines = [name[:cut], name[cut + 1:]] if cut else [name]
        else:
            lines = [name]
        lh, w = size * 1.15, max(len(s) for s in lines) * size * 0.56
        if not tall and nt > 2 and abs(math.cos(ang[t])) > 0.9:  # a bubble at the side of the ring: its name outside it
            right = math.cos(ang[t]) > 0
            x = C[t][0] + (rb[t] + 10 if right else -rb[t] - 10)
            y = C[t][1] - (len(lines) - 1) * lh / 2 + size * 0.35
            labels.append(dict(x=round(x, 1), y=round(y, 1), size=size, lines=lines, w=round(w), anchor="start" if right else "end"))
            continue
        # wide: above a bubble in the top half of the ring, below one in the bottom half; tall: the same
        # on the turned ring, so a lower bubble's name sits under it, clear of the link that comes from above
        up = (nt == 1 or math.cos(ang[t]) < 1e-9) if tall else math.sin(ang[t]) < 1e-9
        y = C[t][1] - rb[t] - 8 - (len(lines) - 1) * lh if up else C[t][1] + rb[t] + size + 2
        x, anchor = C[t][0], "middle"
        if tall and nt > 2 and abs(math.sin(ang[t])) > 0.9:  # a bubble at the side: its name leans outward,
            right = math.sin(ang[t]) > 0                      # on two lines if it is wider than the bubble
            x, anchor = (C[t][0] + rb[t] - 4, "end") if right else (C[t][0] - rb[t] + 4, "start")
            if w > 1.6 * rb[t] and " " in name:
                per, wrapped, line = max(8, int(1.6 * rb[t] / (size * 0.56))), [], ""
                for word in name.split():
                    if line and len(line) + 1 + len(word) > per:
                        wrapped.append(line)
                        line = word
                    else:
                        line = (line + " " + word).strip()
                wrapped.append(line)
                if up:  # the last line stays just above the bubble
                    y -= (len(wrapped) - len(lines)) * lh
                lines = wrapped
                w = max(len(s) for s in lines) * size * 0.56
        lb = dict(x=round(x, 1), y=round(y, 1), size=size, lines=lines, w=round(w), anchor=anchor)
        # a name that would sit on another bubble moves away from its own bubble until it is clear
        def hits(lb):
            x0 = lb["x"] - lb["w"] / 2 if lb["anchor"] == "middle" else lb["x"] if lb["anchor"] == "start" else lb["x"] - lb["w"]
            y0, y1 = lb["y"] - lb["size"], lb["y"] + (len(lb["lines"]) - 1) * lh + 3
            return any(math.hypot(min(max(C[j][0], x0), x0 + lb["w"]) - C[j][0], min(max(C[j][1], y0), y1) - C[j][1]) < rb[j] + 2
                       for j in range(nt) if j != t)
        for _ in range(30):
            if not hits(lb):
                break
            lb["y"] = round(lb["y"] + (-2 if up else 2), 1)
        labels.append(lb)
    # trim the box to what is drawn
    top = min(min(l["y"] - l["size"] for l in labels), min(C[t][1] - rb[t] for t in range(nt))) - 8
    bottom = max(max(l["y"] + (len(l["lines"]) - 1) * l["size"] * 1.15 for l in labels),
                 max(C[t][1] + rb[t] for t in range(nt))) + 10
    for p in P:
        p[1] -= top
    for l in labels:
        l["y"] = round(l["y"] - top, 1)
    halos = [dict(x=round(C[t][0], 1), y=round(C[t][1] - top, 1), r=round(rb[t], 1)) for t in range(nt)]
    return [[round(x, 1), round(y, 1)] for x, y in P], labels, halos, int(round(bottom - top))


def venn(papers, themes, g=26, dot=8, tall=False):
    """layout: overlap. Each theme a circle (sized by its number of papers) and the circles overlap, so a
    paper listed in two or three themes sits where their circles meet. Two themes side by side (tall:
    one above the other); three in a triangle, two above and one below. The circles are made as small as
    they can be while every region still holds its papers."""
    nt = len(themes)
    sets = [tuple(p["themes"]) for p in papers]
    need = Counter(sets)
    members = [sum(t in st for st in sets) for t in range(nt)]
    scale = [max(0.62, math.sqrt(m / max(members))) for m in members]
    edge = dot + 4  # a dot keeps this far from every circle's edge
    step_y = g * math.sqrt(3) / 2

    def centers(r, k):
        R = [r * f for f in scale]
        if nt == 1:
            return [(0.0, 0.0)], R
        if nt == 2:
            d = k * (R[0] + R[1]) / 2
            return ([(0.0, -d / 2), (0.0, d / 2)] if tall else [(-d / 2, 0.0), (d / 2, 0.0)]), R
        d01, d02, d12 = (k * (R[a] + R[b]) / 2 for a, b in ((0, 1), (0, 2), (1, 2)))
        x = (d02 ** 2 - d12 ** 2 + d01 ** 2) / (2 * d01)
        return [(0.0, 0.0), (d01, 0.0), (x, math.sqrt(max(d02 ** 2 - x ** 2, 0.0)))], R

    def slots(C, R):  # points of a honeycomb grid, by the set of circles they sit in, clear of every edge
        x0, x1 = min(c[0] - r for c, r in zip(C, R)), max(c[0] + r for c, r in zip(C, R))
        y0, y1 = min(c[1] - r for c, r in zip(C, R)), max(c[1] + r for c, r in zip(C, R))
        out, row, y = {}, 0, y0
        while y <= y1:
            x = x0 + (g / 2 if row % 2 else 0)
            while x <= x1:
                d = [math.hypot(x - c[0], y - c[1]) for c in C]
                if all(abs(d[t] - R[t]) >= edge for t in range(nt)):
                    st = tuple(t for t in range(nt) if d[t] < R[t])
                    if st:
                        out.setdefault(st, []).append((x, y))
                x += g
            y += step_y
            row += 1
        return out

    def fits(r, k):
        C, R = centers(r, k)
        S = slots(C, R)
        room = min(len(S.get(st, [])) / (math.ceil(1.5 * n) + 1) for st, n in need.items())  # with room to spare
        return room, C, R, S

    best = None
    for r in range(30, 2000, 3):
        tries = [fits(r, k) for k in ((1.0,) if nt == 1 else (1.0, 1.1, 1.2, 1.3, 1.4, 1.5))]
        ok = [f for f in tries if f[0] >= 1]
        if ok:
            best = max(ok, key=lambda f: f[0])
            break
    if best is None:
        fail("layout: overlap could not fit the papers; use layout: bubbles")
    _, C, R, S = best
    # each region's papers on the grid points nearest the middle of the region, newest first
    rng = random.Random(5)
    P = [None] * len(papers)
    region = {}

    def inside(i, x, y):  # still in its own region, clear of every edge
        d = [math.hypot(x - c[0], y - c[1]) for c in C]
        return all((d[t] <= R[t] - edge + 2) if t in region[i] else (d[t] >= R[t] + edge - 2) for t in range(nt))

    for st in need:
        pts = S[st]
        mx, my = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
        pts = sorted(pts, key=lambda q: (q[0] - mx) ** 2 + (q[1] - my) ** 2)
        idx = sorted((i for i in range(len(papers)) if sets[i] == st), key=lambda i: (-papers[i]["ynum"], papers[i]["key"]))
        for i, q in zip(idx, pts):  # a small shake, so the dots do not sit on a rigid grid
            region[i] = st
            x, y = q[0] + rng.gauss(0, 2.5), q[1] + rng.gauss(0, 2.5)
            P[i] = [x, y] if inside(i, x, y) else [q[0], q[1]]

    for _ in range(200):  # the small shake above may bring two dots too close: pull them apart
        moved = False
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                dx, dy = P[i][0] - P[j][0], P[i][1] - P[j][1]
                d = math.hypot(dx, dy) or 1e-6
                if d < g - 0.5:
                    f = (g - d) / d / 2
                    for a, sg in ((i, 1), (j, -1)):
                        nx, ny = P[a][0] + sg * f * dx, P[a][1] + sg * f * dy
                        if inside(a, nx, ny):
                            P[a] = [nx, ny]
                    moved = True
        if not moved:
            break
    # theme names. Wide: outside each circle, on the side away from the others. Tall: above the circles
    # of the top row, below the one at the bottom, wrapped to fit
    ox, oy = sum(c[0] for c in C) / nt, sum(c[1] for c in C) / nt
    tops = [t for t in range(nt) if nt == 1 or C[t][1] < oy - 1]
    labels = []
    for t in range(nt):
        size = round(min(16.5 if not tall else 14.5, 12.5 + 0.36 * members[t]), 1)
        name, lh = themes[t]["name"], size * 1.15
        ux, uy = (0.0, -1.0) if nt == 1 else (C[t][0] - ox, C[t][1] - oy)
        n = math.hypot(ux, uy) or 1
        ux, uy = ux / n, uy / n
        if tall or abs(ux) <= 0.35:
            if tall and nt == 3 and t in tops:
                wmax = max(70, abs(C[tops[0]][0] - C[tops[-1]][0]) - 14)
            else:
                wmax = max(90, 2 * R[t])
            per, lines, line = max(6, int(wmax / (size * 0.56))), [], ""
            for word in name.split():
                if line and len(line) + 1 + len(word) > per:
                    lines.append(line)
                    line = word
                else:
                    line = (line + " " + word).strip()
            lines.append(line)
            if t in tops:  # the top row's names share one line, clear of every circle
                y = min(C[a][1] - R[a] for a in tops) - 8 - (len(lines) - 1) * lh
            else:
                y = C[t][1] + R[t] + size + 2
            x, anchor = C[t][0], "middle"
        else:
            if len(name) > 22:
                cut = min((i for i, ch in enumerate(name) if ch == " "), key=lambda i: abs(i - len(name) / 2), default=None)
                lines = [name[:cut], name[cut + 1:]] if cut else [name]
            else:
                lines = [name]
            px, py = C[t][0] + ux * (R[t] + 10), C[t][1] + uy * (R[t] + 10)
            x, anchor = px, "start" if ux > 0 else "end"
            if uy < -0.2:
                y = py - (len(lines) - 1) * lh
            elif uy > 0.2:
                y = py + size * 0.8
            else:
                y = py - (len(lines) - 1) * lh / 2 + size * 0.35
        w = max(len(s) for s in lines) * size * 0.56
        labels.append(dict(x=round(x, 1), y=round(y, 1), size=size, lines=lines, w=round(w), anchor=anchor))
    top = min(min(l["y"] - l["size"] for l in labels), min(C[t][1] - R[t] for t in range(nt))) - 8
    bottom = max(max(l["y"] + (len(l["lines"]) - 1) * l["size"] * 1.15 for l in labels),
                 max(C[t][1] + R[t] for t in range(nt))) + 10
    for q in P:
        q[1] -= top
    for l in labels:
        l["y"] = round(l["y"] - top, 1)
    halos = [dict(x=round(C[t][0], 1), y=round(C[t][1] - top, 1), r=round(R[t], 1)) for t in range(nt)]
    return [[round(x, 1), round(y, 1)] for x, y in P], labels, halos, int(round(bottom - top))


def tag(p, most=24):
    """The few words shown beside a paper's dot with layout: network: label: from papers.yaml, or else
    the handle or title, cut at a word."""
    s = plain(p.get("label"))
    if s:
        return s
    s = plain(p.get("handle")) or re.split(r"[:?]", plain(p["title"]))[0].strip()
    if len(s) <= most:
        return s
    cut = s.rfind(" ", 0, most)
    return s[:cut if cut > 8 else most].rstrip(" ,;-") + "…"


def columns(themes, themes_path="themes.yaml"):
    """layout: partition. The themes in columns of two, one above the other, in the order of themes.yaml.
    Themes that share a strand: (optional, a name over a group of themes) take columns of their own."""
    named = [plain(t.get("strand")) for t in themes]
    if not any(named):
        return [list(range(i, min(i + 2, len(themes)))) for i in range(0, len(themes), 2)], []
    if not all(named):
        fail(f"{themes_path}: give every theme a strand:, or none. Without one: "
             f"{', '.join(t['name'] for t, s in zip(themes, named) if not s)}")
    cols, strands = [], []
    for s in dict.fromkeys(named):
        ks = [k for k, x in enumerate(named) if x == s]
        first = len(cols)
        cols += [ks[i:i + 2] for i in range(0, len(ks), 2)]
        strands.append(dict(name=s, cols=list(range(first, len(cols)))))
    return cols, strands


def sketch(p, home):
    """The drawing named by sketch: in papers.yaml, as SVG markup to put in the page. It takes the color of
    the words around it, so it should be drawn in currentColor."""
    name = str(p.get("sketch") or "").strip()
    if not name:
        return ""
    src = (home / name).resolve()
    if home not in src.parents:
        fail(f"papers.yaml: the sketch for '{p['key']}' must be inside this folder, like sketches/{p['key']}.svg: {name}")
    if not src.is_file():
        fail(f"papers.yaml: sketch for '{p['key']}' not found: {name}")
    try:
        root = ET.fromstring(src.read_text(encoding="utf-8"))
    except (ET.ParseError, UnicodeDecodeError) as e:
        fail(f"{name}: not a valid SVG file ({e})")
    bare = lambda s: s.split("}")[-1]
    if bare(root.tag) != "svg" or not re.fullmatch(r"\s*-?[\d.]+([\s,]+-?[\d.]+){3}\s*", root.get("viewBox") or ""):
        fail(f"{name}: a sketch should be an SVG file with a viewBox, like viewBox=\"0 0 100 72\"")
    def write(e):  # shapes only: anything that could run, load or restyle the page is refused
        tag = bare(e.tag)
        if tag not in SHAPES:
            fail(f"{name}: a sketch can use only {', '.join(sorted(SHAPES))}, not <{tag}>")
        at = "".join(f' {bare(k)}="{esc(v)}"' for k, v in e.attrib.items() if not (e is root and bare(k) in ("width", "height")))
        if re.search(r'\son|href|url\(|javascript:', at, re.I):
            fail(f"{name}: a sketch cannot use links, url() or on... attributes")
        return f"<{tag}{at}>" + (esc(e.text) if tag == "text" and e.text else "") + "".join(write(c) for c in e if isinstance(c.tag, str)) + f"</{tag}>"
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    return write(root).replace("<svg", '<svg aria-hidden="true"', 1)


def cell_name(p):
    """The words in a paper's cell: label:, or else the handle, or the title up to a colon or question mark."""
    return plain(p.get("label")) or plain(p.get("handle")) or re.split(r"[:?]", plain(p["title"]))[0].strip()


def cell_venue(p):
    """The line under them: short_venue:, or else the year, or the paper's status."""
    return plain(p.get("short_venue")) or ("R&R" if p["revise"] else "working paper" if p["working"] else p["ylabel"])


def network(papers, themes, dot=8, tall=False):
    """layout: network. Each theme a hub with its name inside, each paper on a line from its hub with a few
    words under its dot (tag()). A paper also listed under also: of another theme sits between the two
    hubs. Up to three hubs sit on a ring in the order of themes.yaml, more in two rows (tall: down the page,
    left and right in turn);
    a hub's own papers fan out around it, and dots with their words are then pushed apart until none
    covers another or a hub. Returns positions, hub names, hubs, the words' extents, and the height."""
    nt, n = len(themes), len(papers)
    hs = [[p["theme"]] + [t for t in p["themes"] if t != p["theme"]] for p in papers]
    # hub names, wrapped; all hubs the same size, big enough for the longest name
    size = 12.5 if not tall else 11.5
    lh = size * 1.15
    names = []
    for th in themes:
        lines, line = [], ""
        for word in th["name"].split():
            if line and len(line) + 1 + len(word) > 11:
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        names.append(lines + [line])
    hub = max(34.0, max(math.hypot(max(len(s) for s in ls) * size * 0.56 / 2, len(ls) * lh / 2) for ls in names) + 6)
    ts = 11.5                       # size of the words under a dot
    half = [max(dot, len(tag(p)) * ts * 0.54 / 2) + 5 for p in papers]
    up, down = dot + 3, dot + 17   # a dot's box: room above it, and below it for the words
    alone = [[i for i in range(n) if hs[i] == [t]] for t in range(nt)]
    most = max(len(a) for a in alone) if nt else 0
    arm = (40 if not tall else 34) + 4 * max(0, most - 5)
    reach = hub + arm + down + 12   # how far a hub's own papers reach
    def place(k):  # the whole picture with the hubs k times as far apart
        W = 1000.0 if not tall else 400.0
        if tall:
            C = [[W / 2 + (0 if nt == 1 else (-1 if t % 2 == 0 else 1) * 0.12 * W), t * (1.55 * reach * k)] for t in range(nt)]
        elif nt == 1:
            C = [[W / 2, 0.0]]
        elif nt <= 3:
            ang = [math.radians(-90 - 180 / nt + 360 * t / nt) for t in range(nt)]
            ring = k * (2 * reach + 40) / (2 * math.sin(math.pi / nt))
            C = [[W / 2 + 1.35 * ring * math.cos(a), 0.85 * ring * math.sin(a)] for a in ang]
        else:  # four or more: two rows, the lower one shifted half a step when it is shorter
            first, step = -(-nt // 2), k * (2 * reach + 40)
            W = max(W, first * step + 200)
            C = [[W / 2 + (t - (first - 1) / 2) * step, 0.0] for t in range(first)] + \
                [[W / 2 + (t - (nt - first - 1) / 2) * step, 0.9 * step] for t in range(nt - first)]
        mid = [sum(c[0] for c in C) / nt, sum(c[1] for c in C) / nt]
        home = [None] * n
        for t in range(nt):  # a hub's own papers fan out on the side that faces away from the other hubs
            out = math.atan2(C[t][1] - mid[1], C[t][0] - mid[0]) if math.hypot(C[t][0] - mid[0], C[t][1] - mid[1]) > 1 else -math.pi / 2
            own = len(alone[t])
            gap = min(0.95, 2 * math.pi / max(own, 1))
            for m, i in enumerate(alone[t]):
                a = out + (m - (own - 1) / 2) * gap
                home[i] = [C[t][0] + (hub + arm) * math.cos(a), C[t][1] + (hub + arm) * math.sin(a)]
        for i in range(n):  # a paper in two or more themes sits between their hubs, a little nearer its home theme
            if len(hs[i]) > 1:
                rest = 0.48 / (len(hs[i]) - 1)
                home[i] = [sum(C[t][d] * (rest if m else 0.52) for m, t in enumerate(hs[i])) for d in (0, 1)]
        # a fixed small shift to start from, so the picture is the same on every build
        P = [[home[i][0] + (i % 3 - 1) * 6, home[i][1] + (i % 5 - 2) * 6] for i in range(n)]
        for step in range(2500):  # 700 steps with a pull toward home, then until nothing overlaps
            pull = 0.04 if step < 700 else 0.0
            clear = True
            for i in range(n):
                P[i][0] += (home[i][0] - P[i][0]) * pull
                P[i][1] += (home[i][1] - P[i][1]) * pull
            for i in range(n):  # keep the boxes (dot and words) apart
                for j in range(i + 1, n):
                    ox = half[i] + half[j] - abs(P[i][0] - P[j][0])
                    oy = up + down + 4 - abs(P[i][1] - P[j][1])
                    if ox <= 0 or oy <= 0:
                        continue
                    clear = clear and min(ox, oy) < 0.5
                    if oy < ox or tall:  # tall: the box has no room sideways, so always up and down
                        s = (1 if P[i][1] <= P[j][1] else -1) * oy / 2
                        P[i][1] -= s
                        P[j][1] += s
                    else:
                        s = (1 if P[i][0] < P[j][0] else -1) * ox / 2
                        P[i][0] -= s
                        P[j][0] += s
            for i in range(n):  # and outside every hub
                for hx, hy in C:
                    px = min(max(hx, P[i][0] - half[i]), P[i][0] + half[i])
                    py = min(max(hy, P[i][1] - up), P[i][1] + down)
                    dx, dy = px - hx, py - hy
                    d, least = math.hypot(dx, dy), hub + 10
                    if d >= least:
                        continue
                    if d < 0.01:
                        dx, dy = (P[i][0] - hx) or 1.0, P[i][1] - hy
                    ln = math.hypot(dx, dy) or 1.0
                    P[i][0] += dx / ln * (least - d) * 0.6
                    P[i][1] += dy / ln * (least - d) * 0.6
                P[i][0] = min(max(P[i][0], half[i] + 4), W - half[i] - 4)
            if step >= 900 and clear:
                break
        return P, C, W, clear

    # hubs further apart until no two names overlap
    for k in (1.0, 1.15, 1.3, 1.5, 1.75, 2.0, 2.5):
        P, C, W, clear = place(k)
        if clear:
            break
    top = min(min(c[1] - hub for c in C), min(q[1] - up for q in P)) - 10
    bottom = max(max(c[1] + hub for c in C), max(q[1] + down for q in P)) + 10
    labels = [dict(x=round(C[t][0], 1), y=round(C[t][1] - top - (len(names[t]) - 1) * lh / 2 + size * 0.35, 1), size=size,
                   lines=names[t], w=round(max(len(s) for s in names[t]) * size * 0.56), anchor="middle", inside=1)
              for t in range(nt)]
    halos = [dict(x=round(C[t][0], 1), y=round(C[t][1] - top, 1), r=round(hub, 1)) for t in range(nt)]
    extent = [(P[i][0] - half[i], P[i][0] + half[i]) for i in range(n)]
    return [[round(x, 1), round(y - top, 1)] for x, y in P], labels, halos, extent, int(round(bottom - top))


def entries(papers):
    """The timeline's dots: each paper in its year; and for a published paper with posted:, a slot in the
    year it first came out (shown only while you point at the paper). Slot ids are len(papers) + i.
    Each entry: theme, year, id, slot or not, key."""
    n = len(papers)
    return ([(p["theme"], p["ynum"], i, 0, p["key"]) for i, p in enumerate(papers)] +
            [(p["theme"], p["posted"], n + i, 1, p["key"]) for i, p in enumerate(papers) if p["posted"]])


def split(out, papers):
    n = len(papers)
    return [out[i] for i in range(n)], [[i] + out[n + i] for i in range(n) if n + i in out]


def timeline(papers, themes, W, H, step=19, right=40):
    """A lane per theme (its name in the left margin), a column per year; papers of the same theme and
    year sit in a small grid."""
    left = 46 + 7 * max(len(t["name"]) for t in themes)
    top = 8
    ent = entries(papers)
    y0, y1 = min(e[1] for e in ent), max(e[1] for e in ent)
    span = max(y1 - y0, 1)
    cells, out = {}, {}
    for t, yr, i, _, _ in sorted(ent, key=lambda e: (e[3], e[4])):
        cells.setdefault((t, yr), []).append(i)
    # as many columns per year as fit between years (at most 3), then as many rows as needed;
    # lanes grow to hold the tallest cell
    colw = (W - left - right) / span if y1 > y0 else W
    fit = max(1, min(3, int((colw - 4) // step)))
    shape = {c: (min(len(idx), fit), -(-len(idx) // min(len(idx), fit))) for c, idx in cells.items()}
    lane = max((H - top - 50) / len(themes), max(r for _, r in shape.values()) * step + 14)
    for (t, yr), idx in cells.items():
        cx = left + (yr - y0) / span * (W - left - right) if y1 > y0 else (left + W - right) / 2
        cy = top + (t + 0.5) * lane + 8
        cols, rows = shape[(t, yr)]
        for m, i in enumerate(idx):
            r, c = divmod(m, cols)
            out[i] = [round(cx + (c - (cols - 1) / 2) * step, 1), round(cy + (r - (rows - 1) / 2) * step, 1)]
    return split(out, papers) + (dict(left=left, right=right, top=top, lane=round(lane, 1), y0=y0, y1=y1),
                                 int(top + len(themes) * lane + 50))


def timeline_tall(papers, themes, W, step=19):
    """The timeline turned on its side for narrow screens: a column per theme (its name on top), a row
    per year (years down the left side); papers of the same theme and year sit side by side, and a year
    with more papers gets a taller row."""
    left, right = 44, 6
    nt = len(themes)
    colw = (W - left - right) / nt
    # column heads: when the longest word does not fit one column at a readable size, every other head
    # drops a level (staggered), so each head may spread over two columns
    longest = max(len(w) for t in themes for w in t["name"].split())
    stagger = nt > 1 and (colw - 6) / (0.6 * longest) < 10
    span = 2 * colw - 10 if stagger else colw - 6
    fs = round(min(12.5, max(8.5, span / (0.6 * longest))), 1)
    per = max(4, int(span // (fs * 0.55)))
    names = []
    for t in themes:
        lines, line = [], ""
        for word in t["name"].split():
            if line and len(line) + 1 + len(word) > per:
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        names.append(lines + [line])
    lh = round(fs * 1.2)
    high = max(len(names[i]) for i in range(0, nt, 2))
    off = [0 if i % 2 == 0 or not stagger else high * lh + 4 for i in range(nt)]
    top = 16 + max(off[i] + (len(names[i]) - 1) * lh for i in range(nt)) + 18
    ent = entries(papers)
    y0, y1 = min(e[1] for e in ent), max(e[1] for e in ent)
    cells, out = {}, {}
    for t, yr, i, _, _ in sorted(ent, key=lambda e: (e[3], e[4])):
        cells.setdefault((t, yr), []).append(i)
    fit = max(1, int((colw - 8) // step))
    ys, y = {}, top
    for yr in range(y0, y1 + 1):
        rows = max([-(-len(idx) // fit) for (t, yy), idx in cells.items() if yy == yr] or [0])
        h = max(26, rows * step + 8)
        ys[yr] = y + h / 2
        y += h
    for (t, yr), idx in cells.items():
        cx, cy = left + (t + 0.5) * colw, ys[yr]
        cols = min(len(idx), fit)
        nr = -(-len(idx) // cols)
        for m, i in enumerate(idx):
            r, c = divmod(m, cols)
            out[i] = [round(cx + (c - (cols - 1) / 2) * step, 1), round(cy + (r - (nr - 1) / 2) * step, 1)]
    axis = dict(tall=True, left=left, top=top, colw=round(colw, 1), y0=y0, y1=y1, names=names, fs=fs, off=off,
                years=[[yr, round(ys[yr], 1)] for yr in range(y0, y1 + 1)])
    return split(out, papers) + (axis, int(y + 10))


def fit_width(pos, labels, halos, lo, hi, need=0, more=()):
    """Center what is drawn in a box just wide enough for it (between lo and hi, and at least need).
    more: other things drawn, as (left, right) pairs."""
    ext = list(more) + [(l["x"] - l["w"] / 2, l["x"] + l["w"] / 2) if l["anchor"] == "middle" else
           (l["x"], l["x"] + l["w"]) if l["anchor"] == "start" else (l["x"] - l["w"], l["x"]) for l in labels]
    x0 = min(min(h["x"] - h["r"] for h in halos), min(e[0] for e in ext)) - 6
    x1 = max(max(h["x"] + h["r"] for h in halos), max(e[1] for e in ext)) + 6
    W = int(min(hi, max(lo, x1 - x0 + (80 if lo >= 600 else 16), need)))
    dx = W / 2 - (x0 + x1) / 2
    for o in labels + halos:
        o["x"] = round(o["x"] + dx, 1)
    return W, [[round(x + dx, 1), y] for x, y in pos]


# --- output ---------------------------------------------------------------------------------------

def trim(s, words=70):
    w = plain(s).split()
    return " ".join(w) if len(w) <= words else " ".join(w[:words]).rstrip(",;:.") + " …"


def build(papers_path, themes_path, out_dir, extra=None):
    """Build one map: out_dir/research-map.js and out_dir/index.html."""
    pdoc, tdoc, papers, themes, layout = load(papers_path, themes_path, extra)
    E = links(papers, tdoc, Path(papers_path).resolve().parent)
    where = places(papers, tdoc, Path(themes_path).name)
    overlap, net, part = layout == "overlap", layout == "network", layout == "partition"

    def draw(tall=False, beside=False):  # the map: positions, theme names, circles, height, other extents
        if net:
            pos, labels, halos, more, H = network(papers, themes, tall=tall)
            return pos, labels, halos, H, more
        if overlap:
            return venn(papers, themes, tall=tall or beside) + ((),)
        return (bubbles(papers, themes, E, W=440, H=900, tall=True) if tall else bubbles(papers, themes, E, W=1000)) + ((),)

    # wide screens: fit the box to what is drawn, but leave the timeline room for every year
    pos, labels, halos, H, more = draw()
    ys = [e[1] for e in entries(papers)]
    need = 46 + 7 * max(len(t["name"]) for t in themes) + 40 + 46 * (max(ys) - min(ys) + 1)
    W, pos = fit_width(pos, labels, halos, 600, 1600, need, more)
    H = max(H, 70 * len(themes) + 60)
    tpos, ghost, axis, Ht = timeline(papers, themes, W, H)
    H = max(H, Ht)
    wide = dict(W=W, H=H, Ht=H, map=pos, time=tpos, ghost=ghost, labels=labels, halos=halos, axis=axis)
    # narrow screens: the same map turned on its side
    pos, labels, halos, H, more = draw(tall=True)
    W, pos = fit_width(pos, labels, halos, 320, 2000 if overlap else 720, more=more)
    tpos, ghost, axis, Ht = timeline_tall(papers, themes, W)
    tall = dict(W=W, H=H, Ht=Ht, map=pos, time=tpos, ghost=ghost, labels=labels, halos=halos, axis=axis)
    layouts = dict(wide=wide, tall=tall)
    # timeline: beside puts the map and a compact timeline side by side on a wide screen
    if part:  # the browser lays out the cells; from here it needs only the timeline
        layouts = {m: {k: v for k, v in L.items() if k not in ("map", "labels", "halos")} for m, L in layouts.items()}
        tpos, ghost, axis, Ht = timeline(papers, themes, wide["W"], 70 * len(themes) + 60)
        layouts["wide"].update(H=Ht, Ht=Ht, time=tpos, ghost=ghost, axis=axis)
        layouts["tall"]["H"] = layouts["tall"]["Ht"]
        data_part = dict(zip(("columns", "strands"), columns(themes, Path(themes_path).name)))
    view = str(tdoc.get("timeline") or "switch").strip().lower()
    if view not in ("switch", "beside"):
        fail(f"themes.yaml: timeline should be switch or beside, not {tdoc.get('timeline')!r}")
    if view == "beside" and part:
        fail("themes.yaml: timeline: beside does not work with layout: partition yet; use timeline: switch")
    if view == "beside":
        # overlapping circles: names above and below the circles (as on a phone), which takes less width
        pos, labels, halos, H, more = draw(beside=True)
        W, pos = fit_width(pos, labels, halos, 280, 1600 if net else 1200, more=more)
        Wt = 46 + 7 * max(len(t["name"]) for t in themes) + 14 + 30 * (max(ys) - min(ys) + 1)
        tpos, ghost, axis, Ht = timeline(papers, themes, Wt, min(H, 70 * len(themes) + 58), right=14)
        layouts["beside"] = dict(map=dict(W=W, H=H, map=pos, labels=labels, halos=halos),
                                 time=dict(W=Wt, H=Ht, time=tpos, ghost=ghost, axis=axis))

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    images, home = [], Path(papers_path).resolve().parent
    for p in papers:
        img = str(p.get("image") or "").strip()
        p["image"] = img
        if not img or re.match(r"https?://", img):  # a web address is used as it is
            continue
        src = (home / img).resolve()
        if home not in src.parents:
            fail(f"papers.yaml: the image for '{p['key']}' must be inside this folder (e.g. images/{p['key']}.png), "
                 f"or a web address: {img}")
        if not src.is_file():
            fail(f"papers.yaml: image for '{p['key']}' not found: {img}")
        rel = src.relative_to(home).as_posix()
        p["image"] = rel
        images.append((src, rel))
    zoom = part and str(tdoc.get("open") or "").strip().lower() == "themes"
    for p in papers:  # sketches show where one theme is open, so they go in only then
        p["art"] = sketch(p, home) if zoom else ""
    data = dict(
        owner=pdoc.get("name") or "", style=layout, layouts=layouts,
        themes=[dict(id=slug(t["name"]), name=t["name"], color=t.get("color") or COLORS[k % len(COLORS)])
                for k, t in enumerate(themes)],
        papers=[dict(
            t=plain(p["title"]), h=plain(p.get("handle")), a=[str(x) for x in p.get("authors") or []],
            v=plain(p.get("venue")), y=p["ylabel"], w=p["working"],
            u=str(p.get("url") or "").strip(), s=plain(p.get("summary")), ab=trim(p.get("abstract")), f=p.get("image") or "",
            th=p["theme"], **({"ts": p["themes"]} if len(p["themes"]) > 1 else {}),
            **({"ps": p["posted"]} if p["posted"] else {}), **({"n": tag(p)} if net else {}),
            **({"n": cell_name(p), "sv": cell_venue(p)} if part else {}), **({"rr": True} if part and p["revise"] else {}),
            **({"sk": p["art"]} if p["art"] else {}),
            **({"st": p["start"]} if part and p.get("start") else {}),
            **({"wh": p["where"]} if where and p["where"] else {})) for i, p in enumerate(papers)],
        links=E, **({"why": 1} if tdoc.get("links") else {}), **({"where": where} if where else {}), **(data_part if part else {}), **({"open": "themes"} if zoom else {}),
    )
    css = (HERE / "src" / "map.css").read_text(encoding="utf-8")
    js = (HERE / "src" / "map.js").read_text(encoding="utf-8")
    # the code of layout: partition goes in only when it is used
    js = js.replace("    /*PARTITION*/\n", (HERE / "src" / "partition.js").read_text(encoding="utf-8") + "\n" if part else "", 1)
    js = js.replace("/*DATA*/null", json.dumps(data, ensure_ascii=True, separators=(",", ":")), 1)
    js = js.replace('/*CSS*/""', json.dumps(css, ensure_ascii=True), 1)
    js = "// research-map " + VERSION + ", https://github.com/xuyiqing/research-map\n" + js
    (out / "research-map.js").write_text(js, encoding="utf-8")
    page = (HERE / "src" / "page.html").read_text(encoding="utf-8")
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    bold = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)  # **word** in the intro
    title = pdoc.get("title") or (f"{pdoc['name']}: research map" if pdoc.get("name") else "Research map")
    page = (page.replace("{{title}}", esc(title))
                .replace("{{intro}}", f"<p class=\"intro\">{bold(esc(pdoc['intro']))}</p>" if pdoc.get("intro") else ""))
    (out / "index.html").write_text(page, encoding="utf-8")
    for src, rel in images:
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.resolve() != src:
            shutil.copyfile(src, dst)
    cross = sum(papers[a]["theme"] != papers[b]["theme"] for a, b, _, _ in E)
    both = sum(len(p["themes"]) > 1 for p in papers)
    print(f"{len(papers)} papers, {len(themes)} theme{'s' * (len(themes) != 1)}"
          f"{f' ({both} in more than one)' if both else ''}, {len(E)} links ({cross} across themes) -> "
          f"{out / 'index.html'} and {out / 'research-map.js'}")


# the template's own demo: one page with a tab for each look, all from the same made-up papers. Fields:
# tab key, tab name, themes file, folder, note, whose map the look comes from (shown under the map), and
# settings added to the themes file
YX = '<a href="https://yiqingxu.org">Yiqing Xu</a>'
JL = '<a href="https://jonlib.com">Jonathan Libgober</a>'
SL = '<a href="https://shengqiaolin.com">Shengqiao Lin</a>'
TV = '<a href="https://venturatiago.com/research-map/">Tiago Ventura</a>'
DEMOS = [("bubbles", "Bubbles", "themes.yaml", "", "The default look, with links made by reading the papers "
          "(<code>links:</code> in themes.yaml): click a dot, and its card says what connects it to other papers.",
          f"Source: the map on {YX}'s homepage.",
          {"links": "examples/links.yaml", "cut": None, "add": None, "ignore_words": None}),
         ("overlap", "Overlapping circles, side by side", "examples/overlap-themes.yaml", "overlap",
          "<code>layout: overlap</code> in themes.yaml: a paper can sit in two themes. <code>timeline: beside</code>: "
          "the map and the timeline next to each other on a wide screen.",
          f"Source: {SL}'s version of the map.", {"timeline": "beside"}),
         ("network", "Hubs and spokes", "examples/network-themes.yaml", "network",
          "<code>layout: network</code> in themes.yaml: each theme a hub, each paper on a line from its hub, a few "
          "words beside it. Click a paper or a hub to see dotted lines to the other themes the paper speaks to. "
          "<code>where: all</code> adds the Where buttons.",
          f"Source: {TV}'s version of the map.", None),
         ("partition", "Partition", "examples/partition-themes.yaml", "partition",
          "<code>layout: partition</code> in themes.yaml: every paper is a cell with its name in it. Point at a cell "
          "to see only that paper and the ones it is linked to.",
          f"Source: {JL}'s map of his papers.", None),
         ("themes", "Partition, theme by theme", "examples/themes-first-themes.yaml", "themes",
          "<code>layout: partition</code> with <code>open: themes</code> in themes.yaml: the map starts from the "
          "themes, and a click opens one. <code>sketch:</code> in papers.yaml puts a small drawing of the idea "
          "above a paper's name.",
          f"Source: {JL}'s map, with a first view for many papers and the sketches added by {YX}.", None)]


def demo(out):
    """Build each look (its script in its own folder) and one index.html with a tab for each. The old
    addresses overlap/, beside/ and network/ forward to their tabs (beside/ to the overlap tab, which now
    shows both)."""
    for key, name, themes, sub, _, _, extra in DEMOS:
        build(HERE / "papers.yaml", HERE / themes, out / sub, extra)
        for old in ([sub, "beside"] if key == "overlap" else [sub] if sub else []):
            (out / old).mkdir(parents=True, exist_ok=True)
            (out / old / "index.html").write_text(
                f'<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=../#{key}">'
                f'<link rel="canonical" href="../#{key}"><a href="../#{key}">{name}</a>\n', encoding="utf-8")
    tabs = ('<div class="tabs" role="tablist">' + "".join(
        f'<button type="button" role="tab" id="tab-{k}" aria-controls="panel-{k}" data-tab="{k}">{n}</button>'
        for k, n, _, _, _, _, _ in DEMOS) + "</div>\n" + "".join(
        f'<div class="panel" role="tabpanel" id="panel-{k}" aria-labelledby="tab-{k}" hidden><p class="note">{note}</p>'
        f'<div data-research-map></div><p class="source">{src}</p></div>\n' for k, _, _, _, note, src, _ in DEMOS) + "".join(
        f'<script src="{sub + "/" if sub else ""}research-map.js"></script>\n' for _, _, _, sub, _, _, _ in DEMOS) + TABS_JS)
    page = (out / "index.html").read_text(encoding="utf-8")
    page = page.replace('<script src="research-map.js"></script>\n', tabs, 1).replace("</style>", TABS_CSS + "</style>", 1)
    (out / "index.html").write_text(page, encoding="utf-8")
    print(f"demo page with {len(DEMOS)} tabs -> {out / 'index.html'}")


TABS_CSS = """  .tabs { display: flex; flex-wrap: wrap; gap: 4px; border-bottom: 1px solid #d3dee3; margin: 0 0 4px; }
  .tabs button { font: inherit; font-size: 14px; color: #636d73; background: none; border: 0;
    border-bottom: 2px solid transparent; margin-bottom: -1px; padding: 6px 12px; cursor: pointer; }
  .tabs button[aria-selected="true"] { color: #0b4f6c; border-bottom-color: #0b4f6c; font-weight: 600; }
  .note { color: #636d73; font-size: 13.5px; margin: 6px 0 10px; }
  .note code { font-size: 12.5px; color: #3d4950; }
  .source { color: #636d73; font-size: 13px; margin: 10px 0 0; }
  .source a { color: #137595; }
  @media (max-width: 480px) { .tabs { gap: 0; } .tabs button { font-size: 13px; padding: 6px 8px; } }
"""

TABS_JS = """<script>
(function () {  // tabs; the address ends in #overlap or #network to open that tab (#beside: the overlap tab)
  var tabs = document.querySelectorAll("[data-tab]");
  var show = function (k) {
    tabs.forEach(function (t) {
      var on = t.dataset.tab === k;
      t.setAttribute("aria-selected", on);
      document.getElementById("panel-" + t.dataset.tab).hidden = !on;
    });
  };
  tabs.forEach(function (t) {
    t.addEventListener("click", function () { show(t.dataset.tab); history.replaceState(null, "", "#" + t.dataset.tab); });
  });
  var pick = function () { var k = location.hash.slice(1); if (k === "beside") k = "overlap"; show(document.getElementById("panel-" + k) ? k : tabs[0].dataset.tab); };
  window.addEventListener("hashchange", pick);
  pick();
})();
</script>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", default=str(HERE / "papers.yaml"))
    ap.add_argument("--themes", default=str(HERE / "themes.yaml"))
    ap.add_argument("--out", default=str(HERE / "site"))
    ap.add_argument("--version", action="version", version="research-map " + VERSION)
    ap.add_argument("--demo", action="store_true", help="the template's own demo page: the example papers in each "
                    "look, one tab each (ignores --papers and --themes)")
    args = ap.parse_args()
    if args.demo:
        demo(Path(args.out))
    else:
        build(args.papers, args.themes, args.out)

if __name__ == "__main__":
    main()
