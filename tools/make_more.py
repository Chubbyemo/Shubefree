"""New mouse stickers drawn from scratch (ball roll, desk slide, robot lesson) + a sunny picnic picture.

usage: python3 make_more.py <out dir> [--sheet <dir>]
"""
import math, os, sys, random
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_gif import frame_grids, crop, to_gif

def rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

OUT, BODY, LIGHT, PINK = rgb('#1b1b1d'), rgb('#8d8d8d'), rgb('#b4b4b6'), rgb('#d6c4c4')
CHEEK, SHADOW, WHITE = rgb('#e6a3ad'), rgb('#000000'), rgb('#ffffff')
BAG = rgb('#7a6a9a')


def ring(fill, color=OUT, diag=False):
    """Outline pixels just outside a filled set."""
    out = {}
    nb = ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (-1, 1), (1, -1), (-1, -1)) if diag else ())
    for (x, y) in fill:
        for dx, dy in nb:
            q = (x + dx, y + dy)
            if q not in fill:
                out[q] = color
    return out


def line(p0, p1):
    (x0, y0), (x1, y1) = p0, p1
    n = max(abs(round(x1) - round(x0)), abs(round(y1) - round(y0)), 1)
    return [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]


def shift(g, dx, dy):
    return {(x + dx, y + dy): c for (x, y), c in g.items()}


def over(*layers):
    out = {}
    for l in layers: out.update(l)
    return out


def art(rows, ox, oy, pal):
    g = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal: g[(ox + i, oy + j)] = pal[ch]
    return g


# ---------------------------------------------------------------- 1. ball roll
R = 8.5


def ball(theta, cx, cy, eyes='open'):
    """Round mouse rotated by theta (radians, clockwise), centre (cx, cy). Light stays top-left."""
    c, s = math.cos(theta), math.sin(theta)
    def local(X, Y):  # screen pixel -> upright ball coords
        dx, dy = X + 0.5 - cx, Y + 0.5 - cy
        return c * dx + s * dy, -s * dx + c * dy
    def scr(u, v):
        return math.floor(cx + c * u - s * v), math.floor(cy + s * u + c * v)

    def eye(u, v, ex):
        if eyes == 'open':
            return abs(u - ex) < 0.75 and -2.3 < v < -0.1
        if eyes == 'dizzy':  # x x
            return (abs(abs(u - ex) - abs(v + 1.2)) < 0.55) and abs(u - ex) < 1.4 and abs(v + 1.2) < 1.4
        return abs(v + 1.4 + abs(u - ex) * 0.9) < 0.55 and abs(u - ex) < 1.5  # happy ^ ^

    body, extra = {}, {}
    for Y in range(int(cy - 16), int(cy + 16)):
        for X in range(int(cx - 16), int(cx + 16)):
            u, v = local(X, Y)
            r = math.hypot(u, v)
            dx, dy = X + 0.5 - cx, Y + 0.5 - cy
            if r <= R:
                if r > R - 1.05:
                    col = OUT
                elif eye(u, v, -3.4) or eye(u, v, 3.4):
                    col = OUT
                elif abs(v - 1.4) < 0.6 and abs(u) < 1.05:
                    col = PINK
                elif math.hypot(abs(u) - 5.5, v - 1.4) < 0.9:
                    col = CHEEK
                elif math.hypot(dx + 3.2, dy + 3.4) < 2.4:
                    col = LIGHT  # highlight, fixed to the screen
                else:
                    col = BODY
                body[(X, Y)] = col
                continue
            for ex in (-5.6, 5.6):  # ears
                if math.hypot(u - ex, v + 7.0) <= 3.1:
                    extra[(X, Y)] = LIGHT if math.hypot(u - ex, v + 7.4) <= 1.5 else BODY
            for ax in (-1, 1):  # stubby arms
                if math.hypot((u - ax * 9.0) / 1.6, (v - 2.0) / 1.3) <= 1:
                    extra[(X, Y)] = BODY
            for fx in (-3.4, 3.4):  # stubby feet
                if math.hypot((u - fx) / 2.2, (v - 8.9) / 1.4) <= 1:
                    extra[(X, Y)] = BODY
    g = over(ring({**body, **extra}), extra, body)
    tail = [(8.4, 5.0), (10.6, 6.2), (12.4, 5.0), (12.4, 3.0), (11.0, 2.4)]
    pts = [scr(u, v) for u, v in tail]
    for a, b in zip(pts, pts[1:]):
        for q in line(a, b):
            if q not in body and q not in extra: g[q] = OUT
    return g


def ground_shadow(cx, y, w):
    return {(x, y): SHADOW for x in range(round(cx - w / 2), round(cx + w / 2))}


def ball_body(theta, cx, cy, r=8.6):
    """Round body (belly patch, stubby arms/feet, tail) rotated by theta."""
    c, sn = math.cos(theta), math.sin(theta)
    def local(X, Y):
        dx, dy = X + 0.5 - cx, Y + 0.5 - cy
        return c * dx + sn * dy, -sn * dx + c * dy
    def scr(u, v):
        return math.floor(cx + c * u - sn * v), math.floor(cy + sn * u + c * v)
    body, extra = {}, {}
    for Y in range(int(cy - 12), int(cy + 12)):
        for X in range(int(cx - 12), int(cx + 12)):
            u, v = local(X, Y)
            d = math.hypot(u, v)
            if d <= r:
                if d > r - 1.05: body[(X, Y)] = OUT
                elif math.hypot(u, v - 2.6) <= 4.0: body[(X, Y)] = LIGHT
                else: body[(X, Y)] = BODY
                continue
            for ax in (-1, 1):
                if math.hypot((u - ax * (r + 0.7)) / 1.6, (v - 0.5) / 1.3) <= 1: extra[(X, Y)] = BODY
            for fx in (-3.4, 3.4):
                if math.hypot((u - fx) / 2.0, (v - r - 0.3) / 1.3) <= 1: extra[(X, Y)] = BODY
    g = over(ring({**body, **extra}), extra, body)
    tail = [(r - 0.8, 4.2), (r + 1.6, 5.4), (r + 3.4, 4.2), (r + 3.6, 2.0), (r + 2.4, 1.0)]
    pts = [scr(u, v) for u, v in tail]
    for p0, p1 in zip(pts, pts[1:]):
        for q in line(p0, p1):
            if q not in body and q not in extra: g[q] = OUT
    return g


