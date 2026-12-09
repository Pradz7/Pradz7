"""Draw an animated snake that eats the contribution graph.

It enters from the left, grows by one segment for every active day it eats,
leaves on the right, then the days reappear one by one and the loop restarts.
Like the classic game, the top and bottom edges are open: leave through the
bottom and you come back in from the top (and the other way round).
"""
import json
import os
import sys
import urllib.request

CELL = 16
STEP = 0.22          # seconds per cell; higher is slower
START_LENGTH = 4
GAP = 1             # steps a cell stays off limits after the tail leaves it
TAIL_ZONE = 2       # the head never touches the last cells of its own tail
REFILL = 5.0         # seconds for the graph to fill up again, one day at a time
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


def step(a, b):
    """Move from cell a to the neighbouring cell b, as (dx, dy).

    The grid wraps vertically, so going from the last row to the first (or the
    other way round) is a single step down (or up).
    """
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dy == -6:
        dy = 1
    elif dy == 6:
        dy = -1
    return dx, dy


def apart(a, b):
    """Number of steps between two cells (the grid wraps vertically)."""
    dy = abs(a[1] - b[1])
    return abs(a[0] - b[0]) + min(dy, 7 - dy)


def rubs_tail(body):
    """True if the head (last cell of body, tail first) touches the tail end."""
    if len(body) <= TAIL_ZONE + 2:
        return False  # too short to have a tail apart from the neck
    return any(apart(body[-1], cell) <= 1 for cell in body[:TAIL_ZONE])


def route(food, columns, tail, wrap=True, strict=True):
    """Play the game: cells visited by the head, one per step.

    Classic rules: move up, down, left or right, never run into your own body,
    grow by one for every food. A cell can be reused once the tail has left it.
    The top and bottom edges wrap around (unless wrap is False); the left and
    right walls are solid, and the only exits are the start and the end.
    """
    row = 3
    path = [(x, row) for x in range(-3 - START_LENGTH, 1)]  # enter from the left
    left = set(food)
    left.discard(path[-1])
    length = START_LENGTH + len(food) - len(left)

    def neighbours(x, y):
        for nx, ny in ((x + 1, y), (x, y + 1), (x, y - 1), (x - 1, y)):
            if wrap:
                ny %= 7
            if 0 <= nx < columns and 0 <= ny < 7:
                yield nx, ny

    def search(body, goals):
        """Shortest moves from the head to each reachable goal, nearest first."""
        size = len(body)
        # a body cell is free once the tail has moved past it (plus a gap, so
        # the head never rubs against the tail)
        free_after = {cell: size - k + GAP for k, cell in enumerate(body)}
        came, frontier, d = {body[0]: None}, [body[0]], 0
        while frontier:
            d += 1
            following = []
            for cell in frontier:
                for nxt in neighbours(*cell):
                    if nxt in came or d < free_after.get(nxt, 0):
                        continue
                    came[nxt] = cell
                    following.append(nxt)
            for goal in sorted(g for g in following if g in goals):
                moves, c = [], goal
                while c != body[0]:
                    moves.append(c)
                    c = came[c]
                yield moves[::-1]
            frontier = following

    def play(moves):
        """Body, food and length after the moves, or None on a collision."""
        trail, rest, size = list(path[-length:]), set(left), length
        for cell in moves:
            ate = cell in rest
            if cell in trail[max(0, len(trail) - size + (0 if ate else 1) - GAP):]:
                return None
            trail.append(cell)
            if ate:
                rest.discard(cell)
                size += 1
            if strict and rubs_tail(trail[-size:]):
                return None
        return trail[-size:][::-1], rest, size

    def can_follow_tail(body):
        return next(search(body, {body[-1]}), None) is not None

    def wander(body):
        """A safe step that stays furthest from the tail."""
        options = [(n, play([n])) for n in neighbours(*body[0])]
        options = [(n, r) for n, r in options if r]
        safe = [(n, r) for n, r in options if can_follow_tail(r[0])] or options
        if not safe:
            sys.exit("the snake is trapped")
        tx, ty = body[-1]

        return max(safe, key=lambda o: apart(o[0], (tx, ty)))[0]

    while left:
        if len(path) > 20000:
            sys.exit("the snake could not finish the game")
        body = path[-length:][::-1]
        # nearest food that does not leave the snake trapped
        for moves in search(body, left):
            result = play(moves)
            if result and (not result[1] or can_follow_tail(result[0])):
                break
        else:
            moves = [wander(body)]
        for cell in moves:
            path.append(cell)
            if cell in left:
                left.discard(cell)
                length += 1

    # all eaten: head for the right wall, then slither out
    wall = {(columns - 1, y) for y in range(7)}
    while path[-1] not in wall:
        if len(path) > 20000:
            sys.exit("no way out")
        body = path[-length:][::-1]
        path += next(search(body, wall), None) or [wander(body)]
    row = path[-1][1]
    path += [(x, row) for x in range(columns, columns + tail + 4)]
    return path[START_LENGTH:]


