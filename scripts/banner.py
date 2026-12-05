"""Build profile/banner.svg.

The drawing on the right is the Jal Mahal, Jaipur's palace in the middle of
Man Sagar lake, built from the same rounded squares GitHub uses for its
contribution graph. The palace is sandstone; its reflection and the Aravalli
hills behind it are drawn in the contribution-graph teals.

Run once after editing the text below:
    python3 scripts/banner.py
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from theme import (
    AMBER, FONT_STACK, IVORY, LEVEL_0, LEVEL_1, LEVEL_2, LEVEL_3, LEVEL_4,
    MIST, NIGHT, SANDS, esc, font_face_css,
)

# ---- Edit your text here -------------------------------------------------
NAME = "Mohd. Javed"
ROLE = "Senior Frontend & Product Engineer"
PITCH = [
    "16+ years turning product ideas into interfaces:",
    "Figma flows, React and Gutenberg UI, WordPress products.",
]
STATUS = "Jaipur, the Pink City. Building WordPress products at MetaGauss."
# --------------------------------------------------------------------------

W, H = 1200, 380
CELL, GAP = 9, 3
P = CELL + GAP
COLS = 44
ORIGIN_X = W - 40 - COLS * P + GAP
WATER_Y = 236                 # top of the water; palace rows stack upwards from here
SKY_ROWS = 16                 # rows above the water
REFLECT_ROWS = 10             # rows below the water


def palace() -> dict[tuple[int, int], str]:
    """{(row, col): kind}, row 0 sits on the water. kinds: wall, cornice, window, lamp, dome."""
    c: dict[tuple[int, int], str] = {}

    def fill(r0, r1, c0, c1, kind="wall"):
        for r in range(r0, r1 + 1):
            for col in range(c0, c1 + 1):
                c[(r, col)] = kind

    # Main block, four storeys above water, cornice on top.
    fill(0, 6, 5, 38)
    fill(6, 6, 4, 39, "cornice")
    # Arched windows: two cells wide, three tall, in bays of four.
    for col0 in range(7, 37, 4):
        if col0 in (19, 23):          # leave the central bay solid for the gate
            continue
        for r in (1, 2, 3):
            for col in (col0, col0 + 1):
                c[(r, col)] = "window"
    # Gate in the middle.
    fill(0, 3, 20, 23, "window")
    fill(4, 4, 21, 22, "window")
    # Parapet merlons between the pavilions.
    for col in list(range(10, 18, 2)) + list(range(27, 35, 2)):
        c[(7, col)] = "wall"
    # Corner chhatris: pillars, a cornice, then a dome.
    for x0 in (4, 34):
        for r in (7, 8):
            for col in (x0, x0 + 2, x0 + 4):
                c[(r, col)] = "wall"
        fill(9, 9, x0, x0 + 4, "cornice")
        fill(10, 10, x0 + 1, x0 + 3, "dome")
        c[(11, x0 + 2)] = "dome"
    # Central pavilion with its larger dome.
    fill(7, 9, 18, 25)
    for col in (20, 23):
        c[(8, col)] = "window"
    fill(10, 10, 17, 26, "cornice")
    fill(11, 11, 19, 24, "dome")
    fill(12, 12, 20, 23, "dome")
    fill(13, 13, 21, 22, "dome")
    c[(14, 21)] = "dome"
    # A handful of lit windows.
    rng = random.Random(1699)
    windows = [k for k, v in c.items() if v == "window" and not (20 <= k[1] <= 23 and k[0] <= 4)]
    for key in rng.sample(windows, 9):
        c[key] = "lamp"
    return c


def hills() -> set[tuple[int, int]]:
    """Low Aravalli ridge behind the palace."""
    out = set()
    for col in range(COLS):
        h = 5 + 2.6 * math.sin(col / 6 + 0.4) + 1.6 * math.sin(col / 2.9 + 2.0)
        for r in range(int(round(h))):
            out.add((r, col))
    return out


def sand(kind: str, row: int, col: int, rng: random.Random) -> str:
    if kind == "cornice":
        return SANDS[3]
    if kind == "dome":
        return SANDS[2] if (row + col) % 3 else SANDS[3]
    x = rng.random() * 0.6 + (row / 14) * 0.3 + (1 - abs(col - 21.5) / 22) * 0.25
    return SANDS[3] if x > 0.85 else SANDS[2] if x > 0.6 else SANDS[1] if x > 0.35 else SANDS[0]


def teal_for(colour: str) -> str:
    """The water turns sandstone into teal of a matching brightness."""
    return {SANDS[0]: LEVEL_1, SANDS[1]: LEVEL_2, SANDS[2]: LEVEL_3, SANDS[3]: LEVEL_4}.get(colour, LEVEL_1)


def rect(x, y, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{fill}"{extra}/>'


def build() -> str:
    rng = random.Random(1734)
    pal = palace()
    hill = hills()

    sky_rows, reflect_rows, lamps = [], [], []
    colours: dict[tuple[int, int], str] = {}

    for row in range(SKY_ROWS):
        y = WATER_Y - (row + 1) * P + GAP
        rects = []
        for col in range(COLS):
            x = ORIGIN_X + col * P
            kind = pal.get((row, col))
            if kind in ("window",):
                colour = "#0B141C"
            elif kind == "lamp":
                colour = AMBER
                lamps.append(rect(x, y, AMBER, f' class="lamp" style="animation-delay:{2 + rng.uniform(0, 4):.2f}s"'))
            elif kind:
                colour = sand(kind, row, col, rng)
            elif (row, col) in hill:
                colour = LEVEL_0 if rng.random() < 0.75 else LEVEL_1
            else:
                continue
            colours[(row, col)] = colour
            if kind != "lamp":
                rects.append(rect(x, y, colour))
        if rects:
            sky_rows.append(f'<g class="row" style="animation-delay:{row * 0.07:.2f}s">{"".join(rects)}</g>')

    # Reflection: mirrored, cooled to teal, broken up by ripples, fading with depth.
    for depth in range(REFLECT_ROWS):
        src = depth
        y = WATER_Y + 4 + depth * P
        shift = int(round(math.sin(depth * 1.3) * 0.8))
        rects = []
        for col in range(COLS):
            colour = colours.get((src, col))
            if not colour or rng.random() < 0.12 + depth * 0.04:
                continue
            x = ORIGIN_X + (col + shift) * P
            if not (ORIGIN_X <= x <= ORIGIN_X + (COLS - 1) * P):
                continue
            fill = AMBER if colour == AMBER else ("#0B141C" if colour == "#0B141C" else teal_for(colour))
            if colour in (LEVEL_0, LEVEL_1):
                fill = LEVEL_0
            rects.append(rect(x, y, fill))
        opacity = max(0.12, 0.62 - depth * 0.055)
        reflect_rows.append(
            f'<g class="ripple" opacity="{opacity:.2f}" style="animation-delay:{1.4 + depth * 0.18:.2f}s">{"".join(rects)}</g>'
        )

    span = COLS * P - GAP
    glow_cx = ORIGIN_X + span / 2
    left = 64
    pitch = "".join(
        f'<text x="{left}" y="{250 + i * 30}" class="pitch">{esc(t)}</text>' for i, t in enumerate(PITCH)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title desc">
<title id="title">{esc(NAME)}, {esc(ROLE)}</title>
<desc id="desc">{esc(' '.join(PITCH))} {esc(STATUS)} Illustration: the Jal Mahal in Jaipur and its reflection, drawn as a contribution graph.</desc>
<style>
{font_face_css()}
text{{font-family:{FONT_STACK}}}
.name{{font-size:60px;font-weight:700;fill:{IVORY};letter-spacing:-1px}}
.role{{font-size:26px;font-weight:400;fill:{LEVEL_4}}}
.pitch{{font-size:18px;font-weight:400;fill:{MIST}}}
.status{{font-size:15px;font-weight:400;fill:{IVORY};opacity:.82}}
.row{{animation:rise .6s cubic-bezier(.2,.7,.2,1) both}}
.ripple{{animation:shimmer 4.5s ease-in-out infinite alternate}}
.lamp{{animation:flicker 5s ease-in-out infinite alternate}}
.dot{{animation:pulse 2.4s ease-in-out infinite}}
@keyframes rise{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
@keyframes shimmer{{0%{{transform:translateX(0)}}100%{{transform:translateX(3px)}}}}
@keyframes flicker{{0%,60%{{opacity:1}}80%{{opacity:.55}}100%{{opacity:.9}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{.row,.ripple,.lamp,.dot{{animation:none}}}}
</style>
<defs>
<radialGradient id="dusk" cx="{glow_cx / W:.3f}" cy="0.62" r="0.5">
<stop offset="0" stop-color="{AMBER}" stop-opacity=".13"/>
<stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
</radialGradient>
<linearGradient id="lake" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{LEVEL_2}" stop-opacity=".16"/>
<stop offset="1" stop-color="{LEVEL_2}" stop-opacity="0"/>
</linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="18" fill="{NIGHT}"/>
<rect width="{W}" height="{H}" rx="18" fill="url(#dusk)"/>
<rect x="{ORIGIN_X - 20}" y="{WATER_Y + 1}" width="{span + 40}" height="{H - WATER_Y - 22}" fill="url(#lake)"/>
<g>{"".join(sky_rows)}</g>
<g>{"".join(lamps)}</g>
<rect x="{ORIGIN_X - 20}" y="{WATER_Y + 1}" width="{span + 40}" height="1.5" rx="1" fill="{LEVEL_3}" opacity=".55"/>
<g>{"".join(reflect_rows)}</g>
<text x="{left}" y="142" class="name">{esc(NAME)}</text>
<text x="{left}" y="190" class="role">{esc(ROLE)}</text>
{pitch}
<circle class="dot" cx="{left + 6}" cy="{H - 50}" r="5" fill="{AMBER}"/>
<text x="{left + 22}" y="{H - 45}" class="status">{esc(STATUS)}</text>
</svg>
"""


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "profile" / "banner.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.1f} KB)")
