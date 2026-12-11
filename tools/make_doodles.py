#!/usr/bin/env python3
"""Doodle stickers: the fine-pixel mouse posed from the hand-drawn sketches.

A posable rig built from analytic shapes, so any part can be rotated without
the pixel art falling apart: a goblet head (with ears, eyes, nose and face extras),
a pear-shaped body, capsule arms with small hands (paw, open fingers, fist,
thumbs-up), legs with feet, and a thin curly tail. Every part is painted back to
front with its own 1-pixel outline, like the original sprite.

Canvas 120x120, shown at 2x = 240x240.

    python3 make_doodles.py <out_dir>
    python3 make_doodles.py sheet <png>
"""
import math, os, sys, random
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_hd import (rgb, OUT, BODY, LIGHT, PINK, WHITE, pick, mix, snoise, hnoise,  # noqa: E402
                     poly_line, bezier, outline_of, LEAF, BARK, DIRT, disc)

S = 120
CHEEK = rgb('#e6a3ad')
RED = rgb('#d6332f')
SWEAT_L, SWEAT_D = rgb('#a9dcf6'), rgb('#5fa8e6')


# ---------------------------------------------------------------- shapes
def cells_where(fn, x0, y0, x1, y1):
    return {(x, y) for x in range(int(math.floor(x0)), int(math.ceil(x1)) + 1)
            for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1) if fn(x + 0.5, y + 0.5)}


def ellipse(cx, cy, rx, ry, ang=0.0):
    c, s = math.cos(ang), math.sin(ang)
    R = max(rx, ry) + 1
    def f(x, y):
        dx, dy = x - cx, y - cy
        u, v = dx * c + dy * s, -dx * s + dy * c
        return (u / rx) ** 2 + (v / ry) ** 2 <= 1
    return cells_where(f, cx - R, cy - R, cx + R, cy + R)


def taper(p0, p1, r0, r1):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1e-9
    R = max(r0, r1) + 1
    def f(x, y):
        t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / L2))
        r = r0 + (r1 - r0) * t
        return (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2 <= r * r
    return cells_where(f, min(x0, x1) - R, min(y0, y1) - R, max(x0, x1) + R, max(y0, y1) + R)


def cap(p0, p1, r):
    return taper(p0, p1, r, r)


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


class Canvas:
    def __init__(self, px=None):
        self.px = px if px is not None else {}

    def part(self, cells, fill, line=OUT):
        cells = set(cells)
        if line is not None:
            for q in outline_of(cells):
                self.px[q] = line
        for q in cells:
            self.px[q] = fill(q) if callable(fill) else fill
        return cells

    def put(self, pts, c):
        for p in pts:
            self.px[(int(p[0]), int(p[1]))] = c

    def line(self, pts, c=OUT):
        self.put(poly_line([tuple(p) for p in pts]), c)

    def fill(self, cells, c):
        for q in cells:
            self.px[q] = c(q) if callable(c) else c


# ---------------------------------------------------------------- the rig
def head_w(v):
    """Half-width of the goblet head at depth v (0 = crown, 26 = snout tip), unit scale."""
    if v < 9:
        w = 17.5
        if v < 3: w -= (3 - v) ** 1.6 * 0.9
    elif v < 22:
        w = 17.5 - (v - 9) / 13 * 13.0
    else:
        w = 4.5 - (v - 22) * 0.6
    return w


class Head:
    """Local frame: u to the mouse's right, v downwards from the crown centre."""

    def __init__(self, x, y, ang=0.0, s=1.0):
        self.x, self.y, self.a, self.s = x, y, math.radians(ang), s

    def w2l(self, x, y):
        dx, dy = x - self.x, y - self.y
        c, s = math.cos(self.a), math.sin(self.a)
        return (dx * c + dy * s) / self.s, (-dx * s + dy * c) / self.s

    def l2w(self, u, v):
        c, s = math.cos(self.a), math.sin(self.a)
        u, v = u * self.s, v * self.s
        return self.x + u * c - v * s, self.y + u * s + v * c

    def region(self, fn, pad=34):
        R = pad * self.s
        return cells_where(lambda x, y: fn(*self.w2l(x, y)), self.x - R, self.y - R, self.x + R, self.y + R)

    def skull(self):
        return self.region(lambda u, v: 0 <= v < 26 and abs(u) <= head_w(v))

    def ear(self, side, r=5.6):
        return self.region(lambda u, v: (u - side * 15.5) ** 2 + (v - 1.5) ** 2 <= r * r)

    def ell(self, cu, cv, ru, rv):
        return self.region(lambda u, v: ((u - cu) / ru) ** 2 + ((v - cv) / rv) ** 2 <= 1)

    def box(self, u0, v0, u1, v1):
        return self.region(lambda u, v: u0 <= u <= u1 and v0 <= v <= v1)

    def stroke(self, cv, pts, c=OUT):
        cv.line([self.l2w(u, v) for u, v in pts], c)


def draw_face(cv, h, eyes='dot', mouth=None, extras=()):
    for side in (-1, 1):
        eu = side * 8
        k = eyes
        if eyes == 'wink' and side == 1: k = 'happy'
        if k in ('dot', 'wink'):
            cv.fill(h.box(eu - 1.0, 9.5, eu + 0.99, 13.4), OUT)
        elif k == 'small':
            cv.fill(h.box(eu - 1.0, 10.5, eu + 0.99, 12.4), OUT)
        elif k == 'happy':
            h.stroke(cv, [(eu - 2.5, 12.5), (eu - 0.8, 10.6), (eu + 0.8, 10.6), (eu + 2.5, 12.5)])
        elif k == 'closed':
            h.stroke(cv, [(eu - 2.5, 11), (eu - 0.8, 12.6), (eu + 0.8, 12.6), (eu + 2.5, 11)])
        elif k == 'squeeze':     # > <
            d = -side
            h.stroke(cv, [(eu - 2.4 * d, 9.6), (eu + 1.8 * d, 11.6), (eu - 2.4 * d, 13.6)])
        elif k == 'line':
            h.stroke(cv, [(eu - 2.5, 11.5), (eu + 2.5, 11.5)])
        elif k == 'wide':
            cv.part(h.ell(eu, 11.5, 3.3, 3.3), WHITE)
            cv.fill(h.box(eu - 1.0, 10.5, eu + 0.99, 12.5), OUT)
        elif k == 'angry':
            cv.fill(h.box(eu - 1.0, 10.5, eu + 0.99, 13.4), OUT)
            h.stroke(cv, [(eu - 3 * side, 7.5), (eu + 2.5 * side, 9.6)])
        elif k == 'worried':
            cv.fill(h.box(eu - 1.0, 10.5, eu + 0.99, 13.4), OUT)
            h.stroke(cv, [(eu - 3 * side, 9.0), (eu + 2.5 * side, 7.4)])
        elif k == 'spiral':
            h.stroke(cv, [(eu - 2, 11), (eu - 2, 13), (eu + 2, 13), (eu + 2, 9.5), (eu - 1, 9.5), (eu - 1, 11.5), (eu + 1, 11.5)])
    if mouth == 'open':
        cv.part(h.ell(0, 21.0, 2.6, 2.0), rgb('#7a2a30'))
    elif mouth == 'big':
        cv.part(h.ell(0, 19.8, 4.6, 3.6), rgb('#7a2a30'))
        cv.fill(h.ell(0, 21.6, 2.6, 1.5), rgb('#e0707a'))
        cv.fill(h.box(-3.0, 16.6, -1.6, 17.8), WHITE); cv.fill(h.box(1.6, 16.6, 3.0, 17.8), WHITE)
    elif mouth == 'smile':
        h.stroke(cv, [(-2, 19.5), (0, 20.8), (2, 19.5)])
    elif mouth == 'wobble':
        h.stroke(cv, [(-3, 20.5), (-1.5, 19.5), (0, 20.5), (1.5, 19.5), (3, 20.5)])
    if 'blush' in extras:
        for side in (-1, 1):
            cv.fill(h.box(side * 11 - 1.5, 14.6, side * 11 + 1.5, 15.6), CHEEK)
    if 'shades' in extras:
        for side in (-1, 1):
            cv.part(h.box(side * 8 - 3.6, 9.4, side * 8 + 3.6, 13.6), rgb('#1f2430'))
            cv.fill(h.box(side * 8 - 2.6, 10.2, side * 8 - 1.2, 10.9), rgb('#8aa4c8'))
        cv.fill(h.box(-4.4, 10.0, 4.4, 10.9), OUT)
    if 'glasses' in extras:
        for side in (-1, 1):
            ring = h.ell(side * 8, 11.5, 4.3, 3.9) - h.ell(side * 8, 11.5, 3.3, 2.9)
            cv.fill(ring, OUT)
        cv.fill(h.box(-3.8, 10.4, 3.8, 11.3), OUT)
    if 'vein' in extras:
        x, y = h.l2w(11, 3.5)
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1), (-2, -2), (2, -2), (-2, 2), (2, 2)):
            cv.px[(int(x) + dx, int(y) + dy)] = RED


def nose_cells(h):
    return h.ell(0, 26.2, 2.7, 1.9)


