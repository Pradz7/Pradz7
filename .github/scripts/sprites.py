"""Animated pixel icons: every icon is a few frames that swap with steps()."""


def _mix(a, b, t):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def palette(base):
    return {"m": base, "l": _mix(base, "#ffffff", 0.45), "d": _mix(base, "#000000", 0.38),
            "s": _mix(base, "#0d1117", 0.72), "w": "#ffffff", "y": "#f5d56e"}


LIGHT = {"#58a6ff": "#0969da", "#d2a8ff": "#8250df", "#f2cc60": "#9a6700", "#f0883e": "#bc4c00", "#3fb950": "#1a7f37"}


def palette_light(base):
    return {"m": base, "l": _mix(base, "#ffffff", 0.5), "d": _mix(base, "#000000", 0.35), "s": _mix(base, "#ffffff", 0.82)}


def light_css():
    rules = []
    for base, lb in LIGHT.items():
        dark, light = palette(base), palette_light(lb)
        for k in "mlds":
            if dark[k] != light[k]:
                rules.append(f'[fill="{dark[k]}"]{{fill:{light[k]}}}')
    rules.append('[fill="#f5d56e"]{fill:#d4a72c}.w{fill:var(--wl)}')
    return "@media (prefers-color-scheme:light){" + "".join(rules) + "}"


def _grid(w, h, rows=None):
    g = [["."] * w for _ in range(h)]
    for y, r in enumerate(rows or []):
        for x, c in enumerate(r):
            g[y][x] = c
    return g


def _rows(g):
    return ["".join(r) for r in g]


def phone():
    frames = []
    for k in range(4):
        g = _grid(8, 10)
        for x in range(1, 7):
            g[0][x] = g[9][x] = "d"
        for y in range(1, 9):
            g[y][0] = g[y][7] = "m"
            for x in range(1, 7):
                g[y][x] = "s"
        g[1][0] = g[1][7] = "d"
        g[0][3] = g[0][4] = "l"
        for x in (3, 4):
            g[8][x] = "m"
        for r in (0, 3):
            y = 3 + (r + k) % 5
            for x in range(2, 6):
                g[y][x] = "l"
            g[y][5] = "m"
        frames.append(_rows(g))
    return frames, 1.2


BUG = [
    ["..d...d..", "...d.d...", "..ddddd..", ".ddllldd.", "dmmlllmmd", ".dmmlmmd.", "d.ddddd.d", ".d.....d."],
    ["...d.d...", "..d...d..", "..ddddd..", ".ddllldd.", "dmmlllmmd", ".dmmlmmd.", ".dddddd..", "d.......d"],
]


def bug():
    out = []
    for rows in BUG:
        g = _grid(9, 10)
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                g[y + 1][x] = c
        out.append(_rows(g))
    return out, 0.8


ARROW = ["....d....", "...dld...", "..dllmd..", ".dllmmmd.", "dddllmddd", "...dlmd..", "...dlmd..", "...dlmd..", "...dmmd..", "...dddd.."]


def arrow():
    a = _grid(9, 10, ARROW)
    b = _grid(9, 10)
    for y in range(9):
        b[y] = list(ARROW[y + 1])
    b[9] = ["."] * 9
    for x, y in ((0, 2), (8, 3), (1, 7), (7, 6)):
        b[y][x] = "w"
    return [_rows(a), _rows(b), _rows(a)], 1.2


def star():
    frames = []
    for n in (5, 7, 9, 7):
        g = _grid(10, 10)
        c = n // 2
        ox = (10 - n) // 2
        for dy in range(-c, c + 1):
            for dx in range(-c, c + 1):
                if dx == 0 or dy == 0 or (abs(dx) <= 1 and abs(dy) <= 1):
                    tip = max(abs(dx), abs(dy)) == c
                    g[dy + c + ox][dx + c + ox] = "w" if (abs(dx) <= 1 and abs(dy) <= 1) else ("l" if tip else "m")
        frames.append(_rows(g))
    return frames, 1.2


COIN = ["..dddd..", ".dllmmd.", "dlmmmmmd", "dmmddmmd", "dmmddmmd", "dmmmmmmd", ".dmmmmd.", "..dddd.."]


def coin():
    frames = []
    for w in (8, 6, 2, 6, 8, 8):
        g = _grid(8, 8)
        ox = (8 - w) // 2
        for y in range(8):
            for j in range(w):
                c = COIN[y][j * 8 // w]
                if w == 2 and c != ".":
                    c = "d"
                g[y][ox + j] = c
        frames.append(_rows(g))
    return frames, 1.8


TROPHY = ["..........", "dddddddddd", "dllmmmmmmd", "dllmmmmmmd", ".dlmmmmmd.", "..dlmmmd..", "...dmmd...", "....dd....", "...dmmd...", "..dddddd.."]


def trophy():
    frames = []
    for spark in ((), ((2, 2),), ((2, 2), (1, 2), (3, 2), (2, 1), (2, 3)), ((6, 3),)):
        g = _grid(10, 10, TROPHY)
        for x, y in spark:
            g[y][x] = "w"
        frames.append(_rows(g))
    return frames, 2.4


HEART = [".dd..dd.", "dllmdmmd", "dlmmmmmd", "dmmmmmmd", ".dmmmmd.", "..dmmd..", "...dd..."]


def heart():
    return [HEART, HEART, HEART, HEART], 1.2   # beat is done by drawing a bigger scale on frame 1


FLAME = [
    ["...m....", "...mm...", "..mmm...", ".mmmmm..", ".mmymmm.", "mmmyymmm", "mmyyyymm", ".myyyym.", "..mmmm.."],
    [".....m..", "....mm..", "...mmm..", "..mmmmm.", ".mmymmm.", "mmmyyymm", "mmyyyymm", ".myyyym.", "..mmmm.."],
    ["....m...", "...mm...", "...mmm..", ".mmmmmm.", ".mmmymm.", "mmmyyymm", "mmyyyymm", ".myyyym.", "..mmmm.."],
]


def flame():
    return FLAME, 0.9


ICONS = {"phone": phone, "bug": bug, "arrow": arrow, "star": star, "coin": coin,
         "trophy": trophy, "heart": heart, "flame": flame}
BOX = 30
STEPS = (2, 3, 4, 6)


def css():
    out = ".fr{opacity:0}" + light_css()
    for n in STEPS:
        out += f"@keyframes fr{n}{{0%{{opacity:1}}{100 / n:.2f}%{{opacity:0}}100%{{opacity:0}}}}"
    return out


def render(name, base, scale=3):
    frames, dur = ICONS[name]()
    pal = palette(base)
    n = len(frames)
    parts = []
    for i, rows in enumerate(frames):
        s = scale + 1 if (name == "heart" and i == 1) else scale
        h, w = len(rows), len(rows[0])
        ox, oy = round((BOX - w * s) / 2), round((BOX - h * s) / 2)
        cells = "".join(f'<rect x="{ox + x * s:g}" y="{oy + y * s:g}" width="{s}" height="{s}" fill="{pal[c]}"' + (' class="w"' if c == "w" else "") + '/>'
                        for y, r in enumerate(rows) for x, c in enumerate(r) if c != ".")
        wl = palette_light(LIGHT.get(base, base))["d"]
        delay = dur * (1 - i / n) if i else 0
        parts.append(f'<g class="fr" style="--wl:{wl};animation:fr{n} {dur}s steps(1) -{delay:.2f}s infinite">{cells}</g>')
    return "".join(parts)
