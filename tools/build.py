"""Draw the profile README's animated SVGs into assets/, light and dark.

    pip install fonttools brotli uharfbuzz cvxpy numpy
    python3 tools/build.py

GitHub shows README images without scripts or web fonts, so every animation is
plain CSS and every word is converted to outlines. Each file also stands on its
own as a still: with reduced motion switched on, the finished picture is shown.
"""
import hashlib
import io
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from schedule import solve

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
FONTS = {
    "d": "barlow-semi-condensed-latin-600-normal.woff2",   # display
    "t": "barlow-semi-condensed-latin-500-normal.woff2",   # text
    "m": "overpass-mono-latin-500-normal.woff2",           # code
}
# take = power into a car, or something accepted; give = power out, or refused.
THEMES = {
    "dark": dict(ink="#e6edf3", soft="#9198a1", line="#3d444d", take="#6ea8ff", give="#ff9e4a"),
    "light": dict(ink="#1f2328", soft="#59636e", line="#d1d9e0", take="#1f5fd6", give="#c2510a"),
}


# ---------------------------------------------------------------- text

@lru_cache
def font(key):
    tt = TTFont(ROOT / "fonts" / FONTS[key])
    tt.flavor = None
    buf = io.BytesIO()
    tt.save(buf)
    return tt, tt.getGlyphSet(), hb.Font(hb.Face(buf.getvalue())), tt["head"].unitsPerEm


used = {}    # glyph shapes needed by the SVG being drawn


def text(s, x, y, size, cls="ink", key="t", anchor="start"):
    """One line of text as outlines, sharing each letter's shape."""
    tt, glyphs, hbf, upem = font(key)
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(hbf, buf)
    k = size / upem
    width = sum(p.x_advance for p in buf.glyph_positions) * k
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = tt.getGlyphName(info.codepoint)
        assert name != ".notdef", f"font {key} cannot draw {s!r}"
        ref = f"{key}{info.codepoint}"
        if ref not in used:
            pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
            glyphs[name].draw(TransformPen(pen, (1000 / upem, 0, 0, -1000 / upem, 0, 0)))
            used[ref] = pen.getCommands()
        if used[ref]:
            out.append(f'<use href="#{ref}" x="{round((x + pos.x_offset * k) * 1000 / size)}"/>')
        x += pos.x_advance * k
    return f'<g class="{cls}"><g transform="translate(0 {n(y)}) scale({size / 1000:g})">' + "".join(out) + "</g></g>"


# ---------------------------------------------------------------- helpers

def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


def poly(pts):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in pts)


def frames(name, stops):
    """@keyframes from [(percent, css)], dropping stops that change nothing."""
    keep = [s for i, s in enumerate(stops)
            if i in (0, len(stops) - 1) or not stops[i - 1][1] == s[1] == stops[i + 1][1]]
    return f"@keyframes {name}{{" + "".join(f"{n(p)}%{{{c}}}" for p, c in keep) + "}"


def show(name, start, end=97, fade=1.5):
    """Hidden, fades in at `start` percent, leaves at `end` percent."""
    return (f"@keyframes {name}{{0%,{n(start)}%{{opacity:0}}{n(start + fade)}%,{n(end)}%{{opacity:1}}"
            f"{n(min(end + 2, 100))}%,100%{{opacity:0}}}}")


def svg(w, h, theme, label, css, body):
    c = THEMES[theme]
    base = (f".ink{{fill:{c['ink']}}}.soft{{fill:{c['soft']}}}.take{{fill:{c['take']}}}.give{{fill:{c['give']}}}"
            f".s{{fill:none;stroke-linecap:round;stroke-linejoin:round}}"
            f".sink{{stroke:{c['ink']}}}.ssoft{{stroke:{c['soft']}}}.sline{{stroke:{c['line']}}}"
            f".stake{{stroke:{c['take']}}}.sgive{{stroke:{c['give']}}}")
    shapes = "<defs>" + "".join(f'<path id="{r}" d="{p}"/>' for r, p in used.items() if p) + "</defs>"
    used.clear()
    still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f"<title>{label}</title><style>{base}{css}{still}</style>{shapes}{body}</svg>\n")