def hand(cv, at, toward, kind='paw', s=1.0):
    """Small hands. toward: the angle (radians) the forearm points along."""
    x, y = at
    r = 2.1 * s
    if kind == 'paw':
        cv.part(ellipse(x, y, r, r), BODY)
    elif kind == 'open':
        cells = ellipse(x, y, r, r)
        for k in (-0.75, 0, 0.75):
            a = toward + k
            cells |= cap((x, y), (x + math.cos(a) * 3.6 * s, y + math.sin(a) * 3.6 * s), 0.9 * s)
        cv.part(cells, BODY)
        cv.fill(ellipse(x, y, r * 0.6, r * 0.6), LIGHT)
    elif kind == 'fist':
        cv.part(ellipse(x, y, r + 0.4, r + 0.2), BODY)
        cv.line([(x - 1, y + 0.4), (x + 1.4, y + 0.4)])
    elif kind == 'thumb':
        # a fist seen from the front: curled fingers as stacked creases, thumb up on one side
        fx, fy = x, y + 0.6 * s
        fist = cells_where(lambda a, b: abs(a - fx) <= 2.9 * s and abs(b - fy) <= 2.6 * s and
                           not (abs(a - fx) > 2.2 * s and abs(b - fy) > 1.9 * s), fx - 4 * s, fy - 4 * s, fx + 4 * s, fy + 4 * s)
        thumb = cap((fx - 1.6 * s, fy - 2.2 * s), (fx - 2.4 * s, fy - 6.4 * s), 1.15 * s)
        cv.part(thumb, BODY)
        cv.part(fist, BODY)
        for k in (-0.9, 0.8):
            cv.line([(fx - 0.6 * s, fy + k * s), (fx + 2.2 * s, fy + k * s)])
        cv.fill(thumb - fist, BODY)
    elif kind == 'point':
        a = toward
        cells = ellipse(x, y, r, r) | cap((x, y), (x + math.cos(a) * 4.2 * s, y + math.sin(a) * 4.2 * s), 0.9 * s)
        cv.part(cells, BODY)
    elif kind == 'hold':      # a hand gripping something (no fingers showing)
        cv.part(ellipse(x, y, r, r * 0.9), BODY)


def mouse(cv, spec):
    """Paint a posed mouse onto the canvas from a spec dict (see stand())."""
    s = spec.get('s', 1.0)
    h = Head(*spec['head'], s=s)
    order = spec.get('order', ['tail', 'ears', 'legs', 'body', 'arms_back', 'head', 'arms'])
    for step in order:
        if step == 'tail' and spec.get('tail'):
            cv.line(bezier(spec['tail']))
        elif step == 'ears':
            for side in (-1, 1):
                cv.part(h.ear(side), BODY)
                cv.fill(h.ear(side, 3.4) & h.region(lambda u, v, sd=side: (u - sd * 15.7) ** 2 + (v - 1.9) ** 2 <= 3.4 ** 2), LIGHT)
        elif step == 'body' and spec.get('body'):
            (n, hp, r0, r1) = spec['body']
            b = cv.part(taper(n, hp, r0 * s, r1 * s), BODY)
            if spec.get('belly', True):
                bx = hp[0] + (n[0] - hp[0]) * 0.25
                by = hp[1] + (n[1] - hp[1]) * 0.25
                ang = math.atan2(hp[1] - n[1], hp[0] - n[0]) - math.pi / 2
                cv.fill(ellipse(bx, by, r1 * 0.52 * s, r1 * 0.62 * s, ang) & b, LIGHT)
        elif step == 'legs':
            for leg in spec.get('legs', []):
                hip, foot = leg[0], leg[1]
                cv.part(cap(hip, foot, 2.0 * s) | ellipse(foot[0], foot[1], 3.4 * s, 2.0 * s, leg[2] if len(leg) > 2 else 0), BODY)
        elif step in ('arms', 'arms_back'):
            key = 'arms' if step == 'arms' else 'arms_back'
            for arm in spec.get(key, []):
                sh, hd = arm[0], arm[1]
                kind = arm[2] if len(arm) > 2 else 'paw'
                cv.part(cap(sh, hd, 1.8 * s), BODY)
                hand(cv, hd, math.atan2(hd[1] - sh[1], hd[0] - sh[0]), kind, s)
        elif step == 'head':
            if spec.get('ears_in_head'):
                for side in (-1, 1):
                    cv.part(h.ear(side), BODY)
                    cv.fill(h.ear(side, 3.4) & h.region(lambda u, v, sd=side: (u - sd * 15.7) ** 2 + (v - 1.9) ** 2 <= 3.4 ** 2), LIGHT)
            cv.part(h.skull(), BODY)
            cv.part(nose_cells(h), PINK)
            draw_face(cv, h, spec.get('eyes', 'dot'), spec.get('mouth'), spec.get('extras', ()))
    return h


def stand(cx, top, s=1.0, eyes='dot', arms=None, tail=True, **kw):
    """Spec for the standing front pose; crown at (cx, top)."""
    by = top + 25 * s
    spec = {
        's': s, 'head': (cx, top, 0), 'eyes': eyes,
        'body': ((cx, by + 4 * s), (cx, by + 11.5 * s), 5.0, 7.8),
        'legs': [((cx - 4 * s, by + 16 * s), (cx - 5 * s, by + 19.5 * s)),
                 ((cx + 4 * s, by + 16 * s), (cx + 5 * s, by + 19.5 * s))],
        'arms': arms if arms is not None else [((cx - 6 * s, by + 5 * s), (cx - 7.5 * s, by + 13 * s)),
                                               ((cx + 6 * s, by + 5 * s), (cx + 7.5 * s, by + 13 * s))],
        'tail': [(cx + 7 * s, by + 18 * s), (cx + 15 * s, by + 22 * s), (cx + 23 * s, by + 20 * s),
                 (cx + 24 * s, by + 14 * s), (cx + 20 * s, by + 13 * s)] if tail else None,
    }
    spec.update(kw)
    return spec


def shoulders(cx, top, s=1.0):
    by = top + 25 * s
    return (cx - 6 * s, by + 5 * s), (cx + 6 * s, by + 5 * s)


# ---------------------------------------------------------------- little marks
def sweat(cv, x, y, s=1):
    cv.fill(ellipse(x, y + 1.5, 1.6 * s, 1.8 * s), SWEAT_D)
    cv.put([(x, y - 1), (x, y)], SWEAT_D)
    cv.px[(int(x) - 1, int(y) + 1)] = SWEAT_L


def bang(cv, x, y, n=2, c=OUT):
    for k in range(n):
        xx = x + k * 4
        cv.put([(xx, y + j) for j in range(5)] + [(xx + 1, y + j) for j in range(5)], c)
        cv.put([(xx, y + 6), (xx + 1, y + 6)], c)


def zz(cv, x, y, c=OUT):
    for (ox, oy, w) in ((0, 0, 6), (9, -8, 4)):
        cv.put([(x + ox + i, y + oy) for i in range(w)], c)
        cv.put([(x + ox + w - 1 - i, y + oy + i) for i in range(w)], c)
        cv.put([(x + ox + i, y + oy + w - 1) for i in range(w)], c)


def motion(cv, pts, c=OUT):
    for (x0, y0, x1, y1) in pts:
        cv.line([(x0, y0), (x1, y1)], c)


FONT3 = {  # 3x5 pixel font
    'A': ['010', '101', '111', '101', '101'], 'B': ['110', '101', '110', '101', '110'],
    'C': ['011', '100', '100', '100', '011'], 'D': ['110', '101', '101', '101', '110'],
    'E': ['111', '100', '110', '100', '111'], 'F': ['111', '100', '110', '100', '100'],
    'G': ['011', '100', '101', '101', '011'], 'H': ['101', '101', '111', '101', '101'],
    'I': ['111', '010', '010', '010', '111'], 'K': ['101', '101', '110', '101', '101'],
    'L': ['100', '100', '100', '100', '111'], 'N': ['110', '101', '101', '101', '101'],
    'O': ['010', '101', '101', '101', '010'], 'P': ['110', '101', '110', '100', '100'],
    'R': ['110', '101', '110', '101', '101'], 'S': ['011', '100', '010', '001', '110'],
    'T': ['111', '010', '010', '010', '010'], 'U': ['101', '101', '101', '101', '111'],
    'Y': ['101', '101', '010', '010', '010'], 'M': ['101', '111', '111', '101', '101'],
    'W': ['101', '101', '111', '111', '101'], 'V': ['101', '101', '101', '101', '010'],
    'X': ['101', '101', '010', '101', '101'], 'Z': ['111', '001', '010', '100', '111'],
    'J': ['001', '001', '001', '101', '010'], 'Q': ['010', '101', '101', '110', '011'],
    'o': ['000', '000', '010', '101', '010'], 'r': ['000', '000', '011', '100', '100'],
    '?': ['110', '001', '010', '000', '010'], '!': ['010', '010', '010', '000', '010'],
    ' ': ['000', '000', '000', '000', '000'], '-': ['000', '000', '111', '000', '000'],
}


def text3(cv, x, y, s, c=OUT):
    for i, ch in enumerate(s):
        g = FONT3.get(ch, FONT3[' '])
        for r, row in enumerate(g):
            for k, b in enumerate(row):
                if b == '1': cv.px[(x + i * 4 + k, y + r)] = c
    return len(s) * 4 - 1


# ---------------------------------------------------------------- previews
def to_image(px, W=S, H=S, k=2, bg=(0, 0, 0, 0)):
    im = Image.new('RGBA', (W, H), bg)
    for (x, y), c in px.items():
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < W and 0 <= y < H:
            im.putpixel((x, y), tuple(c) + (255,) if len(c) == 3 else c)
    return im.resize((W * k, H * k), Image.NEAREST)


