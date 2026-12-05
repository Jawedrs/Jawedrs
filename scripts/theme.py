"""Shared look for every SVG on the profile.

Palette: Jal Mahal at dusk. Deep lake-blue sky, teal water, the warm
sandstone of the palace, and amber lamps in its windows.

Font: Poppins (SIL OFL 1.1, see fonts/OFL.txt), subset to Basic Latin and
embedded as base64. GitHub serves README images through a proxy that blocks
external requests, so an embedded font is the only way to get the same
typography for every viewer.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

FONT_DIR = Path(__file__).resolve().parent / "fonts"

NIGHT = "#0F1B26"      # background
NIGHT_2 = "#172A38"    # panels, rules
LEVEL_0 = "#1C3040"    # empty cell
LEVEL_1 = "#1D4B58"
LEVEL_2 = "#21707A"
LEVEL_3 = "#2BA39C"    # lake teal
LEVEL_4 = "#6FD6C3"    # bright teal
SAND_1 = "#6E5034"
SAND_2 = "#A2743F"
SAND_3 = "#D49F5B"     # sandstone
SAND_4 = "#F1CB8A"
AMBER = "#F5B13D"      # lamp glow, the one highlight per graphic
IVORY = "#F4EFE6"      # primary text
MIST = "#93AEBB"       # secondary text

LEVELS = [LEVEL_0, LEVEL_1, LEVEL_2, LEVEL_3, LEVEL_4]
SANDS = [SAND_1, SAND_2, SAND_3, SAND_4]

FONT_STACK = "'Poppins', 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"


@lru_cache(maxsize=None)
def _font_b64(weight: int) -> str:
    # Stored as base64 text so the fonts can be edited and pushed like any other file.
    text = (FONT_DIR / f"poppins-{weight}.woff.b64").read_text(encoding="ascii")
    return "".join(text.split())


def font_face_css() -> str:
    """@font-face rules with the fonts inlined as data URIs."""
    return "".join(
        "@font-face{font-family:'Poppins';font-style:normal;"
        f"font-weight:{w};src:url(data:font/woff;base64,{_font_b64(w)}) format('woff');}}"
        for w in (400, 700)
    )


def esc(text: str) -> str:
    """Escape text for SVG."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