# ---------------------------------------------------------------- hero

def hero(theme):
    c, d = THEMES[theme], solve()
    W, H, DUR = 846, 446, 20
    base, net = np.array(d["base"]), np.array(d["net"])
    P, S, home = np.array(d["p"]), np.array(d["soc"]), np.array(d["home"])
    N = len(base)
    foot, top = 334, 146
    X = lambda i: i / N * W
    Y = lambda v: foot - (foot - top) * v / base.max()
    # Close the loop: the day ends on the value it began with.
    b, m = np.append(base, base[0]), np.append(net, net[0])
    fine = np.linspace(0, N, 145)
    fb, fm = np.interp(fine, range(N + 1), b), np.interp(fine, range(N + 1), m)
    pb = [(X(i), Y(v)) for i, v in zip(fine, fb)]
    pm = [(X(i), Y(v)) for i, v in zip(fine, fm)]

    def between(upper, lower):
        return poly([(X(i), Y(v)) for i, v in zip(fine, upper)]
                    + [(X(i), Y(v)) for i, v in zip(fine[::-1], lower[::-1])]) + "Z"

    shaved = between(np.maximum(fb, fm), fm)     # demand the cars met
    filled = between(fm, np.minimum(fb, fm))     # demand the cars added
    pct = [100 * i / N for i in range(N + 1)]
    anim = f"{DUR}s linear -3s infinite"

    css = [
        f".hot{{animation:hot {anim}}}",
        "@keyframes hot{0%{opacity:0}2%,97%{opacity:1}100%{opacity:0}}",
        f".wipe{{animation:wipe {anim}}}",
        f"@keyframes wipe{{0%{{transform:translateX(-{W}px)}}100%{{transform:none}}}}",
        f".cur{{transform:translateX({n(X(13))}px);animation:cur {anim}}}",
        f"@keyframes cur{{0%{{transform:none}}100%{{transform:translateX({W}px)}}}}",
        f".db{{transform:translateY({n(Y(b[13]))}px);animation:db {anim}}}",
        frames("db", [(p, f"transform:translateY({n(Y(v))}px)") for p, v in zip(pct, b)]),
        f".dm{{transform:translateY({n(Y(m[13]))}px);animation:dm {anim}}}",
        frames("dm", [(p, f"transform:translateY({n(Y(v))}px)") for p, v in zip(pct, m)]),
        "@keyframes dn{to{stroke-dashoffset:-20}}@keyframes up{to{stroke-dashoffset:20}}",
        ".sm{display:none}@media (max-width:560px){.lg{display:none}.sm{display:inline}}",
    ]
    out = [
        text("Anh Khoa Doan Ngoc", -3, 68, 88, key="d"),
        '<g class="lg">',
        text("Backend and systems engineering. Vehicle-to-grid optimisation at AUT, Auckland.", 0, 105, 23, "soft"),
        "</g>",
        '<g class="sm">',
        text("Backend systems and vehicle-to-grid research", 0, 117, 37, "soft"),
        "</g>",
        # the whole day, faint
        f'<path d="{shaved}" class="give" opacity=".16"/><path d="{filled}" class="take" opacity=".16"/>',
        f'<path d="{poly(pb)}" class="s ssoft" stroke-width="1.5" stroke-dasharray="1 5"/>',
        # the day so far, bright
        f'<clipPath id="w"><rect class="wipe" y="120" width="{W}" height="220"/></clipPath>',
        f'<g class="hot"><g clip-path="url(#w)"><path d="{shaved}" class="give" opacity=".78"/>'
        f'<path d="{filled}" class="take" opacity=".78"/>'
        f'<path d="{poly(pm)}" class="s sink" stroke-width="3"/></g></g>',
        f'<path d="{poly(pm)}" class="s sink" stroke-width="1.5" opacity=".35"/>',
        f'<path d="M0 {foot}H{W}" class="s sline" stroke-width="1.5"/>',
        f'<g class="cur"><path d="M0 {top - 12}V{foot}" class="s ssoft" stroke-width="1"/>'
        f'<circle r="4" class="db soft"/><circle r="6" class="dm ink"/></g>',
        '<g class="lg">',
        text("Evening peak: parked cars", 340, 160, 18, "give", "d"),
        text("feed the grid", 340, 181, 18, "give", "d"),
        text("Overnight: they charge while demand is low", 422, 314, 18, "take", "d"),
        text("demand on the grid", 0, Y(m[0]) + 34, 15, "ink"),
        text("without the cars", W, Y(b[39]) - 8, 15, "soft", anchor="end"),
    ]
    for t, s in [(0, "noon"), (12, "6 pm"), (24, "midnight"), (36, "6 am"), (48, "noon")]:
        a = {0: "start", 48: "end"}.get(t, "middle")
        out.append(text(s, X(t), foot + 20, 15, "soft", anchor=a))
    out.append('</g><g class="sm">')
    out.append(text("cars feed the grid", 340, 176, 34, "give", "d"))
    out.append(text("cars charge", 440, 324, 34, "take", "d"))
    out.append("</g>")

    # The feeder and ten cars plugged into it.
    feeder, roof = foot + 34, foot + 66
    out.append(f'<path d="M0 {feeder}H{W}" class="s ssoft" stroke-width="2"/>')
    body = ("M2 20V12.5Q2 9.5 5 8.8L14 7L22 1.6Q24 .5 27 .5H40Q43 .5 45 2.4L50.5 7.6L59 9.4Q63 10.4 63 14V20"
            "Q63 22 61 22H4Q2 22 2 20Z")
    out.append(f'<clipPath id="b"><path d="{body}"/></clipPath>')
    pitch = W / len(P)
    for i in range(len(P)):
        x = pitch * i + (pitch - 65) / 2
        soc, p, h = S[i], np.append(P[i], P[i][0]), np.append(home[i], home[i][0])
        at = 13   # the still: early evening, cars giving
        css.append(f".f{i}{{transform:scaleX({n(soc[at])});animation:f{i} {anim}}}")
        css.append(frames(f"f{i}", [(q, f"transform:scaleX({n(v)})") for q, v in zip(pct, soc)]))
        for kind, val in (("t", np.maximum(p, 0)), ("g", np.maximum(-p, 0))):
            op = [round(float(min(1, v / 1.6)), 1) if v > 0.08 else 0 for v in val]
            flow = "dn" if kind == "t" else "up"
            css.append(f".{kind}{i}{{opacity:{n(op[at])};animation:{kind}{i} {anim},{flow} .9s linear infinite}}")
            css.append(frames(f"{kind}{i}", [(q, f"opacity:{n(v)}") for q, v in zip(pct, op)]))
        # Drive off to the right, come back from the left.
        stops = []
        for q, now in zip(pct, h):
            if stops and now != prev:
                step = 100 / N
                if now:
                    stops += [(q - step + 0.01, "transform:translateX(-36px);opacity:0")]
                else:
                    stops += [(q, "transform:none;opacity:1"), (q + step, "transform:translateX(36px);opacity:0")]
                    prev = now
                    continue
            stops.append((q, "transform:none;opacity:1" if now else None))
            prev = now
        seen, clean = "transform:none;opacity:1" if h[0] else "transform:translateX(36px);opacity:0", []
        for q, s in stops:
            if s is None:
                s = seen if "none" not in seen else "transform:translateX(36px);opacity:0"
            clean.append((q, s))
            seen = s
        css.append(f".c{i}{{animation:c{i} {anim}}}")
        css.append(frames(f"c{i}", sorted(clean, key=lambda s: s[0])))
        port = x + 10
        cable = f"M{n(port)} {feeder}V{roof + 8}"
        out.append(
            f'<path d="{cable}" class="s stake t{i}" stroke-width="3" stroke-dasharray="4 6"/>'
            f'<path d="{cable}" class="s sgive g{i}" stroke-width="3" stroke-dasharray="4 6"/>'
            f'<g transform="translate({n(x)} {roof})"><g class="c{i}">'
            f'<g clip-path="url(#b)"><rect width="65" height="24" class="take" opacity=".22"/>'
            f'<rect width="65" height="24" class="take f{i}"/></g>'
            f'<path d="{body}" class="s sink" stroke-width="1.6"/>'
            f'<circle cx="16" cy="22" r="5.4" class="ink"/><circle cx="50" cy="22" r="5.4" class="ink"/></g></g>')
    label = ("Anh Khoa Doan Ngoc. Animation of one day on a power grid: parked electric cars charge overnight, "
             "when demand is low, and feed power back during the evening peak, so total demand stays nearly flat.")
    return svg(W, H, theme, label, "".join(css), "".join(out))


