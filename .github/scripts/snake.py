"""Draw an animated snake that eats the contribution graph.

It enters from the left, grows by one segment for every active day it eats,
leaves on the right, then the loop starts again with a full graph.
"""
import json
import os
import sys
import urllib.request

CELL = 16
STEP = 0.18          # seconds per cell; higher is slower
START_LENGTH = 4
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "snake-dark.svg": ["#161b22", "#033a16", "#196c2e", "#2ea043", "#56d364"],
    "snake.svg": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
}


def calendar(user, token):
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "weeks{contributionDays{weekday contributionLevel}}}}}}")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    return reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def route(food, columns, tail):
    """Cells visited by the head, one per step, column by column from the left."""
    cells = [(-3, 3)]

    def walk(x, y):
        while cells[-1][0] != x:
            cx, cy = cells[-1]
            cells.append((cx + (1 if x > cx else -1), cy))
        while cells[-1][1] != y:
            cx, cy = cells[-1]
            cells.append((cx, cy + (1 if y > cy else -1)))

    for x in range(columns):
        rows = sorted(y for fx, y in food if fx == x)
        if not rows:
            continue
        here = cells[-1][1]
        if abs(here - rows[-1]) < abs(here - rows[0]):
            rows.reverse()
        walk(x, rows[0])
        walk(x, rows[-1])
    # keep going until the whole tail is off the right edge
    walk(columns + tail + 3, cells[-1][1])
    return cells


def draw(food, columns, colors):
    length = START_LENGTH + len(food)
    cells = route(food, columns, length)
    last = len(cells) - 1
    total = last * STEP

    def pct(i):
        return f"{100 * i / last:.4f}%"

    def at(cell):
        return f"translate({cell[0] * CELL}px,{cell[1] * CELL}px)"

    heading = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(cells, cells[1:])]
    turns = [i for i in range(1, last) if heading[i] != heading[i - 1]]
    move = "".join(f"{pct(i)}{{transform:{at(cells[i])}}}" for i in [0, *turns, last])

    angle, face = 0, ["0%{transform:rotate(0deg)}"]
    for i in turns:
        target = {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}[heading[i]]
        angle += (target - angle + 180) % 360 - 180
        face.append(f"{pct(i)}{{transform:rotate({angle}deg)}}")

    css = [
        f"@keyframes move{{{move}}}",
        f"@keyframes face{{{''.join(face)}}}",
        f".seg{{animation:move {total:.2f}s linear infinite}}",
        f".face{{transform-origin:8px 8px;animation:face {total:.2f}s step-end infinite}}",
        "@keyframes flick{0%,55%,100%{opacity:1}60%,95%{opacity:0}}",
        ".tongue{animation:flick .7s step-end infinite}",
        "@keyframes blink{0%{opacity:0}93%{opacity:1}}",
        ".lid{opacity:0;animation:blink 3s step-end infinite}",
    ]

    grid, eaten = [], []
    for x in range(columns):
        for y in range(7):
            grid.append(f'<rect x="{x * CELL + 2}" y="{y * CELL + 2}" width="12" height="12" rx="3" fill="{colors[0]}"/>')
    for n, ((x, y), level) in enumerate(sorted(food.items(), key=lambda f: cells.index(f[0]))):
        when = cells.index((x, y))
        eaten.append(when)
        css.append(f"@keyframes e{n}{{0%{{opacity:1}}{pct(when)},100%{{opacity:0}}}}")
        grid.append(f'<rect x="{x * CELL + 2}" y="{y * CELL + 2}" width="12" height="12" rx="3" fill="{colors[level]}" '
                    f'style="animation:e{n} {total:.2f}s step-end infinite"/>')

    snake = []
    for i in range(length - 1, -1, -1):  # tail first so the head is on top
        # segment i runs i steps behind the head
        delay = f"{-(total - i * STEP) if i else 0:.2f}s"
        style = f"animation-delay:{delay}"
        if i >= START_LENGTH:
            n = i - START_LENGTH
            css.append(f"@keyframes g{n}{{0%{{opacity:0}}{pct(eaten[n])},100%{{opacity:1}}}}")
            style = f"animation:move {total:.2f}s linear {delay} infinite,g{n} {total:.2f}s step-end infinite"
        if i:
            shade = "#22c55e" if i % 2 else "#16a34a"
            snake.append(f'<g class="seg" style="{style}"><circle cx="8" cy="8" r="8" fill="{shade}"/></g>')
            continue
        head = ('<path class="tongue" d="M16 8H21L24 5.5M21 8L24 10.5" fill="none" stroke="#ef4444" '
                'stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="8" r="9" fill="#4ade80"/>')
        for y in (4.8, 11.2):
            head += (f'<circle cx="10" cy="{y}" r="2.6" fill="#fff"/><circle cx="10.8" cy="{y}" r="1.3" fill="#111"/>'
                     f'<g class="lid"><circle cx="10" cy="{y}" r="2.8" fill="#4ade80"/>'
                     f'<path d="M10 {y - 2.3:.1f}V{y + 2.3:.1f}" stroke="#111" stroke-width="1.2" stroke-linecap="round"/></g>')
        snake.append(f'<g class="seg"><g class="face">{head}</g></g>')

    width, height = columns * CELL + 16, 7 * CELL + 16
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="-8 -8 {width} {height}">'
            f'<style>{"".join(css)}</style>{"".join(grid)}{"".join(snake)}</svg>')


def main(user, out):
    weeks = calendar(user, os.environ["GH_TOKEN"])
    food = {}
    for x, week in enumerate(weeks):
        for day in week["contributionDays"]:
            level = LEVELS.index(day["contributionLevel"])
            if level:
                food[(x, day["weekday"])] = level
    os.makedirs(out, exist_ok=True)
    for name, colors in THEMES.items():
        with open(os.path.join(out, name), "w") as f:
            f.write(draw(food, len(weeks), colors))
    print(f"{len(food)} active days, final length {START_LENGTH + len(food)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
