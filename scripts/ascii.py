"""Shared bits for the ASCII artwork: colours, the character grid and the SVG wrapper.

The font (DejaVu Sans Mono Bold, ASCII only, free to embed) is packed into each SVG,
because pictures on GitHub can't load fonts and the art only lines up in one font.
"""
import base64
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
CW, CH = 8.4, 15  # one character cell
FONT_SIZE = CW / 0.602

# One-letter colour names used by the grids.
INK = {"w": "#f3f1ee", "s": "#a9abb2", "d": "#5e5f68", "r": "#ff1a30", "m": "#c20f24", "k": "#7a0a18"}


def rows_to_svg(chars, inks, cw=CW, ch=CH, y0=0):
    """Rows of characters and matching colour letters to <text>: one per row and colour."""
    out = []
    for r, (line, ink) in enumerate(zip(chars, inks)):
        for colour in INK:
            kept = "".join(c if i == colour else " " for c, i in zip(line, ink)).rstrip()
            if text := kept.lstrip():
                x = (len(kept) - len(text)) * cw
                out.append(f'<text class="{colour}" x="{x:.5g}" y="{y0 + r * ch + ch * .78:.5g}">{escape(text, quote=False)}</text>')
    return "".join(out)


def svg(w, h, title, desc, body, css="", size=FONT_SIZE):
    font = base64.b64encode((HERE / "mono.woff2").read_bytes()).decode()
    inks = "".join(f".{k}{{fill:{v}}}" for k, v in INK.items())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title><desc id="d">{desc}</desc>
<style>@font-face{{font-family:a;src:url(data:font/woff2;base64,{font})}}
text{{font:bold {size:.3f}px a,monospace;white-space:pre}}{inks}{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="{w}" height="{h}" rx="10" fill="#050506"/>
{body}
</svg>
'''