# ---------------------------------------------------------------- cards

CW, CH = 410, 220


def card(theme, name, lines, label, css, body):
    c = THEMES[theme]
    frame = f'<rect x=".75" y=".75" width="{CW - 1.5}" height="{CH - 1.5}" rx="6" class="s sline" stroke-width="1.5"/>'
    words = text(name, 20, 176, 25, key="d") + "".join(
        text(s, 20, 201 + 19 * i, 17, "soft") for i, s in enumerate(lines))
    return svg(CW, CH, theme, f"{name}: {label}", css, frame + body + words)


def draw(name, dur, start, end):
    """CSS for a path with pathLength=1 that draws itself, then rests."""
    return (f".{name}{{stroke-dasharray:1;animation:{name} {dur}s linear infinite}}"
            f"@keyframes {name}{{0%,{start}%{{stroke-dashoffset:1;opacity:1}}{end}%,97%{{stroke-dashoffset:0;opacity:1}}"
            f"99%{{stroke-dashoffset:0;opacity:0}}100%{{stroke-dashoffset:1;opacity:0}}}}")


def obol(theme):
    D = 11
    css = [f".a{{opacity:0}}.a,.b{{animation-duration:{D}s;animation-iteration-count:infinite}}"]
    out = [f'<path d="M20 42H390M205 22V104" class="s sline" stroke-width="1.5"/>',
           text("debit", 20, 34, 16, "soft"), text("credit", 225, 34, 16, "soft")]
    seq = [("a", "50.00", 190, 68, "ink", "end", 3, 42), ("a", "49.99", 390, 68, "ink", "end", 9, 42),
           ("a", "commit", 20, 128, "soft", "start", 17, 42),
           ("a", "refused: unbalanced by 1 minor unit", 390, 128, "give", "end", 23, 42),
           ("b", "50.00", 190, 68, "ink", "end", 47, 97), ("b", "50.00", 390, 68, "ink", "end", 53, 97),
           ("b", "commit", 20, 128, "soft", "start", 62, 97), ("b", "posted", 390, 128, "take", "end", 68, 97)]
    for i, (g, s, x, y, cls, a, t0, t1) in enumerate(seq):
        css.append(f".o{i}{{animation-name:o{i}}}" + show(f"o{i}", t0, t1))
        big = y == 68
        out.append(text(s, x, y + (12 if big else 0), 30 if big else 18, f"{cls} {g} o{i}", "m" if big else "d", a))
    return card(theme, "obol-ledger", ["A ledger whose rules are enforced by Postgres."],
                "an entry of 50.00 against 49.99 is refused at commit; 50.00 against 50.00 is posted.",
                "".join(css), "".join(out))


