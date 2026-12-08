"""Turn the square snake segments into a round green snake with eyes."""
import re
import sys

SIZES = [18, 17, 16, 14.5]  # head to tail, on a 16px grid so they touch
COLORS = ["#4ade80", "#22c55e", "#22c55e", "#16a34a"]


def segment(match):
    i = int(match.group(1))
    r = SIZES[i] / 2
    body = f'<circle class="s s{i}" cx="8" cy="8" r="{r}" style="fill:{COLORS[i]}"/>'
    if i == 0:
        for x in (4.8, 11.2):
            body += f'<circle class="s s0" cx="{x}" cy="6" r="2.6" style="fill:#fff"/>'
            body += f'<circle class="s s0" cx="{x}" cy="6" r="1.3" style="fill:#111"/>'
    return body


for path in sys.argv[1:]:
    with open(path) as f:
        svg = f.read()
    parts = re.findall(r'<rect class="s s\d"[^>]*/>', svg)
    if len(parts) != len(SIZES):
        sys.exit(f"{path}: expected {len(SIZES)} segments, found {len(parts)}")
    svg = re.sub(r'<rect class="s s\d"[^>]*/>', "", svg)
    # draw tail first so the head stays on top
    shaped = "".join(segment(re.search(r"s s(\d)", p)) for p in reversed(parts))
    svg = svg.replace("</svg>", shaped + "</svg>")
    with open(path, "w") as f:
        f.write(svg)
