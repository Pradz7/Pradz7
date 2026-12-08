"""Turn the square snake segments into a round green snake with eyes and a tongue."""
import math
import re
import sys

SIZES = [18, 17, 16, 14.5]  # head to tail, on a 16px grid so they touch
SLOWDOWN = 2  # higher is slower
COLORS = ["#4ade80", "#22c55e", "#22c55e", "#16a34a"]


def heading_css(svg):
    """CSS that turns the face toward wherever the head is moving."""
    block = re.search(r"@keyframes s0\{((?:[^{}]*\{[^{}]*\})*)\}", svg).group(1)
    duration = re.search(r"\.s\{[^}]*?(\d+ms)", svg).group(1)
    points = []
    for selectors, x, y in re.findall(r"([\d.%,]+)\{transform:translate\((-?[\d.]+)px,\s*(-?[\d.]+)px\)\}", block):
        points += [(float(t.rstrip("%")), float(x), float(y)) for t in selectors.split(",")]
    points.sort()
    frames, angle = [], 0
    for (t0, x0, y0), (t1, x1, y1) in zip(points, points[1:]):
        if (x0, y0) != (x1, y1):
            target = math.degrees(math.atan2(y1 - y0, x1 - x0))
            angle += (target - angle + 180) % 360 - 180  # shortest turn
        frames.append(f"{t0:.2f}%,{max(t0, t1 - 0.01):.2f}%{{transform:rotate({angle:.0f}deg)}}")
    return (f"@keyframes face{{{''.join(frames)}}}"
            f".face{{transform-origin:8px 8px;animation:face {duration} linear infinite}}"
            "@keyframes flick{0%,55%,100%{opacity:1}60%,95%{opacity:0}}"
            ".tongue{animation:flick 700ms steps(1) infinite}"
            "@keyframes blink{0%,92%{opacity:0}93%,100%{opacity:1}}"
            ".lid{opacity:0;animation:blink 3s steps(1) infinite}")


def segment(match):
    i = int(match.group(1))
    r = SIZES[i] / 2
    cls = f' class="s s{i}"' if i else ""
    body = f'<circle{cls} cx="8" cy="8" r="{r}" style="fill:{COLORS[i]}"/>'
    if i == 0:
        # drawn facing right; .face rotates it with the direction of travel
        face = ('<path class="tongue" d="M16 8H21L24 5.5M21 8L24 10.5" '
                'style="fill:none;stroke:#ef4444;stroke-width:1.6;stroke-linecap:round"/>')
        face += body
        for y in (4.8, 11.2):
            face += f'<circle cx="10" cy="{y}" r="2.6" style="fill:#fff"/>'
            face += f'<circle cx="10.8" cy="{y}" r="1.3" style="fill:#111"/>'
            face += (f'<g class="lid"><circle cx="10" cy="{y}" r="2.8" style="fill:{COLORS[0]}"/>'
                     f'<path d="M10 {y - 2.3:.1f}V{y + 2.3:.1f}" style="stroke:#111;stroke-width:1.2;stroke-linecap:round"/></g>')
        return f'<g class="s s0"><g class="face">{face}</g></g>'
    return body


for path in sys.argv[1:]:
    with open(path) as f:
        svg = f.read()
    svg = re.sub(r"(\d+)ms", lambda m: f"{int(m.group(1)) * SLOWDOWN}ms", svg)
    parts = re.findall(r'<rect class="s s\d"[^>]*/>', svg)
    if len(parts) != len(SIZES):
        sys.exit(f"{path}: expected {len(SIZES)} segments, found {len(parts)}")
    svg = re.sub(r'<rect class="s s\d"[^>]*/>', "", svg)
    # draw tail first so the head stays on top
    shaped = "".join(segment(re.search(r"s s(\d)", p)) for p in reversed(parts))
    svg = svg.replace("</svg>", f"<style>{heading_css(svg)}</style>{shaped}</svg>")
    with open(path, "w") as f:
        f.write(svg)
