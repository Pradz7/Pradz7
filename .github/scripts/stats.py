"""Draw a pixel stats row (score, combo, best combo, active days) from the
contribution calendar. Usage: stats.py <user> <out-dir>. Needs GH_TOKEN."""
import datetime, json, os, sys, urllib.request

W, H = 720, 100
ICONS = {
    "coin": ["00111100", "01111110", "11100111", "11011011", "11011011", "11100111", "01111110", "00111100"],
    "flame": ["00010000", "00011000", "00111000", "01111100", "01111110", "11111111", "11111111", "01111110"],
    "trophy": ["11111111", "11111111", "01111110", "00111100", "00011000", "00011000", "00111100", "01111110"],
    "heart": ["01100110", "11111111", "11111111", "11111111", "01111110", "00111100", "00011000", "00000000"],
}


FLAME = [
    ["00010000", "00011000", "00111000", "01111100", "01121110", "11122111", "11222211", "01222210", "00111100"],
    ["00000100", "00001100", "00011100", "00111110", "01112110", "11122211", "11222211", "01222210", "00111100"],
    ["00001000", "00011000", "00011100", "01111110", "01112110", "11122211", "11222211", "01222210", "00111100"],
]


def days(user, token):
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "weeks{contributionDays{date contributionCount}}}}}}")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    weeks = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def numbers(series, today):
    series = sorted(x for x in series if x[0] <= today)
    score = sum(c for _, c in series)
    active = sum(1 for _, c in series if c > 0)
    best = run = 0
    for _, c in series:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    combo = 0
    for i, (_, c) in enumerate(reversed(series)):
        if c > 0:
            combo += 1
        elif i == 0:
            continue  # today is not over yet: it does not break the combo
        else:
            break
    return score, combo, best, active


def box(w, h, n=4):
    p = [(n, 0), (w - n, 0), (w - n, n), (w, n), (w, h - n), (w - n, h - n), (w - n, h), (n, h), (n, h - n), (0, h - n), (0, n), (n, n)]
    return " ".join(f"{x},{y}" for x, y in p)


def pixels(rows, color, scale=3):
    return "".join(f'<rect x="{x * scale}" y="{y * scale}" width="{scale}" height="{scale}" fill="{color}"/>'
                   for y, r in enumerate(rows) for x, v in enumerate(r) if v == "1")


def flame(outer, inner, scale=3):
    parts = []
    for n, rows in enumerate(FLAME, 1):
        cells = "".join(
            f'<rect x="{x * scale}" y="{y * scale}" width="{scale}" height="{scale}" fill="{inner if v == "2" else outer}"/>'
            for y, r in enumerate(rows) for x, v in enumerate(r) if v != "0")
        parts.append(f'<g class="fl f{n}">{cells}</g>')
    return "".join(parts)


def draw(values):
    tiles = [
        ("SCORE", f"{values[0]:,}", "last 12 months", "coin", "#f2cc60"),
        ("COMBO", f"{values[1]:,}", "days in a row", "flame", "#f0883e"),
        ("BEST COMBO", f"{values[2]:,}", "longest streak", "trophy", "#d2a8ff"),
        ("ACTIVE DAYS", f"{values[3]:,}", "last 12 months", "heart", "#3fb950"),
    ]
    gap = 16
    tw = (W - gap * 3) / 4
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges" role="img" aria-label="Score {values[0]} contributions in the last year. Combo {values[1]} days in a row. Best combo {values[2]} days. Active days {values[3]}.">
<style>
:root{{--t:#e6edf3;--m:#8b949e;--card:#161b22;--line:#30363d}}
@media (prefers-color-scheme:light){{:root{{--t:#1f2328;--m:#59636e;--card:#f6f8fa;--line:#afb8c1}}}}
text{{font-family:'SFMono-Regular',Menlo,Consolas,'Courier New',monospace}}
.in{{opacity:0;animation:in .8s steps(4) forwards}}
@keyframes in{{to{{opacity:1}}}}
.bob{{animation:bob 2.4s steps(1) infinite}}
@keyframes bob{{0%{{transform:translateY(0)}}50%{{transform:translateY(-3px)}}}}
.fl{{opacity:0;animation:fl .9s steps(1) infinite}}
@keyframes fl{{0%{{opacity:1}}33.33%{{opacity:0}}100%{{opacity:0}}}}
.f1{{animation-delay:0s}}.f2{{animation-delay:-.6s}}.f3{{animation-delay:-.3s}}
</style>''']
    for i, (label, value, caption, icon, color) in enumerate(tiles):
        x = i * (tw + gap)
        out.append(f'''<g class="in" style="animation-delay:{0.2 + i * 0.2:.1f}s"><g transform="translate({x:.1f},0)">
<polygon points="{box(tw, H - 2)}" fill="var(--card)" stroke="var(--line)" stroke-width="2" transform="translate(0,1)"/>
<text x="16" y="26" font-size="11" font-weight="700" letter-spacing="2" fill="{color}">{label}</text>
<text x="16" y="62" font-size="28" font-weight="700" fill="var(--t)">{value}</text>
<text x="16" y="82" font-size="11" fill="var(--m)">{caption}</text>
<g class="bob" style="animation-delay:{i * 0.6}s"><g transform="translate({tw - 38:.1f},14)">{flame(color, "#f2cc60") if icon == "flame" else pixels(ICONS[icon], color, 3)}</g></g>
</g></g>''')
    out.append("</svg>")
    return "\n".join(out)


def main(user, out):
    series = days(user, os.environ["GH_TOKEN"])
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    values = numbers(series, today)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "stats.svg"), "w") as f:
        f.write(draw(values))
    print("score, combo, best, active =", values)


if __name__ == "__main__":
    main(*sys.argv[1:])