def rig_sheet(path):
    tiles = []
    specs = []
    cx, top = 60, 30
    l, r = shoulders(cx, top)
    specs.append(stand(cx, top))
    specs.append(stand(cx, top, eyes='happy', arms=[(l, (l[0] - 2, l[1] + 8)), (r, (r[0] + 9, r[1] - 10), 'thumb')]))
    specs.append(stand(cx, top, eyes='squeeze', arms=[(l, (l[0] - 9, l[1] - 9), 'open'), (r, (r[0] + 9, r[1] - 9), 'open')]))
    specs.append(stand(cx, top, eyes='angry', extras=('vein',), arms=[(l, (l[0] - 3, l[1] + 5), 'fist'), (r, (r[0] + 3, r[1] + 5), 'fist')]))
    specs.append(stand(cx, top, eyes='wide', mouth='big'))
    specs.append(stand(cx, top, eyes='worried', mouth='wobble', extras=('blush',)))
    specs.append(stand(cx, top, eyes='dot', extras=('shades',), mouth='smile'))
    specs.append(dict(stand(cx, top + 6, eyes='closed'), head=(cx, top + 6, -20)))
    for sp in specs:
        cv = Canvas({(x, y): (226, 232, 220) for x in range(S) for y in range(S)})
        mouse(cv, sp)
        tiles.append(to_image(cv.px, k=2))
    w = tiles[0].size[0]
    out = Image.new('RGBA', (w * 4 + 30, w * 2 + 10), (255, 255, 255, 255))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % 4) * (w + 10), (i // 4) * (w + 10)))
    out.save(path)


if __name__ == '__main__':
    if sys.argv[1] == 'rig':
        rig_sheet(sys.argv[2])


# ================================================================ scenes
def flat_bg(c0, c1, seed=0):
    pal = [mix(c0, c1, t / 4) for t in range(5)]
    return {(x, y): pick(pal, y / S + (snoise(x, y, 9, 9, seed) - 0.5) * 0.25, x, y) for x in range(S) for y in range(S)}


def burst_bg(c0, c1, cx=60, cy=50, n=14):
    px = {}
    for y in range(S):
        for x in range(S):
            a = math.atan2(y - cy, x - cx)
            px[(x, y)] = c0 if int((a + math.pi) / (2 * math.pi) * n * 2) % 2 else c1
    return px


def floor_planks(px, y0, c=('#a8794a', '#946638', '#bb8b58', '#7d5330')):
    pal = [rgb(h) for h in c]
    for y in range(y0, S):
        for x in range(S):
            band = (y - y0) // 6
            v = 0.45 + 0.3 * snoise(x + band * 37, y, 12, 1.5, band) + 0.08 * band / 4
            col = pick(pal[:3], v, x, y, 0.4)
            if (y - y0) % 6 == 0: col = pal[3]
            if (x + band * 23) % 41 == 0: col = pal[3]
            px[(x, y)] = col


# 1. Economy first class -------------------------------------------------------
def sc_economy():
    WALL = [rgb(h) for h in ('#b9b3a6', '#cbc5b8', '#dad5c9', '#e6e2d8')]
    px = {(x, y): pick(WALL, 0.55 + 0.25 * (y / S) - 0.2 * (x / S), x, y) for x in range(S) for y in range(S)}
    cv = Canvas(px)
    # overhead bin
    cv.part(rect(-2, -2, 121, 12), lambda q: rgb('#ecebe6') if q[1] < 9 else rgb('#d2d0c8'))
    cv.line([(0, 10), (119, 10)], rgb('#a9a69c'))
    for x in (40, 80): cv.line([(x, 0), (x, 9)], rgb('#a9a69c'))
    # porthole
    win = ellipse(16, 32, 7, 10)
    cv.part(ellipse(16, 32, 9, 12), rgb('#e9e6de'), rgb('#9d998f'))
    cv.part(win, lambda q: mix(rgb('#5d9be0'), rgb('#bfe0fa'), (q[1] - 22) / 20), rgb('#6f6b63'))
    cv.fill(ellipse(15, 36, 4, 1.5) & win, WHITE); cv.fill(ellipse(19, 35, 3, 1.2) & win, WHITE)
    # carpet
    for y in range(98, S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#3f4a63'), rgb('#4b5875'), rgb('#56648a')], 0.5 + 0.4 * snoise(x, y, 2, 2, 4), x, y)
    # the seat in front (we only see its back) on the right
    front = cells_where(lambda x, y: 92 <= x <= 124 and 30 <= y <= 100 and (x - 92) > (100 - y) * 0.06, 88, 26, 126, 102)
    cv.part(front, lambda q: pick([rgb('#2c4370'), rgb('#36528a'), rgb('#4462a0')], 0.4 + 0.3 * snoise(q[0], q[1], 3, 6, 1), q[0], q[1]))
    cv.part(rect(97, 52, 124, 66), rgb('#c7c9cc'), rgb('#55585e'))   # folded tray table
    cv.line([(100, 55), (121, 55)], rgb('#9ea2a8'))
    cv.part(rect(100, 70, 124, 82), rgb('#2a3c62'), rgb('#1b2744'))  # seat pocket
    cv.part(rect(104, 72, 110, 79), rgb('#e8e3d4'))                  # safety card
    # our seat: reclined back (leaning away from the seat in front), headrest cover, cushion
    BLUE = [rgb('#2c4370'), rgb('#36528a'), rgb('#4462a0'), rgb('#5574b3')]
    cxl = lambda y: 46 - (90 - y) * 0.30
    back = cells_where(lambda x, y: 18 <= y <= 90 and abs(x - cxl(y)) <= 12.5, 0, 16, 70, 92)
    cv.part(back, lambda q: pick(BLUE, 0.35 + 0.3 * snoise(q[0], q[1], 3, 6, 2) - 0.12 * ((q[0] - cxl(q[1])) / 12), q[0], q[1]))
    cv.part(cells_where(lambda x, y: 18 <= y <= 33 and abs(x - cxl(y)) <= 10.5, 0, 16, 70, 35), rgb('#f1efe8'))
    cushion = cells_where(lambda x, y: 82 <= y <= 95 and 34 <= x <= 84 and not (x > 80 and y < 86), 30, 80, 86, 97)
    cv.part(cushion, lambda q: pick(BLUE, 0.6 - (q[1] - 82) * 0.025, q[0], q[1]))
    cv.part(rect(42, 95, 46, 104), rgb('#5a5e66'))
    cv.part(rect(72, 95, 76, 104), rgb('#5a5e66'))
    # the mouse sprawled back, legs up on the tray table in front
    s = 1.15
    ang = -16
    a = math.radians(ang)
    nose = (47, 53)
    hx, hy = nose[0] + 26 * s * math.sin(a), nose[1] - 26 * s * math.cos(a)
    spec = {
        's': s, 'head': (hx, hy, ang), 'eyes': 'closed', 'mouth': 'open',
        'body': ((49, 58), (57, 78), 5.0, 7.8),
        'legs': [((57, 83), (95, 64), -0.45), ((62, 80), (104, 46), -0.7)],
        'arms_back': [((44, 60), (33, 47), 'paw')],
        'arms': [((54, 61), (59, 71), 'paw')],
        'tail': [(52, 86), (48, 94), (40, 96), (36, 102), (30, 103)],
        'order': ['tail', 'arms_back', 'body', 'legs', 'ears', 'head', 'arms'],
    }
    h = mouse(cv, spec)
    zz(cv, 72, 30)
    b = h.l2w(3.5, 27.5)
    cv.part(ellipse(b[0] + 2, b[1] + 1, 2.0, 2.0), rgb('#cfeaf7'), rgb('#7fb6d8'))
    # a little cup of juice on the armrest
    cv.part(rect(84, 76, 88, 82), rgb('#f6f4ee'))
    cv.fill(rect(84, 76, 88, 77), rgb('#f2a33a'))
    return cv.px


# 2. 哎呀大姐 --------------------------------------------------------------------
def sc_aiya():
    px = burst_bg(rgb('#ffe3cf'), rgb('#ffd2b6'), 60, 46, 16)
    cv = Canvas(px)
    for y in range(96, S):
        for x in range(S): px[(x, y)] = pick([rgb('#e9b48f'), rgb('#f1c3a1')], 0.5 + 0.3 * snoise(x, y, 5, 2), x, y)
    s = 1.45
    cx, top = 54, 14
    l, r = shoulders(cx, top, s)
    spec = stand(cx, top, s, eyes='line', mouth='wobble',
                 arms=[(l, (l[0] - 2, l[1] + 12), 'paw'),
                       (r, (r[0] + 16, r[1] - 5), 'open')])
    spec['head'] = (cx, top, -8)
    mouse(cv, spec)
    bang(cv, 92, 10, 2, rgb('#d6332f'))
    motion(cv, [(97, 30, 103, 27), (98, 35, 105, 35), (97, 40, 103, 43)])
    sweat(cv, 84, 26, 1)
    return cv.px


# 3. 生气！ ---------------------------------------------------------------------
def sc_angry():
    px = flat_bg(rgb('#f6d9d0'), rgb('#efb9aa'), 3)
    floor_planks(px, 84)
    cv = Canvas(px)
    s = 1.3
    hx, hy = 72, 53
    spec = {
        's': s, 'head': (hx, hy, 0), 'eyes': 'squeeze', 'mouth': 'big', 'extras': ('vein',),
        'body': ((64, 86), (32, 85), 5.5, 8.5), 'belly': False,
        'legs': [((30, 83), (16, 66), 0.9), ((35, 83), (25, 62), 0.7)],
        'arms': [((62, 87), (49, 93), 'fist'), ((82, 87), (95, 93), 'fist')],
        'tail': [(26, 90), (14, 94), (6, 90), (6, 82), (10, 80)],
        'order': ['tail', 'legs', 'body', 'ears', 'head', 'arms'],
    }
    mouse(cv, spec)
    for fx in (49, 95):  # impact
        motion(cv, [(fx - 5, 84, fx - 3, 88), (fx, 82, fx, 86), (fx + 5, 84, fx + 3, 88)])
        for q in ((fx - 7, 97), (fx + 7, 97), (fx - 4, 99), (fx + 4, 99)): cv.px[q] = rgb('#f2d54a')
    motion(cv, [(10, 56, 14, 60), (18, 52, 20, 56), (28, 54, 28, 58)])
    # steam blowing off the head
    for (x, y, r) in ((50, 42, 3.5), (45, 36, 2.5), (94, 42, 3.5), (99, 36, 2.5)):
        cv.part(ellipse(x, y, r, r), rgb('#ffffff'), rgb('#9a9aa2'))
    return cv.px


# 4. Nyahhh -----------------------------------------------------------------------
def sc_nyah():
    px = burst_bg(rgb('#e7dcff'), rgb('#d6c6fb'), 60, 50, 18)
    cv = Canvas(px)
    s = 1.9
    cx, top = 60, 14
    h = Head(cx, top, 0, s)
    spec = {'s': s, 'head': (cx, top, 0), 'eyes': 'squeeze', 'mouth': 'big', 'extras': ('blush',),
            'body': ((cx, top + 55), (cx, top + 70), 5.0, 7.8), 'legs': [], 'tail': None,
            'arms': [], 'order': ['ears', 'body', 'head']}
    mouse(cv, spec)
    # big claws up by the cheeks, fingers spread
    for side in (-1, 1):
        sh = (cx + side * 11, top + 62)
        hd = (cx + side * 32, top + 40)
        cv.part(cap(sh, hd, 3.0), BODY)
        base = math.atan2(hd[1] - sh[1], hd[0] - sh[0])
        cells = ellipse(hd[0], hd[1], 4.2, 4.2)
        for k in (-1.0, -0.35, 0.35, 1.0):
            a = base + k * 0.8
            cells |= cap(hd, (hd[0] + math.cos(a) * 8.5, hd[1] + math.sin(a) * 8.5), 1.5)
        cv.part(cells, BODY)
        cv.fill(ellipse(hd[0], hd[1], 2.6, 2.6), PINK)
        for k in (-1.0, -0.35, 0.35, 1.0):  # claw tips
            a = base + k * 0.8
            cv.px[(int(hd[0] + math.cos(a) * 10.2), int(hd[1] + math.sin(a) * 10.2))] = WHITE
    for (x, y) in ((14, 18), (104, 16), (108, 70), (10, 74)):
        motion(cv, [(x - 3, y, x + 3, y), (x, y - 3, x, y + 3)], rgb('#9d7fe6'))
    return cv.px


# a small generic person (kid / adult) ------------------------------------------
SKIN = [rgb('#f3c9a4'), rgb('#e2ae86')]


def person(cv, x, foot, h=40, shirt=rgb('#5a8fd6'), pants=rgb('#3d4a66'), hair=rgb('#3b2a20'),
           face='dot', head_r=None, arms=None, label=None, label_c=rgb('#ffffff')):
    """A simple chibi person standing at (x, foot)."""
    hr = head_r or h * 0.2
    hy = foot - h + hr
    legs_top = foot - h * 0.32
    for side in (-1, 1):
        cv.part(cap((x + side * 2.2, legs_top), (x + side * 2.6, foot - 1.5), 1.8), pants)
        cv.part(ellipse(x + side * 3.2, foot - 0.5, 2.6, 1.4), rgb('#2b2b30'))
    torso = taper((x, hy + hr + 1), (x, legs_top + 1), h * 0.12, h * 0.16)
    cv.part(torso, shirt)
    for arm in (arms or [((x - h * 0.13, hy + hr + 3), (x - h * 0.2, legs_top)), ((x + h * 0.13, hy + hr + 3), (x + h * 0.2, legs_top))]):
        cv.part(cap(arm[0], arm[1], 1.6), shirt)
        cv.part(ellipse(arm[1][0], arm[1][1], 1.9, 1.9), SKIN[0])
    cv.part(ellipse(x, hy, hr, hr), SKIN[0])
    if hair is not None:
        cv.fill(ellipse(x, hy - hr * 0.35, hr * 1.02, hr * 0.7) & ellipse(x, hy, hr + 1, hr + 1), hair)
    if label:
        w = len(label) * 4 - 1
        text3(cv, int(x - w / 2), int(hy - 1), label, label_c)
    elif face == 'dot':
        cv.put([(x - hr * 0.4, hy + 1), (x + hr * 0.4, hy + 1)], OUT)
    elif face == 'cry':
        cv.line([(x - hr * 0.6, hy), (x - hr * 0.2, hy + 1)]); cv.line([(x + hr * 0.6, hy), (x + hr * 0.2, hy + 1)])
    return hy, hr


# 5. 想吃小孩 -----------------------------------------------------------------
def sc_eatkid():
    px = flat_bg(rgb('#fff1d6'), rgb('#ffd9a8'), 5)
    for y in range(98, S):
        for x in range(S): px[(x, y)] = pick([rgb('#9dc56b'), rgb('#86b057'), rgb('#b1d27e')], 0.5 + 0.4 * snoise(x, y, 3, 2, 5), x, y)
    cv = Canvas(px)
    s = 1.5
    cx, top = 70, 8
    l, r = shoulders(cx, top, s)
    spec = stand(cx, top, s, eyes='happy', mouth='big', extras=('blush',),
                 arms=[(l, (36, 44), 'hold'), (r, (r[0] + 6, r[1] + 14), 'paw')])
    spec['head'] = (cx, top, -10)
    spec['order'] = ['tail', 'ears', 'legs', 'body', 'arms_back', 'head']
    mouse(cv, spec)
    # the kid dangling by the scruff, kicking
    kx = 34
    person(cv, kx, 84, h=34, shirt=rgb('#f2c230'), pants=rgb('#4a7bd0'), face='cry')
    l2, r2 = shoulders(cx, top, s)
    cv.part(cap(l, (36, 45), 1.8 * s), BODY)
    hand(cv, (36, 45), math.pi, 'hold', s)
    motion(cv, [(24, 76, 20, 80), (46, 76, 50, 80)])
    sweat(cv, 46, 52)
    # drool
    d = Head(cx, top, -10, s).l2w(-3, 23)
    cv.fill(ellipse(d[0], d[1] + 3, 1.2, 2.5), rgb('#cfeaf7'))
    return cv.px


# 6. 金鼠门 -------------------------------------------------------------------
INTL = [rgb('#8f2a14'), rgb('#b8381b'), rgb('#d8502a'), rgb('#e9733f')]


def sc_goldengate():
    px = {}
    SKY = [rgb(h) for h in ('#f6b27a', '#f8c48f', '#f9d6a8', '#fbe5c4', '#d9e7ee', '#b9d6e6')]
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick(SKY, 0.15 + y / 80, x, y)
    cv = Canvas(px)
    # headlands
    for x in range(S):
        top = 62 - 16 * math.exp(-((x - 104) / 22) ** 2) - 6 * math.exp(-((x - 10) / 14) ** 2)
        for y in range(int(top), 76):
            px[(x, y)] = pick([rgb('#5e7a52'), rgb('#738f5f'), rgb('#8aa36d')], 0.4 + 0.35 * snoise(x, y, 4, 2, 6) - (y - top) * 0.02, x, y)
    # bay
    for y in range(72, S):
        for x in range(S):
            v = 0.5 + 0.3 * snoise(x, y, 10, 1, 7)
            c = pick([rgb('#3e6f93'), rgb('#4f86ad'), rgb('#6aa0c4')], v, x, y)
            if snoise(x, y, 5, 1, 8) > 0.82: c = rgb('#bfe0ef')
            px[(x, y)] = c
    # the bridge: two towers, deck and catenary cables, fog over the far tower
    DECK = 68
    def tower(tx, top_y, w=4):
        for y in range(top_y, 86):
            for x in range(tx - w // 2, tx + w // 2 + 1):
                px[(x, y)] = INTL[2] if x < tx + 1 else INTL[1]
        for yy in (top_y + 2, top_y + 9, top_y + 16, DECK - 6):
            for x in range(tx - w // 2 - 1, tx + w // 2 + 2): px[(x, yy)] = INTL[0]
        for y in range(top_y + 3, DECK - 6):
            if (y - top_y) % 7 in (2, 3, 4):
                px[(tx, y)] = INTL[0]
    tower(86, 14, 6)
    tower(18, 36, 3)
    for x in range(S):
        px[(x, DECK)] = INTL[0]; px[(x, DECK + 1)] = INTL[1]; px[(x, DECK + 2)] = INTL[0]
    def cable(x0, y0, x1, y1, sag):
        pts = []
        for i in range(81):
            t = i / 80
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
        cv.line(pts, INTL[1])
        for i in range(0, 81, 4):
            x, y = pts[i]
            if y < DECK: cv.line([(x, y), (x, DECK)], INTL[3])
    cable(18, 37, 86, 15, 26)
    cable(86, 15, 124, 40, 12)
    cable(-6, 50, 18, 37, 4)
    # fog rolling in
    for x in range(S):
        for y in range(30, 60):
            f = snoise(x, y, 9, 3, 9) - (abs(y - 44) / 22)
            if f > 0.15 and x < 60:
                px[(x, y)] = mix(px[(x, y)], WHITE, min(0.85, f * 1.6))
    # the mouse in a flowing cape on a lookout rail
    for x in range(S):
        for y in range(100, S):
            px[(x, y)] = pick([rgb('#7d7a73'), rgb('#94918a'), rgb('#a8a59d')], 0.5 + 0.3 * snoise(x, y, 3, 1, 10), x, y)
    for x in range(S): px[(x, 100)] = rgb('#5d5a54')
    s = 1.25
    cx, top = 46, 40
    l, r = shoulders(cx, top, s)
    by = top + 25 * s
    cape = cells_where(lambda x, y: by + 2 <= y <= by + 24 and
                       (x - cx) > -9 - (y - by) * 0.35 and (x - cx) < 9 + (y - by) * 1.1 + 2 * math.sin(y * 0.6),
                       cx - 30, by, cx + 50, by + 26)
    cv.part(cape, lambda q: pick([rgb('#8c1c22'), rgb('#b3262c'), rgb('#d23a38')], 0.65 - (q[0] - cx) * 0.02, q[0], q[1]))
    spec = stand(cx, top, s, eyes='happy', extras=('blush',), mouth='smile',
                 arms=[(l, (l[0] - 2, l[1] + 10), 'paw'), (r, (r[0] + 10, r[1] - 12), 'thumb')])
    spec['order'] = ['tail', 'ears', 'legs', 'body', 'head', 'arms']
    mouse(cv, spec)
    cv.part(rect(int(cx - 6), int(by + 1), int(cx + 6), int(by + 3)), rgb('#f2c230'))  # gold clasp band
    return cv.px


# 7. 弱小者退让 ----------------------------------------------------------------
def sc_retreat():
    px = flat_bg(rgb('#eef1f6'), rgb('#d5dbe6'), 11)
    for y in range(102, S):
        for x in range(S): px[(x, y)] = pick([rgb('#b9c0cc'), rgb('#c9cfd9')], 0.5 + 0.3 * snoise(x, y, 6, 1, 3), x, y)
    cv = Canvas(px)
    crowd = [(14, 96, ['RSS'], rgb('#3f6fd0')), (40, 94, ['CORL'], rgb('#2f9a6a')), (66, 96, ['GEAR'], rgb('#d0662f')),
             (26, 118, ['FAR'], rgb('#7a4fc7')), (52, 120, ['SPOT', 'LIGHT'], rgb('#c7334b')), (78, 118, ['BEST', 'PAPER'], rgb('#d8a521'))]
    for x, foot, lab, col in crowd:
        hr = 12
        hy, _ = person(cv, x, foot, h=52, shirt=col, hair=None, head_r=hr)
        for i, line in enumerate(lab):
            w = len(line) * 4 - 1
            text3(cv, int(x - w / 2), int(hy - 3 * len(lab) + 1 + i * 6), line, OUT)
    # the tiny mouse backing off, hands up
    s = 0.9
    cx, top = 103, 58
    l, r = shoulders(cx, top, s)
    spec = stand(cx, top, s, eyes='wide', mouth='wobble',
                 arms=[(l, (l[0] - 7, l[1] - 6), 'open'), (r, (r[0] + 4, r[1] - 8), 'open')])
    spec['head'] = (cx + 2, top, 12)
    mouse(cv, spec)
    bang(cv, 110, 40, 2, rgb('#d6332f'))
    sweat(cv, 92, 54)
    motion(cv, [(90, 98, 95, 98), (89, 103, 96, 103)])
    return cv.px


# 8. Manhattan beach -----------------------------------------------------------
def sand(px, y0, seed=12):
    for y in range(y0, S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#e2c48c'), rgb('#ecd29d'), rgb('#f4e0b4')], 0.45 + 0.35 * snoise(x, y, 3, 2, seed) + (y - y0) * 0.004, x, y)


def sea(px, y0, y1, seed=13):
    for y in range(y0, y1):
        for x in range(S):
            c = pick([rgb('#2f7fb6'), rgb('#3f95c9'), rgb('#5fb0dc')], 0.35 + 0.5 * (y - y0) / max(1, y1 - y0), x, y)
            if snoise(x, y, 7, 1, seed) > 0.78: c = rgb('#e8f5fb')
            px[(x, y)] = c
    for x in range(S):  # foam line
        yy = y1 - 1 + int(1.5 * math.sin(x / 6))
        for y in range(yy, yy + 2): px[(x, y)] = rgb('#f4fbfd')


def sc_manhattan():
    px = {}
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#69b6ec'), rgb('#86c6f0'), rgb('#a9d8f5'), rgb('#cbe8f9')], y / 60, x, y)
    cv = Canvas(px)
    sea(px, 46, 64)
    # the pier stretching out with the little roundhouse at the end
    for x in range(0, 78):
        y = 44 + int(x * 0.03)
        for k in range(2): px[(x, y + k)] = rgb('#d8d2c6')
        px[(x, y + 2)] = rgb('#8f877a')
        if x % 6 == 0:
            for k in range(3, 10): px[(x, y + k)] = rgb('#6d665b')
    cv.part(rect(70, 33, 84, 45), rgb('#f2efe6'))
    cv.part(cells_where(lambda x, y: 31 >= y >= 26 and abs(x - 77) <= 8 - (31 - y) * 1.2, 66, 24, 88, 32), rgb('#4a8fc0'))
    for x in (73, 77, 81): cv.part(rect(x, 37, x + 1, 39), rgb('#5aa5d6'))
    sand(px, 64)
    # a beach lounger, back raised on the left, and the mouse stretched out on it in shades
    WOOD = rgb('#a8733f')
    fab = lambda q: rgb('#f25c5c') if (q[0] // 5) % 2 else rgb('#fdf3e4')
    seat = cells_where(lambda x, y: 92 <= y <= 97 and 44 <= x <= 112, 40, 90, 114, 99)
    backr = cells_where(lambda x, y: 50 <= y <= 97 and abs(x - (46 - (97 - y) * 0.42)) <= 7, 10, 48, 60, 99)
    cv.part(backr | seat, fab, rgb('#7a4a2a'))
    for x0 in (44, 108):
        cv.part(rect(x0, 98, x0 + 2, 106), WOOD)
    s = 1.1
    ang = -22
    aa = math.radians(ang)
    nose = (44, 74)
    hx, hy = nose[0] + 26 * s * math.sin(aa), nose[1] - 26 * s * math.cos(aa)
    spec = {
        's': s, 'head': (hx, hy, ang), 'eyes': 'dot', 'mouth': 'smile', 'extras': ('shades', 'blush'),
        'body': ((47, 79), (58, 92), 5.0, 7.8),
        'legs': [((60, 94), (98, 92), 0.0), ((62, 91), (101, 86), -0.15)],
        'arms_back': [((42, 80), (30, 66), 'paw')],
        'arms': [((52, 82), (64, 70), 'thumb')],
        'tail': [(62, 98), (70, 104), (78, 102), (84, 108), (90, 106)],
        'order': ['tail', 'arms_back', 'body', 'legs', 'ears', 'head', 'arms'],
    }
    mouse(cv, spec)
    # umbrella shadow + a ball
    cv.part(ellipse(112, 74, 4, 4), lambda q: rgb('#f2c230') if q[0] < 112 else rgb('#4aa3df'))
    # sun
    cv.part(ellipse(16, 14, 7, 7), rgb('#fff1a8'), rgb('#f6c94a'))
    return cv.px


# 9. In-N-Out 有了，我的 Oscar 呢 ----------------------------------------------------
GOLD = [rgb('#8a5a12'), rgb('#c48a1e'), rgb('#e8b430'), rgb('#ffd863'), rgb('#fff2b0')]


def burger(cv, x, y, w=11):
    cv.part(ellipse(x, y - 2, w / 2, 3.2), rgb('#e9a64e'))
    for q in ((x - 2, y - 4), (x + 1, y - 3), (x + 3, y - 4)): cv.px[q] = rgb('#fff0c8')
    cv.fill(rect(int(x - w / 2), int(y), int(x + w / 2), int(y)), rgb('#5fb83d'))
    cv.fill(rect(int(x - w / 2) + 1, int(y + 1), int(x + w / 2) - 1, int(y + 1)), rgb('#ffcf3a'))
    cv.part(rect(int(x - w / 2) + 1, int(y + 2), int(x + w / 2) - 1, int(y + 3)), rgb('#6b3b1f'))
    cv.part(ellipse(x, y + 5, w / 2 - 0.5, 1.6), rgb('#e9a64e'))


def sc_oscar():
    px = {}
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#2a1430'), rgb('#3a1d44'), rgb('#4d2758')], 0.3 + 0.5 * (1 - abs(x - 84) / 80) - y / 300, x, y)
    cv = Canvas(px)
    for (x0, x1) in ((60, 110),):  # spotlight cone onto the pedestal
        for y in range(0, 104):
            half = 4 + y * 0.22
            for x in range(int(84 - half), int(84 + half) + 1):
                if 0 <= x < S: px[(x, y)] = mix(px[(x, y)], rgb('#fff2c0'), 0.22)
    for y in range(100, S):  # red carpet
        for x in range(S):
            px[(x, y)] = pick([rgb('#8e1620'), rgb('#a81e2a'), rgb('#c02a36')], 0.5 + 0.3 * snoise(x, y, 4, 1, 21), x, y)
    # the empty pedestal with a ring where the statue should be
    cv.part(rect(74, 78, 94, 101), lambda q: pick([rgb('#1d1d22'), rgb('#2c2c33'), rgb('#3b3b44')], 0.7 - (q[0] - 74) / 30, q[0], q[1]))
    cv.part(rect(72, 74, 96, 78), rgb('#3b3b44'))
    cv.fill(rect(76, 88, 92, 92), GOLD[2])                  # brass plate
    cv.fill(rect(78, 90, 90, 90), GOLD[1])
    cv.part(ellipse(84, 73, 4, 1.2), GOLD[1])                # little empty stand
    ghost = ellipse(84, 49, 3, 3.2) | taper((84, 53), (84, 70), 3.0, 2.2) | rect(81, 69, 87, 71)
    for i, q in enumerate(sorted(outline_of(ghost), key=lambda p: math.atan2(p[1] - 60, p[0] - 84))):
        if i % 2 == 0: cv.px[q] = GOLD[3]                    # dashed outline where the statuette should be
    for (x, y) in ((96, 36),):
        cv.put([(x - 2, y), (x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x + 2, y), (x + 2, y + 1), (x + 1, y + 2), (x, y + 3), (x, y + 4), (x, y + 6)], GOLD[3])
        cv.put([(x - 3, y), (x + 3, y), (x + 3, y + 1), (x + 1, y + 3), (x + 1, y + 4), (x + 1, y + 6)], GOLD[2])
    for (x, y) in ((70, 40), (100, 44), (92, 30), (76, 58)):
        cv.put([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], GOLD[4])
    # the mouse holding its burger, staring at the empty spot
    s = 1.3
    cx, top = 36, 34
    l, r = shoulders(cx, top, s)
    by = top + 25 * s
    spec = stand(cx, top, s, eyes='dot', mouth='wobble',
                 arms=[(l, (cx - 3, by + 11)), (r, (cx + 5, by + 11))])
    spec['head'] = (cx, top, 8)
    spec['order'] = ['tail', 'ears', 'legs', 'body', 'head']
    mouse(cv, spec)
    burger(cv, cx + 1, by + 8, 13)
    for (sh, hd) in ((l, (cx - 5, by + 12)), (r, (cx + 7, by + 12))):
        cv.part(cap(sh, hd, 1.8 * s), BODY)
        hand(cv, hd, 0, 'paw', s)
    # a red-and-white paper cup at its feet
    cup = cells_where(lambda x, y: 104 <= y <= 113 and abs(x - 62) <= 3 + (y - 104) * -0.15 + 1, 56, 102, 68, 115)
    cv.part(cup, lambda q: rgb('#d6332f') if q[1] in (107, 108, 111) else rgb('#fbfbf7'))
    cv.put([(63, 100), (64, 101), (64, 102), (64, 103)], rgb('#e7e4da'))
    return cv.px


# 10. Cybercab -------------------------------------------------------------------
def sc_cybercab():
    px = {}
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#3b3f7a'), rgb('#5a4f8f'), rgb('#9a6aa3'), rgb('#e48b8b'), rgb('#f7b98a')], y / 78, x, y)
    cv = Canvas(px)
    rnd = random.Random(30)
    x = -2
    while x < S:  # skyline
        w, h = rnd.randrange(6, 14), rnd.randrange(12, 34)
        for yy in range(70 - h, 74):
            for xx in range(x, x + w):
                if 0 <= xx < S: px[(xx, yy)] = rgb('#2a2c52') if xx > x else rgb('#232546')
        for yy in range(72 - h, 72, 4):
            for xx in range(x + 2, x + w - 1, 3):
                if 0 <= xx < S and rnd.random() < 0.45: px[(xx, yy)] = rgb('#ffd98a')
        x += w + rnd.randrange(0, 3)
    for y in range(74, S):  # road
        for x in range(S):
            px[(x, y)] = pick([rgb('#2d2f36'), rgb('#383b43'), rgb('#44474f')], 0.5 + 0.2 * snoise(x, y, 6, 1, 31) + (y - 74) * 0.01, x, y)
    for x in range(0, S, 14):
        for k in range(7): px[(x + k, 112)] = rgb('#e6e2d3')
    # the cab: a low two-seat pod, steel body, big glass canopy, no steering wheel
    body = cells_where(lambda x, y: 70 <= y <= 98 and
                       ((x - 60) / 52) ** 2 + ((y - 98) / 30) ** 2 <= 1 and y >= 70, 6, 66, 114, 100)
    body |= rect(10, 88, 110, 98)
    STEEL = [rgb('#7e858f'), rgb('#9aa1ab'), rgb('#b8bec6'), rgb('#d6dbe1')]
    cv.part(body, lambda q: pick(STEEL, 0.75 - (q[1] - 70) / 40 + 0.15 * (q[0] < 60), q[0], q[1]))
    glass = cells_where(lambda x, y: y <= 82 and ((x - 58) / 34) ** 2 + ((y - 84) / 26) ** 2 <= 1, 20, 56, 96, 84)
    # mouse sitting inside, waving
    s = 1.15
    cx, top = 54, 46
    l, r = shoulders(cx, top, s)
    spec = stand(cx, top, s, eyes='happy', extras=('blush',), mouth='smile', tail=False,
                 arms=[(l, (l[0] - 2, l[1] + 8)), (r, (r[0] + 9, r[1] - 10), 'open')])
    spec['legs'] = []
    inside = Canvas({})
    mouse(inside, spec)
    cv.fill(glass, rgb('#3a4566'))
    for q, c in inside.px.items():
        if q in glass: cv.px[q] = c
    for q in glass:   # tinted glass and a reflection streak
        cv.px[q] = mix(cv.px[q], rgb('#bcd6f2'), 0.12)
        if 0 <= (q[0] - q[1] * 0.8) - 20 <= 2 or 0 <= (q[0] - q[1] * 0.8) - 26 <= 1:
            cv.px[q] = mix(cv.px[q], WHITE, 0.55)
    for q in outline_of(glass):
        if q[1] <= 83: cv.px[q] = rgb('#1b1d24')
    cv.line([(10, 88), (110, 88)], rgb('#6b7079'))
    for x in range(20, 100): cv.px[(x, 84)] = rgb('#e9edf2')         # light bar
    text3(cv, 44, 90, 'CYBERCAB', rgb('#2b2f38'))
    for wx in (30, 90):  # wheels with aero covers
        cv.part(ellipse(wx, 99, 9, 9), rgb('#1d1e22'))
        cv.part(ellipse(wx, 99, 5.5, 5.5), rgb('#c9cdd3'), rgb('#4a4d55'))
        cv.px[(wx, 99)] = rgb('#4a4d55')
    for (x, y) in ((108, 92), (109, 93)): cv.px[(x, y)] = rgb('#ff5a5a')
    for (x, y) in ((11, 92), (12, 92)): cv.px[(x, y)] = rgb('#fff6d6')
    return cv.px


# 11. 学习 Stanford：抱头鼠窜 -------------------------------------------------------
BRONZE = [rgb('#1f2a22'), rgb('#2f3d31'), rgb('#425443'), rgb('#5d725b'), rgb('#7f9479')]
SAND = [rgb('#b8986c'), rgb('#c9aa7c'), rgb('#d9bd90'), rgb('#e6cfa6')]


def sc_stanford():
    px = {}
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#7fb8ea'), rgb('#9cc9ef'), rgb('#bddcf5')], y / 50, x, y)
    cv = Canvas(px)
    # the sandstone arcade with a red tile roof
    for y in range(22, 92):
        for x in range(S):
            px[(x, y)] = pick(SAND, 0.55 + 0.25 * snoise(x, y, 3, 2, 40) - (y - 22) * 0.003, x, y)
            if (y - 22) % 5 == 0 and y < 40: px[(x, y)] = SAND[0]
    for y in range(14, 23):
        for x in range(S):
            px[(x, y)] = rgb('#b4532f') if (x + (y % 2) * 2) % 4 else rgb('#8e3d22')
    for x in range(S): px[(x, 22)] = rgb('#6f2e18')
    for ax in range(-4, S + 20, 24):  # arches
        arch = cells_where(lambda x, y: (abs(x - ax) <= 8 and 52 <= y <= 92) or ((x - ax) ** 2 + (y - 52) ** 2 <= 64 and y < 52), ax - 9, 42, ax + 9, 92)
        for (x, y) in arch:
            if 0 <= x < S: px[(x, y)] = pick([rgb('#4a3826'), rgb('#5c4730'), rgb('#6e5639')], 0.3 + (y - 42) / 120, x, y)
        for (x, y) in outline_of(arch):
            if 0 <= x < S and y < 92: px[(x, y)] = SAND[0]
    for y in range(92, S):  # paving
        for x in range(S):
            px[(x, y)] = pick([rgb('#c8b89c'), rgb('#d6c8ad'), rgb('#e2d6be')], 0.5 + 0.2 * snoise(x, y, 4, 1, 41), x, y)
            if (y - 92) % 7 == 0 or (x + (y - 92) // 7 * 5) % 14 == 0: px[(x, y)] = rgb('#b4a487')
    # the bronze figure on its plinth, bent over, both hands clutching its head
    cv.part(rect(16, 86, 44, 104), lambda q: pick([rgb('#9c968a'), rgb('#b3ad9f'), rgb('#c9c3b4')], 0.6 - (q[0] - 16) / 50, q[0], q[1]))
    br = lambda q: pick(BRONZE, 0.75 - (q[0] - 18) / 30 - (q[1] - 30) / 160, q[0], q[1])
    robe = taper((32, 50), (30, 86), 6.5, 10)
    legs = cap((26, 76), (24, 86), 3) | cap((35, 76), (37, 86), 3)
    cv.part(legs, br)
    cv.part(robe, br)
    head = ellipse(34, 44, 5.5, 6)
    cv.part(head, br)
    for side in (-1, 1):  # arms raised, hands clamped on the head
        el = (32 + side * 13, 46)
        cv.part(cap((32 + side * 6, 54), el, 2.6) | cap(el, (34 + side * 5, 39), 2.4), br)
        cv.part(ellipse(34 + side * 4.5, 39, 3, 2.6), br)
    for (x, y) in ((31, 44), (35, 44)): cv.px[(x, y)] = BRONZE[0]
    cv.line([(31, 48), (34, 49), (37, 48)], BRONZE[0])
    for q in ((36, 58), (34, 66), (30, 72), (38, 70)): cv.px[q] = BRONZE[4]
    # the mouse doing the same, scurrying away
    s = 1.05
    cx, top = 82, 46
    by = top + 25 * s
    h = Head(cx, top, 10, s)
    spec = {
        's': s, 'head': (cx, top, 10), 'eyes': 'squeeze', 'mouth': 'wobble',
        'body': ((cx + 2, by + 4), (cx + 4, by + 12), 5.0, 7.8),
        'legs': [((cx, by + 16), (cx - 8, by + 19), 0.2), ((cx + 7, by + 15), (cx + 13, by + 20), -0.2)],
        'arms': [((cx - 3, by + 5), h.l2w(-14, 6), 'open'), ((cx + 8, by + 5), h.l2w(14, 6), 'open')],
        'tail': [(cx + 8, by + 18), (cx + 16, by + 22), (cx + 24, by + 18), (cx + 30, by + 20)],
        'order': ['tail', 'legs', 'body', 'ears', 'head', 'arms'],
    }
    # a little backpack peeking out behind
    cv.part(ellipse(cx + 11, by + 8, 5, 6.5), rgb('#8c1515'))
    mouse(cv, spec)
    motion(cv, [(cx + 22, by - 2, cx + 30, by - 2), (cx + 24, by + 3, cx + 34, by + 3), (cx + 22, by + 8, cx + 30, by + 8)])
    sweat(cv, cx - 18, top + 8); sweat(cv, cx + 20, top + 2)
    return cv.px


# 12. 讲 poster 讲错了 -----------------------------------------------------------
def sc_poster():
    px = flat_bg(rgb('#e8e6e1'), rgb('#cfccc5'), 50)
    for y in range(104, S):
        for x in range(S): px[(x, y)] = pick([rgb('#7d8597'), rgb('#8b93a5')], 0.5 + 0.3 * snoise(x, y, 4, 1, 51), x, y)
    cv = Canvas(px)
    # poster board
    cv.part(rect(6, 8, 84, 76), rgb('#f7f6f2'), rgb('#3d3f45'))
    for x in (10, 80): cv.part(rect(x, 76, x + 2, 106), rgb('#5a5d64'))
    cv.fill(rect(7, 9, 83, 18), rgb('#25407a'))
    for (x0, x1, y) in ((12, 60, 12), (14, 48, 15)): cv.fill(rect(x0, y, x1, y), rgb('#e9eef8'))
    cv.part(ellipse(76, 13, 3, 3), rgb('#c7334b'))
    # three columns: figure, plot, text
    cv.part(rect(10, 22, 34, 44), rgb('#e1e8f4'), rgb('#7e8aa3'))
    for k, h in enumerate((8, 14, 10, 18)):
        cv.fill(rect(13 + k * 5, 42 - h, 15 + k * 5, 42), [rgb('#3f6fd0'), rgb('#2f9a6a'), rgb('#d0662f'), rgb('#c7334b')][k])
    cv.part(rect(38, 22, 62, 44), rgb('#ffffff'), rgb('#7e8aa3'))
    cv.line([(40, 42), (46, 36), (50, 38), (55, 28), (60, 26)], rgb('#c7334b'))
    cv.line([(40, 42), (46, 40), (52, 37), (60, 35)], rgb('#3f6fd0'))
    for y in range(24, 44, 3): cv.fill(rect(66, y, 80, y), rgb('#a2a8b4'))
    for y in range(50, 72, 3): cv.fill(rect(10, y, 50 + (y * 7) % 20, y), rgb('#a2a8b4'))
    cv.part(rect(56, 50, 80, 72), rgb('#fff3d4'), rgb('#c48a1e'))   # the box it got wrong
    for y in range(54, 70, 3): cv.fill(rect(59, y, 77, y), rgb('#c9a35c'))
    # the mouse, pointer on the wrong box, sweating buckets
    s = 1.2
    cx, top = 98, 38
    l, r = shoulders(cx, top, s)
    by = top + 25 * s
    spec = stand(cx, top, s, eyes='worried', mouth='wobble', extras=('blush',),
                 arms=[(l, (l[0] - 8, l[1] - 2), 'hold'), (r, (r[0] + 2, r[1] + 10))])
    spec['head'] = (cx, top, -6)
    mouse(cv, spec)
    hx, hy = l[0] - 8, l[1] - 2
    cv.line([(hx, hy), (70, 62)], rgb('#6b4426'))
    cv.px[(70, 62)] = RED
    for (x, y) in ((80, 34), (116, 40), (114, 52), (84, 46)): sweat(cv, x, y)
    # a question floating up from the audience
    text3(cv, 108, 12, '?', OUT); text3(cv, 113, 8, '?', OUT)
    return cv.px


# 13. California dream life ----------------------------------------------------------
def palm(cv, x, base, h, lean, col=rgb('#2b1d2e'), leaf=rgb('#2b1d2e')):
    pts = [(x + lean * (t ** 1.6), base - h * t) for t in [i / 30 for i in range(31)]]
    for i, (px_, py_) in enumerate(pts):
        w = 2.2 - i / 30 * 0.9
        cv.fill(ellipse(px_, py_, w, 1.0), col)
    tx, ty = pts[-1]
    for ang, L in ((-170, 16), (-140, 18), (-100, 14), (-60, 18), (-20, 16), (10, 14), (160, 12)):
        a = math.radians(ang)
        frond = []
        for i in range(25):
            t = i / 24
            frond.append((tx + math.cos(a) * L * t, ty + math.sin(a) * L * t + 7 * t * t))
        for i, (fx, fy) in enumerate(frond):
            cv.fill(ellipse(fx, fy, 1.2 + 1.3 * math.sin(math.pi * i / 24), 0.9), leaf)
    cv.fill(ellipse(tx - 1, ty + 2, 2, 2), rgb('#3d2a20'))


def sc_california():
    px = {}
    SUN = [rgb(h) for h in ('#5b3d8f', '#a04f8f', '#e0667a', '#f68c63', '#fbb35c', '#fdd77a')]
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick(SUN, 1 - y / 70, x, y)
    cv = Canvas(px)
    cv.fill(ellipse(64, 64, 16, 16), rgb('#ffe28a'))
    for k, y in enumerate((56, 60, 63, 66)):   # stripes across the setting sun
        cv.fill({(x, y) for x in range(44, 85)} & ellipse(64, 64, 16, 16), mix(rgb('#ffe28a'), rgb('#f68c63'), 0.6))
    for y in range(66, 84):
        for x in range(S):
            c = pick([rgb('#6a3f86'), rgb('#9b4f86'), rgb('#e07a6a')], 0.3 + 0.5 * (1 - (y - 66) / 18), x, y)
            if abs(x - 64) < 16 - (y - 66) * 0.6 and snoise(x, y, 4, 1, 60) > 0.5: c = rgb('#ffd98a')
            px[(x, y)] = c
    for y in range(84, S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#c58a6a'), rgb('#d9a079'), rgb('#e8b78c')], 0.4 + 0.3 * snoise(x, y, 3, 2, 61) + (y - 84) * 0.01, x, y)
    palm(cv, 12, 100, 70, 14)
    palm(cv, 108, 96, 58, -12)
    # a hammock slung between the palms, the mouse dozing in it
    sag = lambda x: 74 + 12 * math.sin(math.pi * (x - 16) / 88)
    ham = cells_where(lambda x, y: 18 <= x <= 104 and sag(x) - 3 <= y <= sag(x) + 1, 16, 70, 106, 90)
    cv.line([(14, 50), (20, sag(20))], rgb('#e9e0c8')); cv.line([(104, 50), (102, sag(102))], rgb('#e9e0c8'))
    s = 1.05
    ang = -28
    aa = math.radians(ang)
    nose = (44, 74)
    hx, hy = nose[0] + 26 * s * math.sin(aa), nose[1] - 26 * s * math.cos(aa)
    spec = {
        's': s, 'head': (hx, hy, ang), 'eyes': 'closed', 'mouth': 'smile', 'extras': ('blush',),
        'body': ((48, 78), (62, 84), 5.0, 7.8),
        'legs': [((64, 86), (86, 80), 0.3), ((66, 84), (88, 76), 0.3)],
        'arms_back': [((44, 78), (32, 62), 'paw')],
        'arms': [((54, 80), (60, 85), 'paw')],
        'tail': [(62, 88), (64, 96), (58, 100), (60, 104)],
        'order': ['tail', 'arms_back', 'body', 'legs', 'ears', 'head', 'arms'],
    }
    mouse(cv, spec)
    cv.part(ham, lambda q: rgb('#f4e9cf') if (q[0] // 3) % 2 else rgb('#e57a5a'), rgb('#6a3a2a'))
    zz(cv, 70, 46, rgb('#4a2a5a'))
    # a cold drink stuck in the sand
    cv.part(rect(98, 100, 102, 108), rgb('#f6c94a'))
    cv.line([(101, 100), (104, 95)], rgb('#e2413d'))
    return cv.px


# 14. I hate kids -----------------------------------------------------------------
def sc_hatekids():
    px = flat_bg(rgb('#fde8ec'), rgb('#f7cbd5'), 70)
    for y in range(102, S):
        for x in range(S): px[(x, y)] = pick([rgb('#e3b8c4'), rgb('#ecc6d0')], 0.5 + 0.3 * snoise(x, y, 5, 1, 71), x, y)
    cv = Canvas(px)
    # the wailing kid, big head, mouth wide, tears spraying
    kx, ky = 30, 56
    cv.part(taper((kx, ky + 14), (kx, ky + 38), 9, 12), rgb('#7cc35c'))
    for side in (-1, 1):
        cv.part(cap((kx + side * 4, ky + 36), (kx + side * 5, ky + 46), 2.8), rgb('#4a7bd0'))
        cv.part(ellipse(kx + side * 6, ky + 47, 3.4, 1.8), rgb('#e2413d'))
        cv.part(cap((kx + side * 9, ky + 18), (kx + side * 15, ky + 8), 2.4), rgb('#7cc35c'))
        cv.part(ellipse(kx + side * 15, ky + 7, 2.6, 2.6), SKIN[0])
    cv.part(ellipse(kx, ky, 17, 16), SKIN[0])
    cv.fill(ellipse(kx, ky - 11, 13, 6) & ellipse(kx, ky, 17, 16), rgb('#5b3a24'))
    cv.put([(kx - 2, ky - 18), (kx - 1, ky - 19), (kx, ky - 20), (kx + 1, ky - 19)], rgb('#5b3a24'))
    cv.line([(kx - 10, ky - 2), (kx - 6, ky), (kx - 3, ky - 2)]); cv.line([(kx + 3, ky - 2), (kx + 6, ky), (kx + 10, ky - 2)])
    cv.part(ellipse(kx, ky + 8, 6.5, 5.5), rgb('#7a2a30'))
    cv.fill(ellipse(kx, ky + 11, 3.8, 2.2), rgb('#e0707a'))
    cv.fill(rect(kx - 3, ky + 3, kx + 3, ky + 3), WHITE)
    for side in (-1, 1):   # tears gushing sideways
        for k in range(6):
            x = kx + side * (10 + k * 2.5)
            y = ky + 0 - k * 1.2 + k * k * 0.35
            cv.fill(ellipse(x, y, 1.4, 1.4), SWEAT_D if k % 2 else SWEAT_L)
    cv.fill(ellipse(kx - 12, ky + 4, 2, 1.2), CHEEK); cv.fill(ellipse(kx + 12, ky + 4, 2, 1.2), CHEEK)
    # sound waves
    for r_ in (6, 11, 16):
        for t in range(-6, 7):
            a = t / 10
            x, y = 54 + r_ * math.cos(a), ky + 6 + r_ * math.sin(a)
            cv.px[(int(x), int(y))] = rgb('#d6332f')
    # the mouse plugging its ears, eyes squeezed
    s = 1.2
    cx, top = 90, 40
    h = Head(cx, top, 0, s)
    by = top + 25 * s
    spec = stand(cx, top, s, eyes='squeeze', mouth='wobble',
                 arms=[((cx - 6 * s, by + 5 * s), h.l2w(-16, 8), 'paw'), ((cx + 6 * s, by + 5 * s), h.l2w(16, 8), 'paw')])
    mouse(cv, spec)
    for side in (-1, 1):
        x, y = h.l2w(side * 20, 4)
        motion(cv, [(x + side * 2, y - 4, x + side * 5, y - 6), (x + side * 3, y, x + side * 6, y)])
    return cv.px


# 15. 太干了 (nosebleed) ---------------------------------------------------------------
def sc_dry():
    px = {}
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#f6b86a'), rgb('#f9c983'), rgb('#fbd9a0'), rgb('#fde8c2')], 0.9 - y / 110, x, y)
    cv = Canvas(px)
    cv.part(ellipse(100, 18, 10, 10), rgb('#fff1a8'), rgb('#f6c94a'))
    for k in range(8):
        a = k * math.pi / 4
        cv.line([(100 + math.cos(a) * 13, 18 + math.sin(a) * 13), (100 + math.cos(a) * 17, 18 + math.sin(a) * 17)], rgb('#f6c94a'))
    for y in range(96, S):  # parched, cracked ground
        for x in range(S):
            px[(x, y)] = pick([rgb('#c98f56'), rgb('#d9a46a'), rgb('#e6b880')], 0.5 + 0.3 * snoise(x, y, 5, 2, 80), x, y)
    rnd = random.Random(81)
    for _ in range(9):
        x, y = rnd.randrange(0, S), rnd.randrange(98, S)
        pts = [(x, y)]
        for _ in range(4):
            x += rnd.choice((-3, -2, 2, 3)); y += rnd.choice((-1, 0, 1, 2))
            pts.append((x, y))
        cv.line(pts, rgb('#8a5a32'))
    s = 1.65
    cx, top = 56, 12
    h = Head(cx, top, 0, s)
    by = top + 25 * s
    l, r = shoulders(cx, top, s)
    spec = stand(cx, top, s, eyes='spiral', mouth=None,
                 arms=[(l, (l[0] - 4, l[1] + 12)), (r, (r[0] + 12, r[1] - 2), 'hold')])
    spec['legs'] = [((cx - 4 * s, by + 16 * s), (cx - 5 * s, by + 19.5 * s)), ((cx + 4 * s, by + 16 * s), (cx + 5 * s, by + 19.5 * s))]
    mouse(cv, spec)
    # two red streams from the nose
    nx, ny = h.l2w(0, 26.5)
    for side in (-1, 1):
        pts = [(nx + side * 1.2, ny + 1 + k) for k in range(9)]
        cv.put(pts, RED)
        cv.put([(nx + side * 1.2 + (1 if side > 0 else -1) * 0.9, ny + 3 + k) for k in range(4)], rgb('#a8201d'))
        cv.fill(ellipse(nx + side * 1.4, ny + 11, 1.3, 1.6), RED)
    # a tissue in its hand, already spotted
    tx, ty = r[0] + 12, r[1] - 6
    tis = cells_where(lambda x, y: abs(x - tx) <= 4 and abs(y - ty) <= 4 and (x - tx) + (y - ty) * 0.4 < 5, tx - 5, ty - 5, tx + 5, ty + 5)
    cv.part(tis, WHITE, rgb('#9a9aa2'))
    cv.px[(int(tx), int(ty - 1))] = RED; cv.px[(int(tx) + 1, int(ty) + 1)] = RED
    hand(cv, (r[0] + 12, r[1] - 2), 0, 'hold', s)
    # heat shimmer
    for x0 in (12, 22, 96):
        cv.line([(x0 + int(1.5 * math.sin(y / 2.5)), y) for y in range(60, 86)], rgb('#f4a050'))
    return cv.px


# 16. 趴在舷窗上看外面 -------------------------------------------------------------------
def sc_window():
    px = {}
    for y in range(S):
        for x in range(S):
            px[(x, y)] = pick([rgb('#dfe5ec'), rgb('#eef2f6'), rgb('#f8fafc')], 0.7 - (y / S) * 0.5 + (snoise(x, y, 20, 20, 90) - 0.5) * 0.2, x, y)
    cv = Canvas(px)
    for y in (10, 108):
        cv.line([(0, y), (119, y)], rgb('#b9c2cc'))
    for x in range(0, S, 7):
        for y in (12, 106): cv.px[(x, y)] = rgb('#9aa5b2')
    cv.fill(rect(0, 96, 119, 100), rgb('#2d5aa8'))           # livery stripe
    # the porthole
    win_o = cells_where(lambda x, y: ((x - 60) / 33) ** 2 + ((y - 52) / 40) ** 2 <= 1 and abs(x - 60) <= 30, 24, 10, 96, 94)
    win = cells_where(lambda x, y: ((x - 60) / 27) ** 2 + ((y - 52) / 34) ** 2 <= 1 and abs(x - 60) <= 24, 30, 16, 90, 88)
    cv.part(win_o, rgb('#c9d0d8'), rgb('#7f8996'))
    # behind the glass: the cabin, and the mouse squished against it
    inside = Canvas({q: pick([rgb('#4a5268'), rgb('#5a6380'), rgb('#6b7595')], 0.5 + (q[1] - 20) / 140, q[0], q[1]) for q in win})
    s = 1.45
    cx, top = 60, 24
    hh = Head(cx, top, 0, s)
    spec = stand(cx, top, s, eyes='wide', mouth='open', extras=('blush',), tail=False,
                 arms=[((cx - 9, top + 44), hh.l2w(-19, 21), 'open'), ((cx + 9, top + 44), hh.l2w(19, 21), 'open')])
    spec['legs'] = []
    mouse(inside, spec)
    # nose and palms flattened on the glass
    nx, ny = hh.l2w(0, 26.5)
    inside.part(ellipse(nx, ny, 4.2, 2.8), PINK)
    for side in (-1, 1):
        px_, py_ = hh.l2w(side * 19, 21)
        inside.fill(ellipse(px_, py_, 2.0, 2.0), PINK)
    for q in win:
        c = inside.px.get(q)
        if c is not None: cv.px[q] = c
    for q in win:   # glass sheen
        if 0 <= (q[0] + q[1] * 0.6) - 62 <= 2 or 0 <= (q[0] + q[1] * 0.6) - 68 <= 0:
            cv.px[q] = mix(cv.px[q], WHITE, 0.45)
    for q in outline_of(win):
        cv.px[q] = rgb('#3b4250')
    # breath fog on the glass
    for q in ellipse(nx, ny + 5, 8, 3.5) & win:
        cv.px[q] = mix(cv.px[q], WHITE, 0.4)
    # the wing sweeping across the bottom, a cloud drifting past
    wing = cells_where(lambda x, y: y >= 92 - (x - 40) * 0.25 and y <= 104 - (x - 40) * 0.18 and x >= 40, 40, 70, 125, 110)
    cv.part(wing, lambda q: pick([rgb('#aeb7c2'), rgb('#c5ccd5'), rgb('#dde2e8')], 0.7 - (q[1] - 80) / 40, q[0], q[1]), rgb('#4c5462'))
    cv.part(rect(112, 72, 116, 84), rgb('#2d5aa8'), rgb('#4c5462'))   # winglet
    for (x, y, r) in ((8, 30, 6), (16, 28, 7), (24, 31, 5), (104, 60, 6), (112, 58, 7)):
        cv.fill(ellipse(x, y, r, r * 0.7), WHITE)
    return cv.px


SCENES = [
    ('01-经济舱头等舱', sc_economy), ('02-哎呀大姐', sc_aiya), ('03-生气', sc_angry), ('04-Nyahhh', sc_nyah),
    ('05-想吃小孩', sc_eatkid), ('06-金鼠门', sc_goldengate), ('07-弱小者退让', sc_retreat), ('08-Manhattan-beach', sc_manhattan),
    ('09-InNOut有了我的Oscar呢', sc_oscar), ('10-Cybercab', sc_cybercab), ('11-学习Stanford抱头鼠窜', sc_stanford), ('12-讲poster讲错了', sc_poster),
    ('13-California-dream-life', sc_california), ('14-I-hate-kids', sc_hatekids), ('15-太干了', sc_dry), ('16-趴在舷窗上', sc_window),
]


def scene_sheet(path, items=None):
    items = items or SCENES
    tiles = [to_image(f(), k=2) for _, f in items]
    w = tiles[0].size[0]
    cols = min(4, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGBA', (w * cols + 10 * (cols - 1), w * rows + 10 * (rows - 1)), (255, 255, 255, 255))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * (w + 10), (i // cols) * (w + 10)))
    out.save(path)


CAPTIONS = {
    '01': 'Economy first class', '02': '哎呀大姐', '03': '生气！', '04': 'Nyahhh', '05': '想吃小孩',
    '06': '金鼠门', '07': '弱小者退让', '08': 'Manhattan beach', '09': 'In-N-Out有了\n我的Oscar呢',
    '10': 'Cybercab', '11': '学习Stanford\n抱头鼠窜', '12': '讲poster讲错了', '13': 'California\ndream life',
    '14': 'I hate kids', '15': '太干了', '16': '舷窗外',
}
FONT_PATH = None
for cand in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
             '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'):
    if os.path.exists(cand):
        FONT_PATH = cand; break


def caption(im, text):
    """White text with a dark outline across the bottom of a 240x240 sticker."""
    im = im.copy()
    dr = ImageDraw.Draw(im)
    lines = text.split('\n')
    size = 26 if len(lines) == 1 else 22
    while True:
        font = ImageFont.truetype(FONT_PATH, size, index=2 if FONT_PATH.endswith(".ttc") and "Noto" in FONT_PATH else 0)
        if max(dr.textlength(l, font=font) for l in lines) <= 222 or size <= 14: break
        size -= 1
    lh = size + 3
    y = im.size[1] - 8 - lh * len(lines)
    for l in lines:
        w = dr.textlength(l, font=font)
        dr.text(((im.size[0] - w) / 2, y), l, font=font, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(27, 27, 29, 255))
        y += lh
    return im


def export(out):
    plain = os.path.join(out, '无字版')
    cap_d = os.path.join(out, '带字版')
    os.makedirs(plain, exist_ok=True); os.makedirs(cap_d, exist_ok=True)
    for name, f in SCENES:
        im = to_image(f(), k=2)
        im.save(os.path.join(plain, name + '.png'))
        caption(im, CAPTIONS[name[:2]]).save(os.path.join(cap_d, name + '.png'))
    tiles = [Image.open(os.path.join(cap_d, n + '.png')) for n, _ in SCENES]
    sheet = Image.new('RGBA', (240 * 4 + 30, 240 * 4 + 30), (255, 255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 4) * 250, (i // 4) * 250))
    sheet.save(os.path.join(out, '总览-带字.png'))
    scene_sheet(os.path.join(out, '总览-无字.png'))


if __name__ == '__main__' and sys.argv[1] == 'export':
    export(sys.argv[2])

if __name__ == '__main__' and sys.argv[1] == 'scenes':
    sel = [it for it in SCENES if not sys.argv[3:] or any(a in it[0] for a in sys.argv[3:])]
    scene_sheet(sys.argv[2], sel)