def agent(theme):
    D = 12
    css = [f".r{{animation-duration:{D}s;animation-iteration-count:infinite}}"]
    out = [text("agent says", 20, 34, 16, "soft"), text("backend has", 205, 34, 16, "soft"),
           text("grade", 390, 34, 16, "soft", anchor="end"),
           '<path d="M20 42H390" class="s sline" stroke-width="1.5"/>']
    for i, (has, ok) in enumerate([("0 refunds", False), ("2 refunds", False), ("1 refund", True)]):
        y, t = 68 + 31 * i, 4 + 22 * i
        for j, dt in enumerate((0, 6, 11)):
            css.append(f".r{i}{j}{{animation-name:r{i}{j}}}" + show(f"r{i}{j}", t + dt))
        out.append(text("“Refunded $100.”", 20, y, 18, f"ink r r{i}0"))
        out.append(text(has, 205, y, 18, f"ink r r{i}1"))
        out.append(text("pass" if ok else "fail", 390, y, 18, f"{'take' if ok else 'give'} r r{i}2", "d", "end"))
    return card(theme, "agent-to-production", ["A course that grades your agent on what it did."],
                "three agents all say they refunded $100. The backend shows none, two and one. Only the last passes.",
                "".join(css), "".join(out))


def frontier(theme):
    data = json.loads((ROOT / "grpo.json").read_text())
    x0, x1, y0, y1 = 20, 314, 128, 30
    line = lambda v: poly([(x0 + (x1 - x0) * i / (len(v) - 1), y0 - (y0 - y1) * a) for i, a in enumerate(v)])
    D = 10
    css = draw("g1", D, 4, 40) + draw("g2", D, 4, 40)
    css += f".e{{animation:e {D}s linear infinite}}" + show("e", 40)
    out = [f'<path d="M{x0} {y0}H{x1}" class="s sline" stroke-width="1.5"/>',
           f'<path d="{line(data["base"])}" pathLength="1" class="s stake g1" stroke-width="2.5"/>',
           f'<path d="{line(data["think"])}" pathLength="1" class="s sgive g2" stroke-width="2.5"/>',
           text("Paid for right answers", 124, 62, 17, "take", "d"),
           text("Also paid 0.05 per thinking token", x1, 117, 17, "give", "d", "end"),
           text(f"{data['base'][-1]:.3f}", 390, 37, 21, "take e", "m", "end"),
           text(f"{data['think'][-1]:.3f}", 390, 134, 21, "give e", "m", "end"),
           text("accuracy", 390, 86, 16, "soft", anchor="end")]
    return card(theme, "frontier-llm-engineering", ["A free field guide: 26 chapters and 19 CPU labs."],
                "two training runs from lab 15. Paid only for right answers, accuracy reaches 0.996. "
                "With a small bonus per thinking token it ends at 0.000.", css, "".join(out))


