#!/usr/bin/env python3
"""Fine-pixel version of the Chubby Mouse (twice the pixel density of the original sprite)
and forest-scene stickers drawn at the same density.

The mouse keeps the original silhouette: a goblet-shaped head that narrows to a snout
with a pink nose at the tip, two round ears on the top corners, a small slim body,
thin arms, tiny feet and a thin curly tail. All parts are built from simple shapes and
layered back to front; every part gets its own 1-pixel outline, so overlaps make the
internal lines (chin, arms, feet) the way the original does.

    python3 make_hd.py <out_dir> [--sheet <png>]
"""
import math, os, sys, random
from PIL import Image


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


OUT, BODY, LIGHT, PINK = rgb('#1b1b1d'), rgb('#8d8d8d'), rgb('#b4b4b6'), rgb('#d6c4c4')
SHADE = rgb('#7d7d80')
WHITE = rgb('#ffffff')
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


# ---------------------------------------------------------------- raster helpers
def disc(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    return {(x, y) for x in range(int(cx - rx) - 1, int(cx + rx) + 2)
            for y in range(int(cy - ry) - 1, int(cy + ry) + 2)
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}


def capsule(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1e-9
    out = set()
    for x in range(int(min(x0, x1) - r) - 1, int(max(x0, x1) + r) + 2):
        for y in range(int(min(y0, y1) - r) - 1, int(max(y0, y1) + r) + 2):
            px, py = x + 0.5, y + 0.5
            t = max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L2))
            if (px - x0 - t * dx) ** 2 + (py - y0 - t * dy) ** 2 <= r * r:
                out.add((x, y))
    return out