def ball_roll():
    m0 = base_mouse()
    G = 32
    def head(kind):
        return {p: c for p, c in with_eyes(m0, kind).items() if p[1] <= 14}
    seq = []
    def fr(deg, ms, eyes='dot', hop=0):
        th = math.radians(deg)
        cx = 12 + 8.6 * th * 0.5
        cy = 22.6 - hop
        body = ball_body(th, cx, cy)
        hd = shift(head(eyes), round(cx - 12), -hop + (1 if abs(deg) >= 60 else 0))
        seq.append((over(ground_shadow(cx, G, 15 - hop), body, hd), ms))
    fr(0, 500)
    fr(0, 150, hop=1)
    fr(0, 120)
    for d in (30, 60, 90): fr(d, 100)
    fr(120, 450, 'wide')
    for d in (90, 60, 30, 0): fr(d, 100)
    for d in (-30, -60, -90): fr(d, 100)
    fr(-120, 450, 'wide')
    for d in (-90, -60, -30): fr(d, 100)
    fr(0, 150, hop=1)
    fr(0, 800, 'happy')
    return seq


# ---------------------------------------------------------------- shared mouse
ASSETS = '/home/lenovo/clawd-buddy/themes/chubby-mouse/assets'


def base_mouse():
    """Front-facing mouse without eyes or ground shadow (from the follow pose)."""
    g = frame_grids(os.path.join(ASSETS, 'mouse-idle-follow.svg'))[0][0]
    return {p: c for p, c in g.items() if c != SHADOW}


def with_eyes(g, kind, bags=False):
    g = dict(g)
    L, Rr = (6, 7, 8), (14, 15, 16)
    for xs in (L, Rr):
        for x in xs:
            for y in (7, 8, 9):
                if g.get((x, y)) in (OUT, LIGHT, BODY): g[(x, y)] = BODY
        m = xs[1]
        if kind == 'tired':
            for x in xs: g[(x, 7)] = OUT
            g[(m, 8)] = OUT
        elif kind == 'closed':
            for x in xs: g[(x, 8)] = OUT
        elif kind == 'dot':
            g[(m, 7)] = OUT; g[(m, 8)] = OUT
        elif kind == 'happy':
            g[(xs[0], 8)] = OUT; g[(m, 7)] = OUT; g[(xs[2], 8)] = OUT
        elif kind == 'wide':
            for x in xs:
                for y in (6, 7, 8, 9): g[(x, y)] = WHITE
            for x in (xs[0] - 1, xs[2] + 1):
                for y in (6, 7, 8, 9): g[(x, y)] = OUT
            for x in xs: g[(x, 5)] = OUT; g[(x, 10)] = OUT
            g[(m, 7)] = OUT; g[(m, 8)] = OUT
        if bags:
            for x in xs: g[(x, 10 if kind == 'wide' else 9)] = BAG
    return g


def lying_mouse():
    """The original lying-down pose (end of the collapse), without the bed."""
    here = os.path.dirname(os.path.abspath(__file__))
    g = frame_grids(os.path.join(here, 'lying.svg'))[0][0]
    return {p: c for p, c in g.items() if p[1] <= 13 and c != SHADOW}


def rot90(g, cw=True):
    """Exact quarter turn about the origin."""
    return {((-y, x) if cw else (y, -x)): c for (x, y), c in g.items()}


def window(g, x0, y0, w, h):
    return {(x, y): c for (x, y), c in g.items() if x0 <= x < x0 + w and y0 <= y < y0 + h}


# ---------------------------------------------------------------- 2. desk slide
WOOD, WOOD_D, WOOD_DD = rgb('#d39b5e'), rgb('#a8733f'), rgb('#7f5530')
SILVER, SILVER_D = rgb('#c9ccd2'), rgb('#9da2ab')
CHAIR, CHAIR_L = rgb('#3d4552'), rgb('#5b6576')
CHEESE, HOLE = rgb('#f8d088'), rgb('#f2a93b')
GLOW = rgb('#8a95ab')
COFFEE, MUG = rgb('#6b4226'), rgb('#f4f4f4')


def outlined(fill):
    return over(ring(fill), fill)


def desk_scene(steam):
    back, front = {}, {}
    # office chair back, visible once the mouse slides down
    chair = {(x, y): (CHAIR_L if y == 3 or x == 5 else CHAIR) for x in range(5, 20) for y in range(3, 18)}
    back.update(outlined(chair))
    # desk with a front panel and a drawer
    desk = {}
    for x in range(-3, 26):
        for y in range(18, 34):
            desk[(x, y)] = WOOD if y <= 19 else (WOOD_D if y == 20 else WOOD)
    for x in range(-1, 24):
        desk[(x, 33)] = WOOD_D
    for x in range(3, 20):
        desk[(x, 23)] = WOOD_D; desk[(x, 28)] = WOOD_D
    for y in range(23, 29):
        desk[(3, y)] = WOOD_D; desk[(19, y)] = WOOD_D
    for x in (10, 11, 12): desk[(x, 25)] = WOOD_DD
    front.update(outlined(desk))
    # laptop lid (back side) with a cheese logo
    lid = {(x, y): SILVER for x in range(4, 21) for y in range(12, 18)}
    for x in range(4, 21): lid[(x, 17)] = SILVER_D
    front.update(outlined(lid))
    front.update(art(['  o  ', ' oCo ', 'oChCo', 'ooooo'], 10, 12, {'o': OUT, 'C': CHEESE, 'h': HOLE}))
    # mug with steam
    mug = {(x, y): MUG for x in range(-1, 3) for y in range(14, 18)}
    for x in range(-1, 3): mug[(x, 14)] = COFFEE
    m = outlined(mug)
    for q in ((-3, 15), (-3, 16), (-2, 14), (-2, 17)): m[q] = OUT
    front.update(m)
    wisps = {0: [(-1, 12), (0, 11), (0, 10), (-1, 9), (-1, 8), (0, 7), (2, 12), (1, 11), (2, 10), (2, 9), (1, 8)],
             1: [(0, 12), (-1, 11), (-1, 10), (0, 9), (0, 8), (-1, 7), (1, 12), (2, 11), (1, 10), (1, 9), (2, 8), (2, 7)],
             2: [(-1, 12), (-1, 11), (0, 10), (0, 9), (-1, 8), (2, 12), (2, 11), (1, 10), (2, 9), (2, 8), (1, 7), (1, 6)]}
    for i, (x, y) in enumerate(wisps[steam % 3]):
        front[(x, y)] = rgb('#9aa3b0') if y >= 9 else rgb('#c3c9d2')
    floor = {(x, 34): SHADOW for x in range(-5, 32)}
    return back, front, floor


def glow(g):
    return {p: (GLOW if c == BODY else c) for p, c in g.items()}