def search(seed):
    """Build a three-layer HNSW index and search it greedily, layer by layer."""
    rng = np.random.default_rng(seed)
    far = lambda a, b: np.hypot(*((a - b) * [3.2, 1]).T)
    pts = rng.random((1, 2))
    while len(pts) < 34:           # best of 40 candidates: evenly spread points
        q = rng.random((40, 2))
        gap = np.min([far(q, r) for r in pts], axis=0)
        pts = np.vstack([pts, q[gap.argmax()]])
    sizes, goal = [5, 13, 34], rng.random(2) * [0.5, 0.8] + [0.45, 0.1]
    layers = []
    for size, k in zip(sizes, (2, 3, 4)):
        e = set()
        for i in range(size):
            for j in [j for j in np.argsort(far(pts[:size], pts[i])) if j != i][:k]:
                e.add((min(i, int(j)), max(i, int(j))))
        layers.append(e)
    dist = far(pts, goal)
    cur = int(np.argmin(pts[:sizes[0], 0]))      # enter at the left of the top layer
    walk = []
    for L, edges in enumerate(layers):
        walk.append((L, cur))
        while True:
            best = min((b if a == cur else a for a, b in edges if cur in (a, b)), key=lambda i: dist[i])
            if dist[best] >= dist[cur]:
                break
            cur = best
            walk.append((L, cur))
    return pts, sizes, layers, walk, cur == int(np.argmin(dist))