def poly_line(pts, closed=False):
    """1-pixel 8-connected polyline through float points."""
    out = []
    seq = pts + ([pts[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            p = (int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t)))
            if not out or out[-1] != p:
                out.append(p)
    # drop corner pixels that make the line 4-connected-thick
    clean = []
    for p in out:
        if clean and max(abs(p[0] - clean[-1][0]), abs(p[1] - clean[-1][1])) > 1:
            # fill any jump so the line never breaks
            q = clean[-1]
            while max(abs(p[0] - q[0]), abs(p[1] - q[1])) > 1:
                q = (q[0] + (p[0] > q[0]) - (p[0] < q[0]), q[1] + (p[1] > q[1]) - (p[1] < q[1]))
                clean.append(q)
        if len(clean) >= 2:
            a = clean[-2]
            if abs(a[0] - p[0]) == 1 and abs(a[1] - p[1]) == 1:
                clean[-1] = p      # replace the L-corner pixel with the diagonal step
                continue
        if not clean or clean[-1] != p:
            clean.append(p)
    return clean


def bezier(pts, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        q = list(pts)
        while len(q) > 1:
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
        out.append(q[0])
    return out


def outline_of(cells):
    return {(x + dx, y + dy) for (x, y) in cells for dx, dy in N4} - cells


class Layer:
    """Back-to-front compositor: each part is painted with its own outline."""

    def __init__(self):
        self.px = {}

    def part(self, cells, fill, line=OUT, skip_edge=()):
        cells = set(cells)
        for q in outline_of(cells):
            if q not in skip_edge:
                self.px[q] = line
        for q in cells:
            self.px[q] = fill(q) if callable(fill) else fill
        return cells

    def put(self, pts, c):
        for p in pts:
            self.px[p] = c


# ---------------------------------------------------------------- the mouse
def head_cells(cx, top):
    """Goblet head: a wide crown with softened corners, straight-ish cheeks, then a taper to the snout."""
    cells = set()
    for y in range(top, top + 26):
        t = y - top
        if t < 9:
            w = 17.5
            if t < 3: w -= (3 - t) ** 1.6 * 0.9   # round the crown corners
        elif t < 22:
            w = 17.5 - (t - 9) / 13 * 13.0       # taper down to the snout
        else:
            w = 4.5 - (t - 22) * 0.6
        for x in range(int(math.floor(cx - w)), int(math.ceil(cx + w))):
            if abs(x + 0.5 - cx) <= w:
                cells.add((x, y))
    return cells


EYES = ('dot', 'happy', 'closed', 'wide', 'sad', 'tired', 'wink')


def draw_eyes(L, cx, ey, kind):
    for side in (-1, 1):
        ex = cx + side * 8          # eye columns: cx-9..cx-8 and cx+7..cx+8
        x0 = int(ex) - 1
        k = kind if not (kind == 'wink' and side == 1) else 'happy'
        if k == 'dot' or k == 'wink':
            L.put([(x, y) for x in (x0, x0 + 1) for y in range(ey, ey + 4)], OUT)
        elif k == 'happy':      # ^ ^
            L.put([(x0 - 1, ey + 2), (x0, ey + 1), (x0 + 1, ey + 1), (x0 + 2, ey + 2)], OUT)
        elif k == 'closed':     # u u (sleeping)
            L.put([(x0 - 1, ey + 2), (x0, ey + 3), (x0 + 1, ey + 3), (x0 + 2, ey + 2)], OUT)
        elif k == 'tired':
            L.put([(x0 - 1, ey + 2), (x0, ey + 2), (x0 + 1, ey + 2), (x0 + 2, ey + 2)], OUT)
            L.put([(x0, ey + 3), (x0 + 1, ey + 3)], OUT)
        elif k == 'sad':        # droopy brows + dots
            L.put([(x, y) for x in (x0, x0 + 1) for y in range(ey + 1, ey + 4)], OUT)
            br = [(x0 - 1, ey - 1), (x0, ey - 2), (x0 + 1, ey - 2), (x0 + 2, ey - 3)] if side < 0 else \
                 [(x0 + 2, ey - 1), (x0 + 1, ey - 2), (x0, ey - 2), (x0 - 1, ey - 3)]
            L.put(br, OUT)
        elif k == 'wide':       # big white eyes with pupils
            ring = disc(ex, ey + 2, 3.2)
            L.part(ring, WHITE)
            L.put([(x0, ey + 1), (x0 + 1, ey + 1), (x0, ey + 2), (x0 + 1, ey + 2)], OUT)


def mouse(pose='stand', eyes='dot', cx=40, top=14, tail=True, blush=False):
    """Return {pixel: colour} for the fine mouse.

    pose: stand | wave | hold | cheer | hug | run
    The head spans top..top+25, the body sits under it and the feet end near top+49.
    """
    L = Layer()
    by = top + 25            # chin / neck row
    # tail first (behind everything): a thin curl to the right like the original
    if tail:
        if pose == 'run':
            pts = bezier([(cx - 8, by + 18), (cx - 16, by + 20), (cx - 20, by + 14), (cx - 26, by + 16)])
        else:
            pts = bezier([(cx + 7, by + 20), (cx + 15, by + 23), (cx + 23, by + 21), (cx + 24, by + 15), (cx + 20, by + 14)])
        L.put(poly_line(pts), OUT)
    # ears behind the head
    for side in (-1, 1):
        ecx, ecy = cx + side * 15.5, top + 1.5
        L.part(disc(ecx, ecy, 5.6), BODY)
        L.put(disc(ecx + side * 0.2, ecy + 0.4, 3.4), LIGHT)
    # body
    body = set()
    for y in range(by + 2, by + 19):
        t = y - by - 2
        w = 5.0 + min(t, 6) * 0.55          # widening shoulders -> round tummy
        if t > 13: w -= (t - 13) * 0.9
        for x in range(int(cx - w) - 1, int(cx + w) + 2):
            if abs(x + 0.5 - cx) <= w: body.add((x, y))
    L.part(body, BODY)
    L.put(disc(cx, by + 12.5, 4.0, 4.6) & body, LIGHT)
    # feet
    feet_y = by + 19
    if pose == 'run':
        L.part(disc(cx - 8, feet_y - 1, 3.6, 2.0), BODY)
        L.part(disc(cx + 9, feet_y - 3, 3.6, 2.0), BODY)
    else:
        for side in (-1, 1):
            L.part(disc(cx + side * 5, feet_y, 3.6, 2.1), BODY)
    # arms (in front of the body)
    sh = by + 5
    arms = {
        'stand': [((cx - 6, sh), (cx - 7.5, sh + 8)), ((cx + 6, sh), (cx + 7.5, sh + 8))],
        'wave':  [((cx - 6, sh), (cx - 7.5, sh + 8)), ((cx + 7, sh), (cx + 14, sh - 6))],
        'hold':  [((cx - 7, sh), (cx - 3, sh + 7)), ((cx + 7, sh), (cx + 3, sh + 7))],
        'hug':   [((cx - 7, sh), (cx - 2, sh + 6)), ((cx + 7, sh), (cx + 2, sh + 6))],
        'cheer': [((cx - 7, sh), (cx - 15, sh - 8)), ((cx + 7, sh), (cx + 15, sh - 8))],
        'run':   [((cx - 7, sh), (cx - 13, sh + 3)), ((cx + 7, sh), (cx + 12, sh - 4))],
    }[pose]
    for p0, p1 in arms:
        L.part(capsule(p0, p1, 1.9), BODY)
    # head on top
    head = L.part(head_cells(cx, top), BODY)
    # pink nose at the tip of the snout, poking just below the chin
    nose = disc(cx, by + 1.2, 2.6, 1.9)
    L.part(nose, PINK)
    draw_eyes(L, cx, top + 10, eyes)
    if blush:
        for side in (-1, 1):
            x0 = cx + side * 10 - 1
            L.put([(x0, top + 15), (x0 + 1, top + 15)], rgb('#e6a3ad'))
    return L.px


# ---------------------------------------------------------------- scenes (80x80, shown at 3x = 240)
S = 80
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def pick(pal, v, x, y, dither=0.55):
    v = min(max(v, 0.0), 1.0) * (len(pal) - 1)
    i = int(v)
    if i < len(pal) - 1 and v - i > 0.5 + dither * ((BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5):
        i += 1
    return pal[i]


def mix(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def hnoise(x, y, seed=0):
    h = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xffffffff
    h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535


def snoise(x, y, sx, sy, seed=0):
    """Smooth value noise."""
    fx, fy = x / sx, y / sy
    x0, y0 = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b = hnoise(x0, y0, seed), hnoise(x0 + 1, y0, seed)
    c, d = hnoise(x0, y0 + 1, seed), hnoise(x0 + 1, y0 + 1, seed)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


BARK = [rgb(h) for h in ('#3e2817', '#56381f', '#6e4a2a', '#875d35', '#a07142', '#b98953')]
HOLLOW = [rgb(h) for h in ('#1f140c', '#2b1c11', '#3a2616', '#4a321d')]
DIRT = [rgb(h) for h in ('#6e4c2c', '#875f37', '#a07444', '#b88a54', '#cda26a')]
LEAF = [rgb(h) for h in ('#1f3a1c', '#2c5126', '#3c6a2f', '#548a3a', '#74a84a', '#9cc65e')]
WARM = rgb('#ffcf6a')


def grass_edge(px, seed, y_of_x, density=0.55):
    rnd = random.Random(seed)
    for x in range(S):
        if rnd.random() < density:
            h = rnd.choice((2, 3, 3, 4, 5))
            lean = rnd.choice((-1, 0, 0, 1))
            for k in range(h):
                xx = x + (lean if k >= h - 2 else 0)
                yy = y_of_x(x) - k
                if 0 <= xx < S and 0 <= yy < S:
                    px[(xx, yy)] = LEAF[min(5, 2 + k)] if k else LEAF[2]


def mushroom(px, x, y, r=2):
    cap = disc(x + 0.5, y, r + 0.6, r * 0.75)
    cap = {(a, b) for a, b in cap if b <= y}
    for q in outline_of(cap):
        if q[1] <= y + 1: px[q] = OUT
    for q in cap: px[q] = rgb('#d8453a') if q[1] < y else rgb('#a8322b')
    for q in ((x - 1, y - 1), (x + 1, y - 2)):
        if q in cap: px[q] = rgb('#f6efe2')
    for k in range(1, r + 1):
        px[(x, y + k)] = rgb('#efe3c8'); px[(x + 1, y + k)] = rgb('#d9caa8')
        px[(x - 1, y + k)] = OUT; px[(x + 2, y + k)] = OUT
    px[(x, y + r + 1)] = OUT; px[(x + 1, y + r + 1)] = OUT


def flower(px, x, y, c):
    for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)): px[q] = c
    px[(x, y)] = rgb('#f2d54a') if c != rgb('#f2d54a') else rgb('#ffffff')
    px[(x, y + 2)] = LEAF[3]


def lantern(px, x, y, glow=True):
    if glow:
        for (gx, gy) in list(px):
            d = math.hypot(gx - x - 1, gy - y - 3)
            if d < 18:
                px[(gx, gy)] = mix(px[(gx, gy)], WARM, 0.5 * (1 - d / 18) ** 1.4)
    for k in range(-6, 0): px[(x + 1, y + k)] = rgb('#3a3a3c')
    body = {(a, b) for a in range(x - 1, x + 4) for b in range(y, y + 7)}
    for q in outline_of(body): px[q] = rgb('#2a2a2c')
    for q in body: px[q] = rgb('#55555a')
    for a in range(x, x + 3):
        for b in range(y + 1, y + 6): px[(a, b)] = rgb('#ffd66e') if (a, b) != (x + 1, y + 3) else rgb('#fff4c2')
    for a in range(x - 2, x + 5): px[(a, y - 1)] = rgb('#2a2a2c')
    px[(x + 1, y - 2)] = rgb('#2a2a2c')


def scene_hollow(seed=1, lamp=True, shrooms=True):
    """Inside a big tree hollow: bark walls, a dark arched hole behind, moss, dirt floor."""
    px = {}
    FLOOR = 58
    for y in range(S):
        for x in range(S):
            # bark: vertical grain, lit a little from the left
            g = snoise(x, y, 2.2, 14, seed) * 0.55 + snoise(x, y, 6, 30, seed + 1) * 0.45
            v = 0.25 + 0.55 * g + 0.15 * (1 - abs(x - 40) / 40)
            px[(x, y)] = pick(BARK, v, x, y)
    # the hollow: an arch, darkest at the back
    for y in range(6, FLOOR + 1):
        for x in range(S):
            ax, ay = (x + 0.5 - 40) / 27, (y + 0.5 - 40) / 32
            if y > 40: ay = 0
            d = ax * ax + ay * ay
            if d <= 1:
                v = 0.15 + 0.85 * d ** 2 + (snoise(x, y, 3, 5, seed + 2) - 0.5) * 0.25
                px[(x, y)] = pick(HOLLOW, v, x, y)
    # a lighter rim of bark around the opening
    rim = set()
    for y in range(4, FLOOR + 1):
        for x in range(S):
            ax, ay = (x + 0.5 - 40) / 29, (y + 0.5 - 40) / 34
            if y > 40: ay = 0
            if 0.86 < ax * ax + ay * ay <= 1.0:
                rim.add((x, y))
    for (x, y) in rim:
        px[(x, y)] = BARK[4] if x < 40 else BARK[2]
    # dirt floor with a worn path
    for y in range(FLOOR, S):
        for x in range(S):
            v = 0.45 + 0.35 * snoise(x, y, 5, 2, seed + 3) - 0.25 * abs(x - 40) / 40 + (y - FLOOR) * 0.01
            px[(x, y)] = pick(DIRT, v, x, y)
    rnd = random.Random(seed)
    for _ in range(14):  # pebbles
        x, y = rnd.randrange(4, 76), rnd.randrange(FLOOR + 2, 79)
        px[(x, y)] = DIRT[4]; px[(x + 1, y)] = DIRT[1]
    # moss and grass along the edges, leaves hanging over the top corners
    grass_edge(px, seed + 4, lambda x: FLOOR + (2 if 18 < x < 62 else 0) + (3 if x < 8 or x > 72 else 0), 0.45)
    for (cx, cy, r) in ((4, 4, 9), (76, 3, 10), (12, 0, 6), (66, 0, 6), (0, 22, 5), (80, 30, 5)):
        for (x, y) in disc(cx, cy, r, r * 0.8):
            if 0 <= x < S and 0 <= y < S:
                v = 0.35 + 0.55 * snoise(x, y, 2, 2, seed + 5) - 0.2 * math.hypot(x - cx, y - cy) / r
                px[(x, y)] = pick(LEAF, v + (0.15 if x < cx and y < cy else 0), x, y)
    for (x0, y0, n) in ((15, 2, 9), (63, 3, 7)):  # dangling vine
        for k in range(n):
            x = x0 + (1 if k % 6 in (2, 3, 4) else 0)
            px[(x, y0 + k)] = LEAF[2]
            if k % 3 == 1: px[(x + 1, y0 + k)] = LEAF[4]; px[(x - 1, y0 + k + 1)] = LEAF[3]
    # floor dressing
    for x in range(S):  # grass lines the far edges of the floor
        for y in range(FLOOR + 6, S):
            if (x < 10 or x > 70) and snoise(x, y, 2, 2, seed + 6) > 0.55:
                px[(x, y)] = pick(LEAF, 0.55 + 0.3 * snoise(x, y, 1, 1, seed + 7), x, y)
    flower(px, 9, 66, rgb('#f2d54a')); flower(px, 71, 70, rgb('#f6f2e4'))
    if shrooms:
        mushroom(px, 66, 60, 2); mushroom(px, 72, 63, 1)
    if lamp:
        lantern(px, 9, 20)
    return px


def scene_clearing(seed=2):
    """A soft green forest clearing: trunks either side, glowing leafy light behind."""
    px = {}
    FLOOR = 58
    GLOW = [rgb(h) for h in ('#4f7a45', '#6a9459', '#86ad6e', '#a2c487', '#bdd8a2', '#d6e9bd')]
    for y in range(S):
        for x in range(S):
            d = math.hypot((x - 40) / 40, (y - 30) / 34)
            v = 1 - d * 0.9 + (snoise(x, y, 3, 3, seed) - 0.5) * 0.25
            px[(x, y)] = pick(GLOW, v, x, y)
    for (x0, x1, sd) in ((-2, 12, 1), (70, 82, 2), (14, 18, 3), (62, 66, 4)):
        far = x1 - x0 < 6
        for y in range(S):
            for x in range(x0, x1):
                if 0 <= x < S:
                    g = snoise(x, y, 1.6, 9, seed + sd)
                    v = (0.3 if far else 0.2) + 0.5 * g + 0.25 * (x - x0) / (x1 - x0) * (1 if x0 > 40 else -1) + (0.25 if x0 < 40 else 0)
                    c = pick(BARK, v, x, y)
                    px[(x, y)] = mix(c, GLOW[3], 0.45) if far else c
    for (cx, cy, r) in ((8, 2, 14), (72, 0, 14), (40, -6, 14), (24, -2, 9), (56, -3, 9)):
        for (x, y) in disc(cx, cy, r, r * 0.7):
            if 0 <= x < S and 0 <= y < S:
                v = 0.25 + 0.6 * snoise(x, y, 2, 2, seed + 9) + 0.2 * (cy - y) / r
                px[(x, y)] = pick(LEAF, v, x, y)
    for y in range(FLOOR, S):
        for x in range(S):
            v = 0.5 + 0.3 * snoise(x, y, 5, 2, seed + 3) - 0.3 * abs(x - 40) / 40
            if abs(x - 40) > 18 + (y - FLOOR) * 0.8 and snoise(x, y, 2, 2, seed + 4) > 0.35:
                px[(x, y)] = pick(LEAF, 0.4 + 0.4 * snoise(x, y, 1, 1, seed), x, y)
            else:
                px[(x, y)] = pick(DIRT, v, x, y)
    grass_edge(px, seed + 5, lambda x: FLOOR + (1 if 22 < x < 58 else 0), 0.6)
    mushroom(px, 8, 61, 2); mushroom(px, 70, 64, 2); mushroom(px, 74, 66, 1)
    flower(px, 16, 70, rgb('#f2d54a')); flower(px, 62, 74, rgb('#f6f2e4'))
    return px


def tree(px, cx, base, w, pal_v, tint, t_amt, seed):
    """A trunk that flares into roots at the base, slightly lit from the left."""
    for y in range(-2, base + 1):
        flare = max(0, (y - base + 6)) * 0.5
        half = w / 2 + flare
        for x in range(int(cx - half), int(cx + half) + 1):
            if 0 <= x < S and 0 <= y < S:
                u = (x + 0.5 - cx) / max(half, 0.5)
                v = pal_v + 0.3 * (-u) + 0.35 * (snoise(x, y, 1.4, 7, seed) - 0.5)
                px[(x, y)] = mix(pick(BARK, v, x, y), tint, t_amt)


def scene_rain(frame=0, seed=3):
    """Rain in a misty forest: three layers of trees fading into fog, mossy ground and a puddle."""
    px = {}
    FLOOR = 58
    FOG = [rgb(h) for h in ('#3d5650', '#4b665f', '#5b766e', '#6d877f', '#82998f')]
    for y in range(S):
        for x in range(S):
            v = 0.3 + 0.55 * (y / S) ** 0.8 + (snoise(x, y, 6, 3, seed) - 0.5) * 0.2
            px[(x, y)] = pick(FOG, v, x, y)
    fogc = rgb('#7e958c')
    # far layer: pale thin trunks
    for cx, w, sd in ((10, 2, 1), (27, 2, 2), (50, 3, 3), (66, 2, 4), (36, 1, 5)):
        tree(px, cx, FLOOR - 2, w, 0.4, fogc, 0.62, sd)
    for (cx, cy, r) in ((16, 4, 13), (44, 0, 15), (70, 6, 12)):
        for (x, y) in disc(cx, cy, r, r * 0.6):
            if 0 <= x < S and 0 <= y < S:
                px[(x, y)] = mix(pick(LEAF, 0.3 + 0.4 * snoise(x, y, 2, 2, seed + 3), x, y), fogc, 0.55)
    # mid layer
    for cx, w, sd in ((19, 4, 6), (60, 5, 7)):
        tree(px, cx, FLOOR, w, 0.35, fogc, 0.32, sd)
    # near layer at the edges, dark and crisp
    for cx, w, sd in ((2, 8, 8), (78, 9, 9)):
        tree(px, cx, FLOOR + 3, w, 0.3, fogc, 0.0, sd)
    for (cx, cy, r) in ((2, -2, 14), (78, -3, 15)):
        for (x, y) in disc(cx, cy, r, r * 0.75):
            if 0 <= x < S and 0 <= y < S:
                px[(x, y)] = pick(LEAF, 0.2 + 0.55 * snoise(x, y, 2, 2, seed + 4) + 0.15 * (y < cy), x, y)
    # wet mossy ground and a puddle reflecting the fog
    for y in range(FLOOR, S):
        for x in range(S):
            px[(x, y)] = pick(LEAF, 0.3 + 0.35 * snoise(x, y, 3, 2, seed + 8) - (y - FLOOR) * 0.008, x, y)
    PUD = [rgb(h) for h in ('#4b665f', '#5f7b73', '#7a958c', '#9ab2a8')]
    for (cx, cy, rx, ry) in ((41, 67, 24, 5.5), (9, 76, 8, 2.5), (72, 74, 6, 2)):
        for (x, y) in disc(cx, cy, rx, ry):
            if 0 <= x < S and 0 <= y < S:
                px[(x, y)] = pick(PUD, 0.45 + 0.45 * snoise(x, y, 7, 1, seed + 9) - 0.25 * (y - cy + ry) / (2 * ry), x, y)
    for cx in (10, 26, 56, 70):  # ferns along the treeline
        for k in range(-5, 6):
            for j in range(0, 5 - abs(k) // 2):
                x, y = cx + k, FLOOR - j + abs(k) // 3
                if 0 <= x < S: px[(x, y)] = LEAF[3 if j < 2 else 4] if (k + j) % 3 else LEAF[2]
    grass_edge(px, seed + 5, lambda x: FLOOR + 1, 0.5)
    rnd = random.Random(seed)
    for _ in range(18):  # ripples in the puddle
        x, y = rnd.randrange(22, 60), rnd.randrange(63, 72)
        if (x, y) in px and abs(x - 41) / 24 + abs(y - 67) / 5.5 < 0.9:
            for q in ((x - 1, y), (x + 1, y), (x, y - 1)): px[q] = rgb('#b7cbc3')
    for _ in range(90):  # rain streaks, slanted
        x0, y0 = rnd.uniform(0, S), (rnd.uniform(0, S) + frame * 20) % S
        L = rnd.choice((3, 4, 4, 5))
        for k in range(L):
            x, y = int(x0 - k * 0.35), int(y0 + k)
            if 0 <= x < S and 0 <= y < S:
                px[(x, y)] = mix(px[(x, y)], rgb('#e3eff0'), 0.55 if k else 0.3)
    return px


# ---------------------------------------------------------------- props
def cheese(L, x, y):
    cells = {(a, b) for b in range(y, y + 7) for a in range(x, x + 10) if a - x <= (b - y) * 1.6 + 2}
    L.part(cells, lambda q: rgb('#f7cf4a') if q[1] > y + 1 else rgb('#ffe58a'))
    for (a, b) in ((x + 3, y + 4), (x + 4, y + 4), (x + 7, y + 5), (x + 1, y + 3)):
        if (a, b) in cells: L.px[(a, b)] = rgb('#d9a520')


def heart(L, x, y):
    cells = disc(x - 1.8, y, 2.3) | disc(x + 1.8, y, 2.3) | {(a, b) for b in range(y, y + 6) for a in range(x - 5, x + 5)
                                                           if abs(a + 0.5 - x) <= 4.4 - (b - y) * 0.85}
    L.part(cells, rgb('#e2413d'))
    L.px[(x - 3, y - 1)] = rgb('#ff8f86')


def leaf_umbrella(L, cx, cy, hand):
    """A big leaf held overhead like an umbrella: a curved dome with a midrib, a drooping tip and drips."""
    rx, ry = 23, 10
    cells = set()
    for x in range(int(cx - rx), int(cx + rx) + 1):
        u = (x + 0.5 - cx) / rx
        if abs(u) > 1: continue
        up = cy - ry * math.sqrt(1 - u * u)
        lo = cy - 2.2 * math.sqrt(1 - u * u) + (2.5 * u * u if u < 0 else 1.5 * u * u)
        for y in range(int(math.floor(up)), int(math.ceil(lo)) + 1):
            if up <= y + 0.5 <= lo + 0.5: cells.add((x, y))
    tip = {(int(cx - rx) - k, int(cy + 1 + k // 2)) for k in range(3)}  # drooping tip
    cells |= tip
    def shade(q):
        x, y = q
        u = (x + 0.5 - cx) / rx
        top = cy - ry * math.sqrt(max(0, 1 - u * u))
        v = 0.85 - (y - top) / (ry + 2) * 0.6 - 0.15 * (u > 0.3)
        return pick(LEAF[1:], v, x, y, 0.4)
    L.part(cells, shade)
    for x in range(int(cx - rx) + 2, int(cx + rx) - 1):  # midrib along the crown, veins off it
        u = (x + 0.5 - cx) / rx
        y = int(cy - ry * math.sqrt(1 - u * u) + 2.5)
        if (x, y) in cells: L.px[(x, y)] = LEAF[5]
        if x % 5 == 0 and abs(u) < 0.85:
            for k in (1, 2):
                q = (x + (k if u > 0 else -k), y + k)
                if q in cells: L.px[q] = LEAF[4]
    # stem from the underside down to the raised hand
    sx = hand[0]
    for y in range(int(cy), hand[1] + 1):
        L.px[(sx, y)] = rgb('#4f7f34'); L.px[(sx + 1, y)] = rgb('#355a23')
    for (x, y) in ((cx - rx + 2, cy + 3), (cx + rx - 3, cy + 3), (cx - rx - 2, cy + 4)):  # drips
        L.px[(int(x), int(y))] = rgb('#cfe7f2'); L.px[(int(x), int(y) + 1)] = rgb('#8fc3dc')


def sweat(L, x, y):
    for q, c in (((x, y), '#9fd8f5'), ((x, y + 1), '#6ab4f0'), ((x - 1, y + 1), '#9fd8f5'), ((x + 1, y + 1), '#6ab4f0'), ((x, y + 2), '#6ab4f0')):
        L.px[q] = rgb(c)


def sparkle(px, x, y, c=rgb('#ffe9a3')):
    for q in ((x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)): px[q] = c
    px[(x, y)] = WHITE


def drop_shadow(px, cx, y, rx):
    for (x, yy) in disc(cx, y, rx, 1.8):
        if (x, yy) in px: px[(x, yy)] = mix(px[(x, yy)], rgb('#1a120a'), 0.38)


# ---------------------------------------------------------------- stickers
def compose(bg, m, extra=None, top=15):
    px = dict(bg)
    drop_shadow(px, 40.5, top + 47, 12)
    px.update(m)
    if extra: extra(px)
    return px


def st_hello():
    return compose(scene_hollow(1), mouse('wave', 'happy', top=15))


def st_cheese():
    def prop(px):
        L = Layer(); L.px = px; cheese(L, 35, 47)
    return compose(scene_hollow(2, lamp=True), mouse('hold', 'dot', top=15), prop)


def st_rain():
    top = 19
    def prop(px):
        L = Layer(); L.px = px
        leaf_umbrella(L, 40, top - 8, (53, top + 22))
        hand = mouse('wave', 'dot', top=top)   # repaint the hand over the stem
        for q, c in hand.items():
            if q[0] >= 51 and top + 18 <= q[1] <= top + 25: px[q] = c
    return compose(scene_rain(), mouse('wave', 'dot', top=top), prop, top=top)


def st_shock():
    def prop(px):
        L = Layer(); L.px = px
        sweat(L, 61, 24); sweat(L, 17, 26); sweat(L, 64, 33)
        for y in range(3, 9): px[(40, y)] = OUT; px[(41, y)] = OUT
        px[(40, 10)] = OUT; px[(41, 10)] = OUT
    return compose(scene_hollow(3), mouse('cheer', 'wide', top=15), prop)


def st_love():
    def prop(px):
        L = Layer(); L.px = px; heart(L, 40, 47)
    return compose(scene_clearing(), mouse('hug', 'happy', top=15, blush=True), prop)


def st_yay():
    def prop(px):
        for p in ((12, 22), (68, 18), (58, 8), (22, 10)): sparkle(px, *p)
    return compose(scene_clearing(4), mouse('cheer', 'happy', top=15), prop)


SAMPLES = [('打招呼', st_hello), ('抱奶酪', st_cheese), ('雨天叶子伞', st_rain), ('震惊', st_shock),
           ('比心', st_love), ('耶', st_yay)]


# ---------------------------------------------------------------- previews
def to_image(px, W, H, bg=None, k=1):
    im = Image.new('RGBA', (W, H), bg or (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < W and 0 <= y < H:
            im.putpixel((x, y), c + (255,) if len(c) == 3 else c)
    return im.resize((W * k, H * k), Image.NEAREST) if k > 1 else im


def sheet(path):
    poses = [('stand', 'dot'), ('wave', 'happy'), ('hold', 'dot'), ('cheer', 'happy'),
             ('stand', 'wide'), ('hug', 'sad'), ('stand', 'closed'), ('run', 'dot')]
    tiles = [to_image(mouse(p, e), 80, 72, (226, 232, 220, 255), 4) for p, e in poses]
    w, h = tiles[0].size
    out = Image.new('RGBA', (w * 4 + 30, h * 2 + 10), (255, 255, 255, 255))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % 4) * (w + 10), (i // 4) * (h + 10)))
    out.save(path)


def samples(path):
    tiles = [to_image(f(), S, S, None, 3) for _, f in SAMPLES]
    w = tiles[0].size[0]
    out = Image.new('RGBA', (w * 3 + 40, w * 2 + 20), (255, 255, 255, 255))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % 3) * (w + 20), (i // 3) * (w + 20)))
    out.save(path)


if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        sheet(sys.argv[2])
    elif sys.argv[1] == 'samples':
        samples(sys.argv[2])