def desk_slide():
    """Exhausted at the laptop, then slowly sinks behind the desk and is gone."""
    m0 = base_mouse()
    seq = []
    t = [0]
    def fr(mouse, ms):
        back, front, floor = desk_scene(t[0]); t[0] += 1
        seq.append((window(over(back, mouse, floor, front), -6, -5, 38, 40), ms))
    tired = glow(with_eyes(m0, 'tired', True))
    shut = glow(with_eyes(m0, 'closed', True))
    for ms in (300, 300, 300): fr(tired, ms)
    fr(shut, 140)
    for ms in (300, 300): fr(tired, ms)
    fr(shut, 140)
    fr(tired, 300)
    for dy, ms in ((1, 450), (2, 300), (3, 260), (5, 220), (7, 200), (9, 180), (11, 180), (13, 200), (15, 260), (17, 300)):
        fr(shift(shut, 0, dy), ms)
    for ms in (300, 300, 300, 300): fr({}, ms)
    return seq


# ---------------------------------------------------------------- 3. robot lesson
R_DARK, R_MID, R_SIL, R_JOINT = rgb('#33373e'), rgb('#4a5059'), rgb('#c5cad3'), rgb('#22252a')
LED, STICK, STICK_TIP = rgb('#49d6e8'), rgb('#a8733f'), rgb('#f4f4f4')
GLASS, CHECK, SWEAT, STAR = rgb('#1b1b1d'), rgb('#58c46b'), rgb('#6ab4f0'), rgb('#f5c518')