def structures(theme):
    # First index whose search moves on every layer and finds the true nearest point.
    for seed in range(5000):
        pts, sizes, layers, walk, exact = search(seed)
        hops = [sum(L == layer for L, _ in walk) - 1 for layer in range(3)]
        if exact and hops[0] >= 1 and hops[1] >= 2 and hops[2] >= 2:
            break
    else:
        raise RuntimeError("no suitable index found")
    cur = walk[-1][1]

    tops, depth = (18, 60, 102), 34
    at = lambda L, i: (46 + 300 * pts[i][0] + 34 * (1 - pts[i][1]), tops[L] + 4 + (depth - 8) * pts[i][1])
    D = 9
    css = draw("w", D, 4, 46) + f".hit{{animation:hit {D}s linear infinite}}" + show("hit", 46)
    out = []
    for L, (t, edges) in enumerate(zip(tops, layers)):
        out.append(f'<path d="M54 {t}H390L356 {t + depth}H20Z" class="s sline" stroke-width="1.2"/>')
        out.append('<path d="' + "".join(poly([at(L, a), at(L, b)]) for a, b in sorted(edges))
                   + '" class="s sline" stroke-width="1.2"/>')
        out += [f'<circle cx="{n(at(L, i)[0])}" cy="{n(at(L, i)[1])}" r="2.6" class="soft"/>' for i in range(sizes[L])]
    x, y = at(2, cur)
    out.append(f'<path d="{poly([at(L, i) for L, i in walk])}" pathLength="1" class="s stake w" stroke-width="2.8"/>')
    out.append(f'<g class="hit"><circle cx="{n(x)}" cy="{n(y)}" r="5" class="give"/>'
               f'<circle cx="{n(x)}" cy="{n(y)}" r="9" class="s sgive" stroke-width="1.8"/></g>')
    return card(theme, "everything-data-structures", ["A free book: 37 chapters, 304 exercises with solutions."],
                "a search hops down three layers of a vector index to the nearest point.", css, "".join(out))


def playground(theme):
    """Consistent hashing: one node leaves and only its keys move."""
    spot = lambda s: int(hashlib.md5(s.encode()).hexdigest(), 16) % 3600 / 10
    # Five of these 26 node names whose hashes land well apart, so the ring is readable.
    nodes = []
    for a, c in sorted((spot(f"node-{c}"), c) for c in "abcdefghijklmnopqrstuvwxyz"):
        if len(nodes) < 5 and (not nodes or a - nodes[-1][0] > 55) and a < 330:
            nodes.append((a, c))
    keys = [spot(f"key-{i}") for i in range(48)]
    owner = lambda k, ring: next((nm for a, nm in ring if a >= k), ring[0][1])
    counts = {c: sum(owner(k, nodes) == c for k in keys) for _, c in nodes}
    gone = sorted(counts, key=lambda c: abs(counts[c] - 9))[0]
    rest = [q for q in nodes if q[1] != gone]
    moved = [k for k in keys if owner(k, nodes) == gone]
    assert all(owner(k, nodes) == owner(k, rest) for k in keys if k not in moved), "an unrelated key moved"

    cx, cy, r = 92, 80, 48
    pt = lambda a, rad: (cx + rad * math.sin(math.radians(a)), cy - rad * math.cos(math.radians(a)))
    idx = [c for _, c in nodes].index(gone)
    a1, a0 = nodes[idx][0], nodes[idx - 1][0]
    a2 = nodes[(idx + 1) % len(nodes)][0]

    def arc(s, e, rad):
        span = (e - s) % 360
        return "M{} {}A{r} {r} 0 {big} 1 {} {}".format(*map(n, pt(s, rad)), *map(n, pt(e, rad)), r=rad, big=int(span > 180))

    D = 10
    css = (f".x{{animation:x {D}s linear infinite}}@keyframes x{{0%,28%{{opacity:1}}32%,94%{{opacity:.0}}98%,100%{{opacity:1}}}}"
           f".x{{opacity:0}}.y{{animation:y {D}s linear infinite}}@keyframes y{{0%,38%{{opacity:0}}43%,94%{{opacity:1}}97%,100%{{opacity:0}}}}"
           f".z{{animation:z {D}s linear infinite}}@keyframes z{{0%,30%{{opacity:0}}32%,94%{{opacity:1}}97%,100%{{opacity:0}}}}")
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" class="s sline" stroke-width="2"/>',
           f'<path d="{arc(a0, a1, r)}" class="s sgive" stroke-width="5"/>',
           f'<path d="{arc(a0, a2, r)}" class="s stake y" stroke-width="5"/>']
    for k in keys:
        (px, py), (qx, qy) = pt(k, r + 9), pt(k, r + 14)
        if k in moved:
            out.append(f'<path d="{poly([(px, py), (qx, qy)])}" class="s sgive" stroke-width="2.6"/>'
                       f'<path d="{poly([(px, py), (qx, qy)])}" class="s stake y" stroke-width="2.6"/>')
        else:
            out.append(f'<path d="{poly([(px, py), (qx, qy)])}" class="s ssoft" stroke-width="2"/>')
    for a, nm in nodes:
        px, py = pt(a, r)
        out.append(f'<circle cx="{n(px)}" cy="{n(py)}" r="7" class="{"give x" if nm == gone else "ink"}"/>')
    out += [text(f"{len(nodes)} nodes, {len(keys)} keys", 190, 56, 21, "ink", "d"),
            text("one node leaves", 190, 84, 21, "give z", "d"),
            text(f"{len(moved)} keys move, {len(keys) - len(moved)} stay", 190, 112, 21, "take y", "d")]
    return card(theme, "system-design-playground", ["System design in 26 modules, up to LLM platforms."],
                f"a hash ring of {len(nodes)} nodes and {len(keys)} keys. One node leaves and only its {len(moved)} keys move.",
                css, "".join(out))


