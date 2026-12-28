"""Draw assets/knife.svg: an ASCII knife dripping onto the name.

Needs numpy and Pillow. Run by hand after changing the art: python3 scripts/draw_knife.py
The scene is drawn as ordinary pixels, then every cell gets the character whose
shape fits it best. Cells that never change are written once; the rest are
written per frame and played like a film strip.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ascii import ASSETS, CH, CW, HERE, rows_to_svg, svg

NAME = "osakai07"
COLS, ROWS = 100, 34
W, H = 840, ROWS * CH
SECONDS, FPS = 6, 9
FRAMES = SECONDS * FPS
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
X, Y = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)

# ---- characters -----------------------------------------------------------
SUB = (4, 6)  # each cell is compared on a 4 x 6 patch


def patches(img):
    """Cut a W x H picture into cells and shrink each to SUB."""
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype("uint8")).resize((COLS * SUB[0], ROWS * SUB[1]), Image.BOX)
    a = np.asarray(im, float) / 255
    return a.reshape(ROWS, SUB[1], COLS, SUB[0]).transpose(0, 2, 1, 3).reshape(ROWS, COLS, -1)


def glyph_table():
    k = 8
    font = ImageFont.truetype(MONO, round(CW / .602 * k))
    chars = list(" .,:;'\"-_=+*#%@/\\|()<>[]{}!^~oOXY&$8")
    tab = []
    for ch in chars:
        im = Image.new("L", (round(CW * k), CH * k))
        ImageDraw.Draw(im).text((0, CH * k * .78), ch, 255, font, anchor="ls")
        im = im.filter(ImageFilter.GaussianBlur(k * .9)).resize(SUB, Image.BOX)
        tab.append(np.asarray(im, float).ravel() / 255)
    tab = np.array(tab)
    return chars, tab / tab.mean(1).max() * .86


CHARS, TABLE = glyph_table()


def to_chars(img):
    p = patches(img)
    dist = ((p[:, :, None, :] - TABLE) ** 2).sum(-1)
    pick = dist.argmin(-1)
    out = np.array(CHARS)[pick]
    out[p.mean(-1) < .035] = " "
    return out


# ---- the still parts ------------------------------------------------------
BLADE_L, TIP = 306, (812, 140)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def spine(x):
    return 45 + 95 * np.clip((x - 560) / (TIP[0] - 560), 0, 1) ** 2.1


def edge(x):
    return 210 - 70 * np.clip((x - 430) / (TIP[0] - 430), 0, 1) ** 2.4


def knife():
    img = np.zeros((H, W))
    blade = (X > BLADE_L) & (X < TIP[0]) & (Y > spine(X)) & (Y < edge(X))
    depth = (Y - spine(X)) / np.maximum(edge(X) - spine(X), 1)
    light = .36 + .18 * depth
    light = light + .5 * np.exp(-((X - Y * 1.1 - 420) / 26) ** 2) + .32 * np.exp(-((X - Y * 1.1 - 485) / 9) ** 2)
    light = np.where(depth > .8, .92, light)                       # ground edge
    light = np.where(np.abs(depth - .77) < .028, .08, light)       # line above it
    light = np.where(Y - spine(X) < 7, 1, light)                 # spine catches light
    img[blade] = light[blade]
    return img


HANDLE = r'''
  ,d8888888888888888888888888888b[##]
 d8888888888888888888888888888888[##]
 88888(  )8888888(  )8888888(  )8[##]
 88888888888888888888888888888888[##]
 88888888888888888888888888888888[##]
 Y88888P"""Y88888P"""Y8888888888P[##]
  "Y8P"      `"`       `"""""""` [##]
'''[1:-1].split("\n")
HANDLE_ROW = 3

# The name in chunky typewriter letters, nine rows tall.
LETTERS = {
    "o": ["", "", "", ".d8888b.", "888  888", "888  888", "888  888", "888  888", "'Y8888P'"],
    "s": ["", "", "", ".d88888b", "888     ", "'Y8888b.", "    '888", "     888", "Y88888P'"],
    "a": ["", "", "", ".d8888b.", "     888", ".d888888", "888  888", "888  888", "'Y888888"],
    "k": ["888     ", "888     ", "888     ", "888  88P", "888 d8P ", "88888K  ", "888 88b ", "888 '88b", "888  888"],
    "i": ["", "d8b", "Y8P", "888", "888", "888", "888", "888", "888"],
    "0": [".d8888b.", "888  888", "888  888", "888  888", "888  888", "888  888", "888  888", "888  888", "'Y8888P'"],
    "7": ["88888888", "Y8888888", "     d8P", "    d88 ", "    88P ", "   d88  ", "   88P  ", "  d88   ", "  88P   "],
}
NAME_ROW = 23


def name_grid():
    rows = ["   ".join(LETTERS[c][r].ljust(max(map(len, LETTERS[c]))) for c in NAME) for r in range(9)]
    grid = np.full((ROWS, COLS), " ")
    left = (COLS - len(rows[0])) // 2
    for r, row in enumerate(rows):
        grid[NAME_ROW + r, left:left + len(row)] = list(row)
    return grid


# ---- blood ----------------------------------------------------------------
rng = np.random.default_rng(11)


def noise(x, seed, step):
    pts = np.random.default_rng(seed).random(400)
    i = np.floor(x / step).astype(int)
    f = x / step - i
    f = f * f * (3 - 2 * f)
    return pts[i % 400] * (1 - f) + pts[(i + 1) % 400] * f


def blob(cx, cy, rx, ry):
    return ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 < 1


# where drops form along the edge: column, seconds between drops, phase, big or small
DRIPS = [(43, 6, .55, 0), (51, 6, .05, 1), (58, 3, .62, 0), (66, 6, .8, 1), (74, 3, .2, 0),
         (81, 6, .38, 1), (88, 3, .85, 0), (93, 6, .15, 1)]


def coat():
    """Blood lying on the blade: heavy near the tip, thinning toward the handle."""
    reach = smooth(400, 800, X) * .55 + .06 + .5 * (noise(X, 3, 19) - .42) + .25 * (noise(X, 5, 43) - .5)
    depth = (Y - spine(X)) / np.maximum(edge(X) - spine(X), 1)
    on = (X > 322) & (X < TIP[0]) & (depth > 1 - np.clip(reach, .05, 1)) & (depth < 1)
    for _ in range(16):  # flecks above the main stain
        cx = rng.uniform(420, 770)
        cy = spine(np.array(cx)) + rng.uniform(.1, .7) * (edge(np.array(cx)) - spine(np.array(cx)))
        on |= blob(cx, cy, rng.uniform(3, 6), rng.uniform(4, 9)) & (depth > .06) & (X < TIP[0])
    return on


def wet(t):
    """Brightness of the blood on the blade, with threads sliding down it."""
    slide = (Y / 90 - t / SECONDS * 2 + noise(X, 8, 11) * 5) % 1
    return .3 + .3 * noise(X, 9, 9) + .5 * np.exp(-((slide - .5) / .16) ** 2)


class Drops:
    """Drips and drops, placed straight on the character grid."""

    def __init__(self, solid, edge_row, land_row):
        self.solid, self.edge_row, self.land_row = solid, edge_row, land_row

    def put(self, row, col, text, ink="r"):
        for i, c in enumerate(text):
            if c != " " and 0 <= row < ROWS and 0 <= col + i < COLS:
                self.chars[row, col + i], self.ink[row, col + i] = c, ink

    def draw(self, t, chars, ink):
        self.chars, self.ink = chars, ink
        for col, period, phase, big in DRIPS:
            u = (t / period + phase) % 1
            top, land = self.edge_row[col], self.land_row[col]
            grow = smooth(0, .5, u) if u < .5 else 1 - smooth(.5, .6, u)
            reach = 1 + round(float(grow) * (4 if big else 2))
            for r in range(reach):
                self.put(top + r, col, "||" if big else "|", "r" if r else "m")
            tip = ("()" if big else "o") if grow > .35 else ("''" if big else "'")
            self.put(top + reach, col, tip)
            since = (u - .5) * period
            for s in (since, since + period):
                if s >= 0:
                    self.fall(s, col, big, top + (5 if big else 3), land)

    def fall(self, s, col, big, start, land):
        gravity = 62  # rows per second squared
        hit = math.sqrt(2 * max(land - start, 0) / gravity)
        if s < hit:
            r = start + int(gravity / 2 * s * s)
            if big:
                self.put(r - 1, col, "/\\")
                self.put(r, col, "()")
            else:
                self.put(r - 1, col, "'")
                self.put(r, col, "o")
            return
        a, mid = s - hit, col + (.5 if big else 0)
        if a < .14:
            self.put(land - 1, round(mid - 1), "\\|/")
        elif a < .28:
            self.put(land - 2, round(mid - 2), "'. .'")
            self.put(land - 1, round(mid - 3), ".     .")
        elif a < .45:
            self.put(land - 1, round(mid - 4), "'       '")
        # then it runs down the letter, and lets go of the top
        head, tail = land + a * 5.5, land + max(0, a - 1.3) * 7
        for r in range(int(tail), min(int(head) + 1, ROWS)):
            for c in range(col, col + 1 + big):
                if self.solid[r, c]:
                    self.ink[r, c] = "r"
        below = self.floor(col, land)
        if head > below and tail < below:
            self.put(below, col, "()" if big and a % 1 > .5 else "||" if big else "'" if a % 1 < .5 else "!")

    def floor(self, col, land):
        rows = np.nonzero(self.solid[:, col])[0]
        rows = rows[rows >= land]
        return rows.max() + 1 if len(rows) else ROWS


def main():
    base, film, name = knife(), coat(), name_grid()
    red = patches(film.astype(float)).mean(-1)
    solid = name != " "
    row = np.arange(ROWS)[:, None]
    land_row = np.where(solid.any(0), solid.argmax(0), ROWS + 8)
    under = row - land_row[None, :]
    soak = 1 + np.round(2.6 * noise(np.arange(COLS), 21, 2.3) ** 1.5)  # rows of each letter already red
    mid = ((np.arange(COLS) + .8) * CW).clip(0, W - 1)
    drops = Drops(solid, (edge(mid) / CH).round().astype(int), land_row)
    grids = []
    for f in range(FRAMES):
        glow = wet(f / FPS)
        img = np.where(film, .25 + .75 * glow, base)
        chars = to_chars(img)
        lum = patches(np.where(film, glow, 0)).mean(-1) / np.maximum(red, .01)
        bright = patches(img).mean(-1)
        ink = np.where(bright > .6, "w", np.where(bright > .25, "s", "d"))
        ink = np.where(red > .4, np.where(lum > .72, "r", np.where(lum > .45, "m", "k")), ink)
        chars = np.where(solid, name, chars)
        ink = np.where(solid, np.where(under < soak, np.where(under < soak - 1, "r", "m"), "w"), ink)
        for r, line in enumerate(HANDLE):
            for c, ch in enumerate(line):
                chars[HANDLE_ROW + r, c + 1] = ch
                ink[HANDLE_ROW + r, c + 1] = "w" if ch in "[]#()" else "s" if r == 0 else "d"
        drops.draw(f / FPS, chars, ink)
        ink[chars == " "] = " "
        grids.append((chars, ink))
    C = np.array([g[0] for g in grids])
    I = np.array([g[1] for g in grids])
    still = (C == C[0]).all(0) & (I == I[0]).all(0)
    body = rows_to_svg(np.where(still, C[0], " "), I[0])
    strip = "".join(f'<g transform="translate({f * W})">{rows_to_svg(np.where(still, " ", C[f]), I[f])}</g>' for f in range(FRAMES))
    css = f".film{{animation:film {SECONDS}s steps({FRAMES}) infinite}}@keyframes film{{to{{transform:translateX(-{W * FRAMES}px)}}}}"
    out = svg(W, H, NAME, "An ASCII kitchen knife drips blood onto the name osakai07.", f'{body}<g class="film">{strip}</g>', css)
    (ASSETS / "knife.svg").write_text(out)
    print(len(out) // 1024, "KB,", int((~still).sum()), "moving cells")


if __name__ == "__main__":
    main()