def capsule(g, p0, p1, r, col):
    (x0, y0), (x1, y1) = p0, p1
    L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1e-9
    for Y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
        for X in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
            px, py = X + 0.5, Y + 0.5
            t = max(0, min(1, ((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / L2))
            if math.hypot(px - x0 - t * (x1 - x0), py - y0 - t * (y1 - y0)) <= r:
                g[(X, Y)] = col


POSES = {
    #        L shoulder,elbow,hand          R shoulder,elbow,hand          L hip,knee,ankle            R hip,knee,ankle   torso dy
    'stand': ([(-5, 3), (-6, 7.5), (-6, 12)], [(5, 3), (6, 7.5), (6, 12)], [(-2, 12), (-2, 17.5), (-2, 22.5)], [(2, 12), (2, 17.5), (2, 22.5)], 0),
    'arm':   ([(-5, 3), (-6, 7.5), (-6, 12)], [(5, 3), (7, -1.5), (7.5, -6)], [(-2, 12), (-2, 17.5), (-2, 22.5)], [(2, 12), (2, 17.5), (2, 22.5)], 0),
    'leg':   ([(-5, 3), (-8, 6), (-11, 7)], [(5, 3), (8, 6), (11, 7)], [(-2, 12), (-2, 17.5), (-2, 22.5)], [(2, 12), (6, 15), (6, 19.5)], 0),
    'sit':   ([(-5, 11), (-8, 14), (-9, 18)], [(5, 11), (8, 14), (9, 18)], [(-2, 20), (-5, 21), (-8, 22.5)], [(2, 20), (5, 21), (8, 22.5)], 8),
}


def robot(pose, tilt=0.0):
    """Slim humanoid. Origin at the neck; feet rest on y=24."""
    la, ra, ll, rl, dy = POSES[pose]
    fill = {}
    # legs behind the torso
    for leg in (ll, rl):
        hip, knee, ank = leg
        capsule(fill, hip, knee, 1.4, R_MID)
        capsule(fill, knee, ank, 1.3, R_DARK)
        fill[(math.floor(knee[0]), math.floor(knee[1]))] = R_SIL
        fx = math.floor(ank[0]); fy = math.floor(ank[1]) + 1
        for x in range(fx - 2, fx + 2):
            fill[(x, fy)] = R_DARK
        if pose != 'sit' or True:
            fill[(fx - 2, fy)] = R_JOINT
    # torso
    for y in range(1 + dy, 12 + dy):
        w = 4 if y < 9 + dy else 3
        for x in range(-w, w):
            fill[(x, y)] = R_DARK
    for y in range(2 + dy, 6 + dy):
        for x in range(-3, 3):
            fill[(x, y)] = R_SIL if y < 5 + dy else R_MID
    fill[(-1, 3 + dy)] = LED; fill[(0, 3 + dy)] = LED
    for x in range(-3, 3):
        fill[(x, 9 + dy)] = R_JOINT
    # arms in front
    for arm in (la, ra):
        sh, el, ha = arm
        capsule(fill, sh, el, 1.25, R_MID)
        capsule(fill, el, ha, 1.15, R_DARK)
        fill[(math.floor(sh[0]), math.floor(sh[1]))] = R_SIL
        fill[(math.floor(sh[0]) - (1 if sh[0] < 0 else 0), math.floor(sh[1]))] = R_SIL
    # head: rounded helmet with a black visor and an LED strip
    hy = -4 + dy
    for y in range(hy - 4, hy + 4):
        for x in range(-4, 4):
            if math.hypot((x + 0.5) / 4.0, (y + 0.5 - hy) / 4.0) <= 1.0:
                fill[(x, y)] = R_SIL
    for y in range(hy - 2, hy + 2):
        for x in range(-3, 3):
            if math.hypot((x + 0.5) / 3.0, (y + 0.5 - hy + 0.2) / 2.2) <= 1.0:
                fill[(x, y)] = R_JOINT
    for x in range(-2, 2):
        fill[(x, hy - 1)] = LED
    fill[(0, hy + 4)] = R_DARK; fill[(-1, hy + 4)] = R_DARK
    g = over(ring(fill), fill)
    if tilt:
        g = rotate(g, tilt, (0, 24))
    return g


def rotate(g, th, pivot):
    """Rotate a pixel dict about pivot by th radians (inverse nearest sampling)."""
    c, s = math.cos(th), math.sin(th)
    xs = [x for x, y in g]; ys = [y for x, y in g]
    px, py = pivot
    out = {}
    for Y in range(min(ys) - 12, max(ys) + 12):
        for X in range(min(xs) - 12, max(xs) + 12):
            dx, dy = X + 0.5 - px, Y + 0.5 - py
            u, v = c * dx + s * dy + px, -s * dx + c * dy + py
            q = (math.floor(u), math.floor(v))
            if q in g:
                out[(X, Y)] = g[q]
    return out


def glasses(g, glint=False):
    g = dict(g)
    for x0 in (5, 13):
        for x in range(x0, x0 + 5):
            g[(x, 6)] = GLASS; g[(x, 10)] = GLASS
        for y in range(6, 11):
            g[(x0, y)] = GLASS; g[(x0 + 4, y)] = GLASS
        for x in range(x0 + 1, x0 + 4):
            for y in range(7, 10):
                g[(x, y)] = rgb('#a9c4d6')
        g[(x0 + 2, 8)] = OUT
        if glint:
            g[(x0 + 1, 7)] = WHITE; g[(x0 + 2, 7)] = WHITE; g[(x0 + 1, 8)] = WHITE
    for x in range(10, 13):
        g[(x, 7)] = GLASS
    g[(4, 7)] = GLASS; g[(18, 7)] = GLASS
    return g


def pointer(g, to):
    g = dict(g)
    pts = line((16, 19), to)
    for q in pts[:-1]:
        g[q] = STICK
    g[pts[-1]] = STICK_TIP
    g[(16, 19)] = OUT; g[(16, 20)] = OUT
    return g


def check(ox, oy):
    return art(['      o', '     oC', 'o   oC ', 'oC oC  ', ' oCC   ', '  o    '], ox, oy, {'o': CHECK, 'C': CHECK})


def stars(ox, oy, phase):
    pts = [(-5, 0), (0, -2), (5, 0), (0, 2)]
    out = {}
    for i, (x, y) in enumerate(pts):
        if (i + phase) % 2 == 0:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                out[(ox + x + dx, oy + y + dy)] = STAR if (dx, dy) != (0, 0) else WHITE
    return out


def sweat(ox, oy):
    return art([' s ', 'sSs', 'sss'], ox, oy, {'s': SWEAT, 'S': WHITE})


def robot_lesson():
    m0 = base_mouse()
    RX = 32
    seq = []
    def fr(mouse, rob, ms, fx=None):
        seq.append((over(shift(rob, RX, 0), mouse, fx or {}), ms))
    teach = glasses(with_eyes(m0, 'dot'))
    glint = glasses(with_eyes(m0, 'dot'), glint=True)
    up, down = (24, 6), (28, 21)
    fr(teach, robot('stand'), 600)
    fr(glint, robot('stand'), 140)
    fr(teach, robot('stand'), 400)
    fr(pointer(teach, up), robot('stand'), 500)
    fr(pointer(teach, up), robot('arm'), 300)
    fr(pointer(teach, up), robot('arm'), 700, check(RX + 1, -15))
    fr(teach, robot('stand'), 400)
    fr(pointer(teach, down), robot('stand'), 500)
    fr(pointer(teach, down), robot('leg'), 260)
    fr(pointer(teach, down), robot('leg', math.radians(8)), 160)
    fr(pointer(teach, down), robot('leg', math.radians(-7)), 160)
    fr(pointer(teach, down), robot('leg', math.radians(12)), 160)
    fr(pointer(teach, down), robot('leg', math.radians(-12)), 140)
    fr(with_eyes(glasses(m0), 'wide'), robot('sit'), 180)
    for ph in range(4):
        fr(glasses(with_eyes(m0, 'dot')), robot('sit'), 200, stars(RX, -1, ph))
    for ph in range(3):
        fr(over(glasses(with_eyes(m0, 'closed')), sweat(22, 3)), robot('sit'), 260, stars(RX, -1, ph))
    fr(glint, robot('sit'), 500, stars(RX, -1, 1))
    return seq


# ---------------------------------------------------------------- 4. picnic picture
def picnic():
    W, H, HZ = 128, 72, 30
    rnd = random.Random(5)
    px = {}
    sky = ['#9fd3f2', '#b0dbf4', '#c2e3f5', '#d3eaf5', '#e2f0f2']
    for y in range(HZ):
        for x in range(W):
            px[(x, y)] = rgb(sky[min(4, y * 5 // HZ)])
    # sun with soft halo and rays
    SX, SY = 70, 9
    for y in range(SY - 9, SY + 10):
        for x in range(SX - 9, SX + 10):
            d = math.hypot(x - SX, y - SY)
            if d <= 4.2: px[(x, y)] = rgb('#fff3b0') if d < 3 else rgb('#ffe27a')
            elif d <= 6.5 and (x, y) in px: px[(x, y)] = rgb('#f3f4d8') if y < HZ else px[(x, y)]
    for k in range(8):
        a = k * math.pi / 4
        for r in (8, 9):
            px[(round(SX + r * math.cos(a)), round(SY + r * math.sin(a)))] = rgb('#ffe27a')
    def cloud(cx, cy, w):
        for y in range(cy - 2, cy + 2):
            for x in range(cx - w, cx + w):
                if ((x - cx) / w) ** 2 + ((y - cy) / 2.2) ** 2 <= 1 or (abs(x - cx + w / 3) < w / 2.4 and cy - 3 <= y < cy):
                    px[(x, y)] = WHITE
    cloud(44, 8, 7); cloud(96, 13, 6); cloud(20, 15, 5)
    # distant tree line
    for x in range(W):
        top = HZ - 3 - round(2.2 * abs(math.sin(x * 0.35)) + 1.5 * abs(math.sin(x * 0.13 + 1)))
        for y in range(top, HZ):
            px[(x, y)] = rgb('#5f9a5a') if y > top + 1 else rgb('#78b06a')
    # meadow
    greens = ['#8fcb6b', '#86c264', '#7db95d', '#74b056']
    for y in range(HZ, H):
        for x in range(W):
            px[(x, y)] = rgb(greens[min(3, (y - HZ) * 4 // (H - HZ))])
    for _ in range(260):
        x, y = rnd.randrange(W), rnd.randrange(HZ + 1, H)
        px[(x, y)] = rgb('#a8dc82'); 
        if y + 1 < H: px[(x, y + 1)] = rgb('#6aa64e')
    for _ in range(40):
        x, y = rnd.randrange(W), rnd.randrange(HZ + 3, H)
        c = rnd.choice(['#ffffff', '#ffe066', '#ffb3c6', '#c9a7f5'])
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, -1), (0, 1)):
            px[(x + dx, y + dy)] = rgb(c) if (dx, dy) != (0, 0) else rgb('#f2a93b')
    # trees framing the scene (canopy shaded from the sun side)
    def tree(cx, base, r, trunk_h):
        for y in range(base - trunk_h, base + 1):
            for x in range(cx - 2, cx + 2):
                px[(x, y)] = rgb('#8a5a33') if x < cx + 1 else rgb('#6b4426')
        for y in range(base - 1, base + 3):  # soft, dithered shade under the tree
            for x in range(cx - r - 2, cx + r + 3):
                e = ((x - cx) / (r + 2)) ** 2 + ((y - base - 0.5) / 2.2) ** 2
                if (x, y) in px and (e <= 0.55 or (e <= 1 and (x + y) % 2 == 0)):
                    px[(x, y)] = rgb('#68a650')
        blobs = [(cx, base - trunk_h - r + 2, r)]
        for i in range(7):
            a = i * 2 * math.pi / 7
            blobs.append((cx + 0.7 * r * math.cos(a), base - trunk_h - r + 2 + 0.6 * r * math.sin(a), r * 0.55))
        for y in range(base - trunk_h - 2 * r - 4, base - trunk_h + 6):
            for x in range(cx - 2 * r, cx + 2 * r):
                inside = [b for b in blobs if math.hypot(x - b[0], y - b[1]) <= b[2]]
                if not inside: continue
                bx, by, br = inside[-1]
                lit = ((x - bx) * 0.5 - (y - by)) / br  # light from the upper right
                c = '#7cc35c' if lit > 0.55 else '#5aa548' if lit > -0.1 else '#3f8a3c' if lit > -0.7 else '#2f6e33'
                px[(x, y)] = rgb(c)
        for _ in range(int(r * 2)):
            x, y = cx + rnd.randint(-r, r), base - trunk_h - r + rnd.randint(-r + 2, r - 2)
            if px.get((x, y)) in (rgb('#5aa548'), rgb('#7cc35c')):
                px[(x, y)] = rgb('#f28aa0') if rnd.random() < 0.3 else rgb('#9fdc78')
    tree(10, 52, 13, 14)
    tree(118, 50, 12, 13)
    tree(30, 34, 6, 5)
    tree(103, 33, 5, 4)
    # dappled sunlight
    for _ in range(18):
        x, y = rnd.randrange(30, 100), rnd.randrange(HZ + 6, H - 2)
        for dx in range(rnd.choice((2, 3))):
            if (x + dx, y) in px: px[(x + dx, y)] = rgb('#b4e38c')
    # picnic blanket (gingham)
    MX0, MX1, MY0, MY1 = 36, 92, 48, 64
    mat = {}
    for y in range(MY0, MY1):
        skew = (MY1 - y) // 3
        for x in range(MX0 + skew, MX1 - skew // 2):
            a, b = (x // 3) % 2, (y // 2) % 2
            mat[(x, y)] = rgb('#e05a5a') if a and b else rgb('#f4f4f4') if not a and not b else rgb('#f0a6a6')
    for p, c in ring(mat).items():
        px[p] = rgb('#b84444')
    px.update(mat)
    for x in range(MX0 + 2, MX1 - 2):
        px[(x, MY1)] = rgb('#5e9a47')  # shadow under the front edge
    # the mouse, lying in the sun, with a cheese snack and a drink
    lie = lying_mouse()
    xs = [x for x, y in lie]; ys = [y for x, y in lie]
    lie = shift(lie, 52 - min(xs), 58 - max(ys))
    for x in range(53, 80):
        px[(x, 59)] = rgb('#c98a8a')
    px.update(lie)
    px.update(art(['    ooo', '  ooCCo', 'ooCCCCo', 'oChCChO', 'ooooooo'], 82, 52, {'o': OUT, 'O': OUT, 'C': CHEESE, 'h': HOLE}))
    for x in range(81, 90): px[(x, 57)] = rgb('#dfe6ee')
    glass = art(['  r ', ' r  ', 'oooo', 'oJJo', 'oJJo', 'oJJo', 'oooo'], 44, 50, {'o': OUT, 'J': rgb('#ffa94d'), 'r': rgb('#e05a5a')})
    px.update(glass)
    # a butterfly
    px.update(art(['p p', ' o ', 'p p'], 98, 40, {'p': rgb('#ffb3c6'), 'o': OUT}))
    im = Image.new('RGB', (W, H))
    for (x, y), c in px.items():
        if 0 <= x < W and 0 <= y < H: im.putpixel((x, y), c)
    return im.resize((W * 15, H * 15), Image.NEAREST)


# ---------------------------------------------------------------- 5. rainy window
BACK, BACK_D, RIM = rgb('#56575b'), rgb('#444549'), rgb('#9fbb9b')


def mouse_back():
    """Back view in the original style: the same triangle head and ears seen from behind
    (no face), the same small narrow body with no limbs, and the curly tail."""
    m = base_mouse()
    # head: keep the outline and ear structure, the back of the head is plain fur
    g = {}
    face = {(x, y) for x in range(5, 18) for y in range(5, 14)}
    for (x, y), c in m.items():
        if y > 13 or (x >= 18 and y >= 10): continue
        if c == OUT and (x, y) in face and 0 < x < 22:
            # drop eyes/brows, keep only the silhouette edge
            if all((x + dx, y + dy) in m for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                g[(x, y)] = BODY; continue
        g[(x, y)] = BODY if c in (LIGHT, PINK) and y > 3 else c
    for (x, y), c in list(g.items()):  # back of the ears a touch darker
        if c == LIGHT: g[(x, y)] = BODY
    # body: narrow like the original, no arms or feet, sitting
    rows = {13: (7, 15), 14: (7, 15), 15: (7, 15), 16: (6, 16), 17: (5, 17), 18: (5, 17),
            19: (5, 17), 20: (5, 17), 21: (6, 16), 22: (7, 15)}
    body = {}
    for y, (x0, x1) in rows.items():
        for x in range(x0 + 1, x1): body[(x, y)] = BODY
    for q in ring(body):
        if q not in g or q[1] > 12: g[q] = OUT
    for q, c in body.items(): g[q] = c
    # tail: curls out from the bottom to the right, like the original
    for q in line((15, 22), (18, 23)) + line((18, 23), (21, 22)) + line((21, 22), (22, 20)) + line((22, 20), (21, 18)):
        if q not in body: g[q] = OUT
    return g


def mix(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def rainy_window(frames=8):
    """Mouse sitting on the floor, back to us, before a floor-to-ceiling window full of trees in heavy rain."""
    W, H = 128, 72
    WX0, WX1, WY0, FLOOR = 12, 116, 3, 52
    rnd = random.Random(9)
    base = {}
    # room: dim wall and wooden floor
    for y in range(H):
        for x in range(W):
            if y < FLOOR:
                base[(x, y)] = rgb('#2f3330') if (x + y) % 7 else rgb('#2c302d')
            else:
                plank = ((y - FLOOR) * 3 + (x // 23) * 5) % 4
                base[(x, y)] = rgb(['#4b3e34', '#463a30', '#4f4237', '#43372e'][plank])
    for y in range(FLOOR, H):
        if (y - FLOOR) % 4 == 3:
            for x in range(W): base[(x, y)] = rgb('#3a2f27')
    # outside: a deep, dense wood, every tree its own colour, trunks and branches showing
    out = {}
    for y in range(WY0, FLOOR):
        for x in range(WX0, WX1):
            out[(x, y)] = mix(rgb('#4f6d4f'), rgb('#132817'), (y - WY0) / (FLOOR - WY0))
    PALS = [  # (shadow, mid, light)
        ('#163d22', '#22582f', '#33733d'),   # deep green
        ('#123630', '#1d4d43', '#2c6657'),   # blue-green
        ('#2f3c16', '#475a22', '#62782f'),   # olive
        ('#24451a', '#376424', '#4f8530'),   # leaf green
        ('#0f3121', '#194832', '#266245'),   # emerald
        ('#33451a', '#4e6b23', '#6d8f2e'),   # yellow-green
    ]
    BARK = [('#2a201a', '#3d2f25', '#56443a'), ('#26241f', '#38352e', '#4e4a40')]

    def tree(cx, base, r, trunk_h, pal, bark, mist):
        sh, md, lt = (rgb(c) for c in pal)
        bd, bm, bl = (rgb(c) for c in bark)
        fog = rgb('#7f9a80')
        top = base - trunk_h
        # trunk with a lit right edge, plus two branches reaching into the crown
        tw = max(2, round(r / 3.2))
        for y in range(top - r // 2, base):
            for x in range(cx - tw // 2, cx - tw // 2 + tw):
                c = bl if x == cx - tw // 2 + tw - 1 else (bd if x == cx - tw // 2 else bm)
                if (x + y) % 5 == 0: c = bd  # bark grain
                out[(x, y)] = mix(c, fog, mist)
        for sgn in (-1, 1):
            for q in line((cx, top + 2), (cx + sgn * r * 0.7, top - r * 0.6)):
                out[q] = mix(bm, fog, mist)
            for q in line((cx + sgn * r * 0.35, top - r * 0.15), (cx + sgn * r * 0.55, top + 1)):
                out[q] = mix(bd, fog, mist)
        # crown: a cluster of round clumps, lit from the upper right, with gaps that show branches
        clumps = [(cx, top - r * 0.9, r * 0.75)]
        for i in range(6):
            a_ = -math.pi / 2 + (i - 2.5) * 0.62
            clumps.append((cx + r * 0.75 * math.cos(a_), top - r * 0.75 + r * 0.6 * math.sin(a_) * 0.8, r * rnd.uniform(0.42, 0.55)))
        clumps.sort(key=lambda c_: c_[1])
        for X in range(int(cx - 2 * r), int(cx + 2 * r) + 1):
            for Y in range(int(top - 2 * r), int(top + r * 0.5)):
                for (bx, by, br) in reversed(clumps):
                    d = math.hypot(X + 0.5 - bx, Y + 0.5 - by)
                    if d <= br:
                        lit = ((X + 0.5 - bx) * 0.6 - (Y + 0.5 - by)) / br
                        c = lt if lit > 0.5 else md if lit > -0.35 else sh
                        if d > br - 0.8 and lit < 0: c = mix(sh, rgb('#0b1a0f'), 0.3)
                        out[(X, Y)] = mix(c, fog, mist)
                        break
        for _ in range(int(r * r * 0.5)):  # leaf flecks
            X, Y = cx + rnd.randint(-r, r), int(top - r * 0.8) + rnd.randint(-r, r // 2)
            if (X, Y) in out and rnd.random() < 0.5:
                out[(X, Y)] = mix(lt if rnd.random() < 0.6 else sh, fog, mist)

    def undergrowth():
        """Ferns and low bushes along the bottom of the glass."""
        for _ in range(46):
            bx, by = rnd.uniform(WX0 - 4, WX1 + 4), rnd.uniform(FLOOR - 5, FLOOR + 2)
            br = rnd.uniform(2.5, 4.5)
            pal = rgb(rnd.choice(['#1d4a26', '#245a2c', '#2f6a33', '#1a4135']))
            for X in range(int(bx - br) - 1, int(bx + br) + 2):
                for Y in range(int(by - br) - 1, int(by + 1)):
                    d = math.hypot(X + 0.5 - bx, (Y + 0.5 - by) * 1.3)
                    if d <= br:
                        out[(X, Y)] = mix(pal, rgb('#4d8a48'), 0.5) if (Y + 0.5 - by) * 1.3 < -br * 0.6 else pal
            for k in range(3):  # fern fronds
                fx = bx + rnd.uniform(-br, br)
                for q in line((fx, by - br * 0.4), (fx + rnd.choice((-2, 2)), by - br - 2)):
                    out[q] = rgb('#3e7a3c')

    pal_i = 0
    def pick():
        nonlocal pal_i
        pal_i += 1
        return PALS[(pal_i * 4 + rnd.randrange(2)) % len(PALS)], BARK[pal_i % 2]
    rows = [  # (base y, radius, trunk height, spacing, mist): deep in the wood, big trees close by
        (26, 8, 6, 12, 0.32), (38, 11, 10, 16, 0.16), (52, 13, 16, 21, 0.06), (74, 16, 40, 34, 0.0)]
    for base_y, r, th, sp, mist in rows:
        if base_y > FLOOR:
            undergrowth()
        x = WX0 - rnd.randint(0, sp // 2)
        while x < WX1 + sp:
            p_, b_ = pick()
            tree(x, base_y + rnd.randint(-2, 2), round(r * rnd.uniform(0.85, 1.15)), th + rnd.randint(-1, 2), p_, b_, mist)
            x += sp + rnd.randint(-2, 3)
    # keep only what is behind the glass, then a light veil of rain
    out = {p_: mix(mix(c, rgb('#0d1f12'), 0.16), rgb('#9fb59f'), 0.06) for p_, c in out.items() if WX0 <= p_[0] < WX1 and WY0 <= p_[1] < FLOOR}
    # window frame: outer frame, two mullions, a transom near the top
    frame = {}
    for y in range(WY0 - 2, FLOOR + 1):
        for x in range(WX0 - 2, WX1 + 2):
            edge = x < WX0 or x >= WX1 or y < WY0 or y == FLOOR
            mull = x in (46, 47, 81, 82) or y in (12, 13)
            if edge or mull:
                frame[(x, y)] = rgb('#1c1f1d') if edge else rgb('#262a27')
    for x in range(WX0 - 2, WX1 + 2): frame[(x, FLOOR)] = rgb('#3d4340')  # sill catches light
    # light spilling onto the floor: a dim green reflection of the window
    refl = {}
    for y in range(FLOOR + 1, H):
        d = y - FLOOR
        t = max(0.0, 0.42 - d * 0.02)
        for x in range(W):
            sx = WX0 + (x - WX0)  # straight down
            src_y = FLOOR - d * 2
            if WX0 <= sx < WX1 and src_y >= WY0:
                src = frame.get((sx, src_y)) or out.get((sx, src_y))
                if src: refl[(x, y)] = mix(base[(x, y)], src, t)
    # the mouse, centred low, and its soft shadow towards us
    mouse = shift(mouse_back(), 53, 42)
    shadow = {}
    for y in range(64, 70):
        for x in range(46, 84):
            if ((x + 0.5 - 64) / 12) ** 2 + ((y + 0.5 - 66) / 3.2) ** 2 <= 1:
                shadow[(x, y)] = 0.35
    # a mug of something warm next to it
    mug = {(x, y): rgb('#e9e4dc') for x in range(86, 90) for y in range(61, 65)}
    for x in range(86, 90): mug[(x, 61)] = rgb('#6b4226')
    mugg = over(ring(mug), mug); mugg[(90, 62)] = OUT; mugg[(91, 62)] = OUT; mugg[(91, 63)] = OUT; mugg[(90, 64)] = OUT; mugg[(90, 63)] = rgb('#e9e4dc')
    # static droplets on the glass
    drops = [(rnd.randrange(WX0 + 1, WX1 - 1), rnd.randrange(WY0 + 2, FLOOR - 2)) for _ in range(46)]
    trickles = [(rnd.randrange(WX0 + 2, WX1 - 2), rnd.randrange(WY0, FLOOR), rnd.choice((1, 2))) for _ in range(9)]
    streaks = [(rnd.uniform(WX0, WX1), rnd.uniform(WY0, FLOOR), rnd.choice((3, 4, 5))) for _ in range(150)]
    span_x, span_y = WX1 - WX0, FLOOR - WY0
    ims = []
    for f in range(frames):
        px = dict(base)
        px.update(out)
        # falling rain (moves a whole window height per loop, slanted)
        for sx, sy, L in streaks:
            y0 = (sy - WY0 + f * span_y / frames) % span_y + WY0
            x0 = (sx - WX0 + f * 16 / frames) % span_x + WX0
            for k in range(L):
                x, y = int(x0 + k * 0.33), int(y0 + k)
                if WX0 <= x < WX1 and WY0 <= y < FLOOR:
                    px[(x, y)] = mix(px[(x, y)], rgb('#eef4ee'), 0.55 if k else 0.3)
        for x, y in drops:
            px[(x, y)] = mix(px[(x, y)], rgb('#ffffff'), 0.6)
            if (x, y + 1) in out: px[(x, y + 1)] = mix(px[(x, y + 1)], rgb('#1e2a20'), 0.15)
        for tx, ty, sp in trickles:
            yy = (ty - WY0 + f * sp * span_y / frames / 3) % span_y + WY0
            for k in range(4):
                y = int(yy) - k
                if WY0 <= y < FLOOR: px[(tx, y)] = mix(px[(tx, y)], rgb('#e8f0e8'), 0.5 - k * 0.1)
        px.update(frame)
        px.update(refl)
        for p_, a in shadow.items(): px[p_] = mix(px[p_], rgb('#141614'), a)
        px.update(mouse)
        px.update(mugg)
        # steam from the mug, drifting
        for k, (dx, dy) in enumerate([(0, 0), (1, -1), (1, -2), (0, -3), (0, -4), (1, -5)]):
            ph = (k + f) % 6
            if ph < 4: px[(88 + dx + (1 if f % 4 >= 2 else 0) * (k % 2), 59 + dy)] = mix(px[(88 + dx, 59 + dy)], rgb('#d9dde0'), 0.7 - ph * 0.12)
        im = Image.new('RGB', (W, H))
        for (x, y), c in px.items():
            if 0 <= x < W and 0 <= y < H: im.putpixel((x, y), c)
        ims.append(im)
    return ims


# ---------------------------------------------------------------- 6. Gongga photo
ROBE, ROBE_L, KHATA, SASH = rgb('#8e2a2e'), rgb('#a83a3c'), rgb('#f4f1e8'), rgb('#e6b422')
TASSEL, BOOT = rgb('#d0333b'), rgb('#3a2a22')
FLAGS = [rgb('#2f6fd0'), rgb('#f4f4f0'), rgb('#d63a32'), rgb('#3f9d4a'), rgb('#f2c230')]


def tibetan_mouse():
    """The original front-facing mouse, same body, dressed in a chuba with a khata."""
    m = with_eyes(base_mouse(), 'dot')
    g = {}
    for (x, y), c in m.items():
        if c == OUT: g[(x, y)] = c; continue
        if y == 4 and 4 <= x <= 19: c = TASSEL               # Khampa red tassel round the head
        elif y in (15, 16): c = KHATA                        # khata round the neck
        elif y in (17, 18) and c == PINK: c = KHATA
        elif 18 <= y <= 22 and c == BODY: c = SASH if (y == 22 and x in (9, 16)) else ROBE
        elif y in (20, 21) and c == LIGHT: c = ROBE_L
        elif y == 22 and c == LIGHT: c = SASH
        elif y == 23 and c == LIGHT: c = FLAGS[x % 5]         # pulu stripes at the hem
        elif y >= 24 and c == BODY: c = BOOT
        g[(x, y)] = c
    g[(12, 20)] = SASH; g[(13, 21)] = SASH                   # gold trim where the robe crosses over
    for p in ((2, 6), (2, 7), (1, 8), (2, 8), (3, 8)): g[p] = TASSEL   # the tassel hanging by the ear
    for p in ((5, 9), (6, 9), (13, 9), (14, 9)): g[p] = CHEEK         # high-altitude red cheeks
    return g


def gongga():
    """A souvenir photo: the mouse in Tibetan dress under prayer flags, Minya Konka behind."""
    W, H = 128, 72
    rnd = random.Random(5)
    px = {}
    for y in range(H):  # deep high-altitude sky
        c = mix(rgb('#1f5fb8'), rgb('#a9d2f0'), min(1, y / 44) ** 1.3)
        for x in range(W): px[(x, y)] = c
    # thin clouds
    for cx, cy, w in ((22, 12, 18), (104, 9, 14), (60, 30, 30)):
        for x in range(cx - w, cx + w):
            for y in range(cy - 2, cy + 2):
                if abs(x - cx) / w + abs(y - cy) / 2.6 < 1 and 0 <= x < W:
                    px[(x, y)] = mix(px[(x, y)], rgb('#ffffff'), 0.55)
    # back ranges
    def ridge(peaks, top_col, side_col, base_y, rock):
        for x in range(W):
            h = max(py + abs(x - pxx) * sl for pxx, py, sl in [(p[0], p[1], p[2]) for p in peaks] if True) if False else \
                min(py + abs(x - pxx) * sl for pxx, py, sl in peaks)
            for y in range(int(h), base_y):
                left = min(peaks, key=lambda p: p[1] + abs(x - p[0]) * p[2])
                lit = x <= left[0]
                c = top_col if lit else side_col
                if not lit and (x + y // 2) % 7 == 0 and y > h + 4: c = mix(c, rock, 0.6)
                px[(x, y)] = c
    ridge([(10, 30, 0.55), (40, 33, 0.5), (118, 28, 0.6)], rgb('#dfe8f3'), rgb('#9fb2cc'), 50, rgb('#5b6678'))
    # Minya Konka: a steep pyramid with a sharp summit
    PX, PY = 84, 4
    for x in range(40, 128):
        dl, dr = PX - x, x - PX
        top = PY + (dl * 1.05 + (dl / 22) ** 2 * 6 if x <= PX else dr * 0.95)
        for y in range(max(int(top), 0), 52):
            if x <= PX:
                c = rgb('#f6f9fd') if (y - top) < 14 else rgb('#e4ecf6')
            else:
                c = rgb('#b4c6de') if (y - top) < 10 else rgb('#93a8c6')
            # rock bands and couloirs
            if (x > PX and (x - y // 2) % 9 == 0 and y > 12) or (x <= PX and (x + y // 3) % 11 == 0 and y > 22 and (y - top) > 6):
                c = mix(c, rgb('#4c5566'), 0.55)
            if x == PX or (x == PX + 1 and y > 8):
                c = mix(c, rgb('#ffffff'), 0.6)
            px[(x, y)] = c
    # summit plume of spindrift
    for k in range(9):
        x, y = PX + 1 + k, PY - 1 + k // 3
        if 0 <= y: px[(x, y)] = mix(px[(x, y)], rgb('#ffffff'), 0.5 - k * 0.04)
    # cloud sea along the foot
    for x in range(W):
        for y in range(44, 52):
            t = 0.5 + 0.4 * math.sin(x / 5.0) * math.cos(y / 2.0)
            if y > 46 + 2 * math.sin(x / 7.0): px[(x, y)] = mix(px[(x, y)], rgb('#f2f5f9'), max(0, min(1, t)))
    # foreground alpine meadow and rocks
    for x in range(W):
        top = 52 + int(3 * math.sin(x / 13.0) + 2 * math.sin(x / 5.3))
        for y in range(top, H):
            d = (y - top) / 16
            c = mix(rgb('#7a8a3e'), rgb('#4e5a2a'), min(1, d))
            if rnd.random() < 0.12: c = mix(c, rgb('#b3a35a'), 0.5)
            px[(x, y)] = c
    for cx, cy, rr in ((100, 64, 5), (112, 60, 3), (8, 66, 4)):
        for x in range(cx - rr, cx + rr + 1):
            for y in range(cy - rr, cy + 2):
                if ((x - cx) / rr) ** 2 + ((y - cy) / rr) ** 2 <= 1 and 0 <= x < W:
                    px[(x, y)] = rgb('#8b8f94') if x < cx else rgb('#6b6f75')
    # mani stone pile with a flag pole on the left
    POLE_X = 14
    for y in range(8, 64): px[(POLE_X, y)] = rgb('#5b3b22')
    for i, (x0, x1, y) in enumerate(((7, 22, 63), (8, 21, 62), (9, 20, 61), (10, 19, 60), (11, 17, 59), (12, 16, 58))):
        for x in range(x0, x1): px[(x, y)] = rgb('#a5a29c') if (x + i) % 4 else rgb('#7c7a76')
    px[(13, 60)] = rgb('#c9b65a'); px[(17, 62)] = rgb('#c9b65a')
    # strings of prayer flags fanning out from the pole
    flags = {}
    for (x1, y1, sag) in ((128, 16, 7), (128, 32, 6), (128, 50, 4)):
        n = int(math.hypot(x1 - POLE_X, y1 - 8))
        k = 0
        for i in range(n):
            t = i / n
            x = POLE_X + (x1 - POLE_X) * t
            y = 8 + (y1 - 8) * t + sag * 4 * t * (1 - t)
            xi, yi = int(x), int(y)
            flags[(xi, yi)] = rgb('#d8d2c4')
            if i % 4 == 2:
                col = FLAGS[k % 5]; k += 1
                for dx in range(3):
                    for dy in range(1, 4):
                        flags[(xi + dx - 1, yi + dy)] = col if (dx, dy) != (2, 3) else mix(col, rgb('#000000'), 0.25)
    for p, c in flags.items():
        if 0 <= p[0] < W and 0 <= p[1] < H: px[p] = c
    # the mouse, standing on the meadow, and its shadow
    mouse = shift(tibetan_mouse(), 30, 42)
    for x in range(36, 54):
        for y in range(66, 69):
            if ((x + 0.5 - 44.5) / 9) ** 2 + ((y + 0.5 - 67.2) / 1.6) ** 2 <= 1: px[(x, y)] = mix(px[(x, y)], rgb('#1c2210'), 0.4)
    px.update(mouse)
    im = Image.new('RGB', (W, H))
    for (x, y), c in px.items():
        if 0 <= x < W and 0 <= y < H: im.putpixel((x, y), c)
    return im.resize((W * 15, H * 15), Image.NEAREST)


def preview(seq, path, scale=6, cols=8):
    ims = [im for im, _ in crop(seq, 240)]
    w = ims[0].width
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (w * cols, w * rows), (237, 237, 237))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * w), im)
    sheet.save(path)


def save_anim(ims, path, k, ms):
    """Opaque looping GIF with one shared adaptive palette."""
    w, h = ims[0].size
    strip = Image.new('RGB', (w, h * len(ims)))
    for i, im in enumerate(ims): strip.paste(im, (0, i * h))
    pal = strip.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    fr = [im.quantize(palette=pal, dither=Image.Dither.NONE).resize((w * k, h * k), Image.NEAREST) for im in ims]
    fr[0].save(path, save_all=True, append_images=fr[1:], duration=ms, loop=0, optimize=False)


def main(argv):
    out = argv[0]
    new = os.path.join(out, '新增表情')
    os.makedirs(new, exist_ok=True)
    for name, f in (('滚来滚去', ball_roll), ('溜了', desk_slide), ('教机器人', robot_lesson)):
        fr = crop(f(), 240)
        dst = os.path.join(new, name + '.gif')
        to_gif(fr, dst)
        print('%-8s %3d帧 %5.1fs %4dKB  %s' % (name, len(fr), sum(m for _, m in fr) / 1000, os.path.getsize(dst) // 1024, fr[0][0].size))
    ims = rainy_window(frames=1)
    rp = os.path.join(out, '插画-雨天落地窗-1920x1080.png')
    ims[0].resize((1920, 1080), Image.NEAREST).save(rp, optimize=True)
    gongga().save(os.path.join(out, '插画-贡嘎雪山合照-1920x1080.png'), optimize=True)
    pic = os.path.join(out, '插画-草地晒太阳-1920x1080.png')
    picnic().save(pic, optimize=True)
    print(pic, os.path.getsize(pic) // 1024, 'KB')
    if '--sheet' in argv:
        d = argv[argv.index('--sheet') + 1]
        for n, f in (('ball', ball_roll), ('desk', desk_slide), ('robot', robot_lesson)):
            preview(f(), os.path.join(d, n + '.png'))


if __name__ == '__main__':
    if sys.argv[1] == 'rain':
        ims = rainy_window()
        ims[0].resize((1920, 1080), Image.NEAREST).save(sys.argv[2])
    elif sys.argv[1] == 'gongga':
        gongga().save(sys.argv[2])
    elif sys.argv[1] == 'back':
        g = mouse_back(); im = Image.new('RGB', (34, 34), (40, 90, 50))
        for (x, y), c in g.items(): im.putpixel((x + 4, y + 2), c)
        im.resize((340, 340), Image.NEAREST).save(sys.argv[2])
    else:
        main(sys.argv[1:])