def collatz(theme):
    v = [27]
    while v[-1] != 1:
        v.append(v[-1] * 3 + 1 if v[-1] % 2 else v[-1] // 2)
    steps, peak = len(v) - 1, max(v)
    assert (steps, peak) == (111, 9232)
    X = lambda i: 24 + 350 * i / steps
    Y = lambda q: 138 - 106 * math.log(q) / math.log(peak)
    k = v.index(peak)
    D = 14
    css = draw("p", D, 2, 62) + "".join(
        f".q{i}{{animation:q{i} {D}s linear infinite}}" + show(f"q{i}", t)
        for i, t in enumerate((2 + 60 * k / steps, 62)))
    out = [f'<path d="{poly([(X(i), Y(q)) for i, q in enumerate(v)])}" pathLength="1" class="s stake p" stroke-width="2"/>',
           f'<circle cx="{n(X(0))}" cy="{n(Y(27))}" r="4.5" class="ink"/>',
           text("27", X(0) - 4, Y(27) + 24, 18, "ink", "d"),
           f'<g class="q0"><circle cx="{n(X(k))}" cy="{n(Y(peak))}" r="4.5" class="give"/>'
           + text(f"{peak:,}", X(k) + 11, Y(peak) + 5, 18, "give", "d") + "</g>",
           f'<g class="q1"><circle cx="{n(X(steps))}" cy="{n(Y(1))}" r="4.5" class="ink"/>'
           + text("1", X(steps) + 10, Y(1) + 4, 18, "ink", "d") + "</g>"]
    return card(theme, "collatz-walls", ["Five limits that any proof of the conjecture must pass."],
                "the path of 27, which climbs to 9,232 and reaches 1 after 111 steps.", css, "".join(out))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    art = dict(hero=hero, obol=obol, agent=agent, frontier=frontier,
               structures=structures, playground=playground, collatz=collatz)
    for name, fn in art.items():
        for theme in THEMES:
            f = OUT / f"{name}-{theme}.svg"
            f.write_text(fn(theme), encoding="utf-8")
            print(f"{f.relative_to(ROOT.parent)}  {f.stat().st_size / 1024:.0f} KB")