def sweep(food, columns, tail):
    """Fallback: only move right, up or down, so no cell is ever reused."""
    best = {row: (0, []) for row in range(7)}  # entry row -> (steps, runs)
    for x in range(columns):
        rows = [y for fx, y in food if fx == x]
        after = {}
        for start, (steps, runs) in best.items():
            for end in range(7):
                if rows and not (min(start, end) <= min(rows) and max(start, end) >= max(rows)):
                    continue
                cost = steps + abs(end - start)
                if end not in after or cost < after[end][0]:
                    after[end] = (cost, runs + [(start, end)])
        best = after
    runs = min(best.values(), key=lambda v: v[0])[1]
    cells = [(x, runs[0][0]) for x in range(-3, 0)]
    for x, (start, end) in enumerate(runs):
        step = 1 if end >= start else -1
        cells += [(x, y) for y in range(start, end + step, step)]
    return cells + [(x, runs[-1][1]) for x in range(columns, columns + tail + 4)]


def check(cells, food, strict=True):
    """Replay the whole run and fail if the body ever overlaps itself."""
    length, left = START_LENGTH, set(food)
    for t, cell in enumerate(cells):
        if cell in left:
            left.discard(cell)
            length += 1
        body = cells[max(0, t - length + 1 - GAP):t + 1]
        assert len(body) == len(set(body)), f"collision at step {t}"
        # (while it still has food to chase; the final slither out is on rails)
        assert not (strict and left and rubs_tail(cells[max(0, t - length + 1):t + 1])), f"head rubs the tail at step {t}"
        if t:
            dx, dy = step(cells[t - 1], cell)
            assert abs(dx) + abs(dy) == 1, f"jump at step {t}"
    assert not left, "food left behind"


def draw(food, columns, colors):
    length = START_LENGTH + len(food)
    cells, strict = None, True
    # best first: open top and bottom, head keeps off the tail; then give up
    # one nicety at a time
    for wrap, strict in ((True, True), (True, False), (False, True), (False, False)):
        try:
            cells = route(food, columns, length, wrap, strict)
            check(cells, food, strict)
            break
        except (SystemExit, AssertionError) as problem:
            cells = None
            print(f"route with wrap={wrap}, strict={strict} failed: {problem}")
    if cells is None:
        print("falling back to the simple route")
        cells, strict = sweep(food, columns, length), False
    check(cells, food, strict)
    # after leaving, the snake waits off screen while the graph refills
    gone = len(cells) - 1
    cells = cells + [cells[-1]] * round(REFILL / STEP)
    last = len(cells) - 1
    total = last * STEP

    def pct(i):
        return f"{100 * i / last:.4f}%"

    def at(cell):
        return f"translate({cell[0] * CELL}px,{cell[1] * CELL}px)"

    heading = [step(a, b) for a, b in zip(cells, cells[1:])]
    turns = [i for i in range(1, last) if heading[i] != heading[i - 1]]
    # steps that cross the top or bottom edge: the snake slides half way out of
    # one edge, then jumps to the matching spot half way in from the other edge
    wraps = {i for i in range(last) if abs(cells[i + 1][1] - cells[i][1]) == 6}
    keys = sorted({0, last, *turns, *wraps, *(i + 1 for i in wraps)})
    blink = 0.0001  # in percent of the loop: short enough to look instant
    frames = []
    for i in keys:
        frames.append(f"{pct(i)}{{transform:{at(cells[i])}}}")
        if i in wraps:
            x, y = cells[i]
            down = heading[i][1] > 0
            out, back = (6.5, -0.5) if down else (-0.5, 6.5)
            frames.append(f"{pct(i + 0.5)}{{transform:{at((x, out))}}}")
            frames.append(f"{100 * (i + 0.5) / last + blink:.4f}%{{transform:{at((x, back))}}}")
    move = "".join(frames)

    angle, face = 0, ["0%{transform:rotate(0deg)}"]
    for i in turns:
        if heading[i] == (0, 0):
            continue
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
    refill = round(REFILL / STEP) * 0.9
    order = {cell: gone + refill * (k + 1) / len(food) for k, cell in enumerate(sorted(food))}
    for n, ((x, y), level) in enumerate(sorted(food.items(), key=lambda f: cells.index(f[0]))):
        when = cells.index((x, y))
        eaten.append(when)
        css.append(f"@keyframes e{n}{{0%{{opacity:1}}{pct(when)}{{opacity:0}}{pct(order[(x, y)])},100%{{opacity:1}}}}")
        grid.append(f'<rect x="{x * CELL + 2}" y="{y * CELL + 2}" width="12" height="12" rx="3" fill="{colors[level]}" '
                    f'style="animation:e{n} {total:.2f}s step-end infinite"/>')

    snake = []
    for i in range(2 * length - 2, -1, -1):  # half-cell dots, tail first
        # dot i runs i half-steps behind the head
        delay = f"{-(total - i * STEP / 2) if i else 0:.2f}s"
        style = f"animation-delay:{delay}"
        if i >= 2 * START_LENGTH:
            n = i // 2 - START_LENGTH
            if i % 2 == 0:  # both dots of a segment share it
                css.append(f"@keyframes g{n}{{0%{{opacity:0}}{pct(eaten[n])},100%{{opacity:1}}}}")
            style = f"animation:move {total:.2f}s linear {delay} infinite,g{n} {total:.2f}s step-end infinite"
        if i:
            shade = "#22c55e" if (i // 4) % 2 else "#16a34a"
            snake.append(f'<g class="seg" style="{style}"><circle cx="8" cy="8" r="6" fill="{shade}"/></g>')
            continue
        head = ('<path class="tongue" d="M16 8H21L24 5.5M21 8L24 10.5" fill="none" stroke="#ef4444" '
                'stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="8" r="8" fill="#4ade80"/>')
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
