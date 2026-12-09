#!/usr/bin/env python3
"""Blocky voxel version of the Chubby Mouse.

The original 24x26 front-view sprite is extruded into voxels: the head is thick, the
ears are thin plates, the body sits a little back and the feet step forward, so the
figure seen straight on is exactly the pixel mouse. Every voxel face is a flat-shaded
texel with a touch of noise, rendered with a simple painter's algorithm.

    python3 make_voxel.py <out_dir>
"""
import math, os, sys, random
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_more import base_mouse, with_eyes, OUT, BODY, LIGHT, PINK  # noqa: E402


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def jitter(c, k, seed):
    r = random.Random(seed).uniform(-k, k)
    return tuple(max(0, min(255, round(v * (1 + r)))) for v in c)


# ---------------------------------------------------------------- the model
def mouse_voxels(ox=0, oz=0):
    """{(x, y, z): colour}; y is up, +z faces the viewer, the feet stand on y = 0."""
    spr = with_eyes(base_mouse(), 'dot')
    H = 25
    vox = {}

    def depth(px, py, c):
        """Front z and depth for a sprite pixel, by body part."""
        if px >= 18 and py >= 13:                             # tail: a thin curl behind
            return -4, 1
        if py <= 5 and (px <= 7 or px >= 16):                 # ears: thin plates set back
            return -3, 2
        if py <= 15:                                          # head
            return 0, 10
        if py >= 24:                                          # feet step forward
            return 1, 5
        return -2, 6                                          # neck, arms, body

    for (px, py), c in spr.items():
        z0, d = depth(px, py, c)
        x, y = px + ox, H - py
        for k in range(d):
            z = z0 - k + oz
            if k == 0:
                col = c                      # the front layer is the sprite itself
            elif px >= 18 and py >= 13:
                col = OUT                    # the tail stays a dark line
            elif k == d - 1 and c == OUT:
                col = OUT                    # the back face carries the outline too
            else:
                col = BODY
            vox[(x, y, z)] = col
    # the pink nose pokes out of the snout
    for (px, py), c in spr.items():
        if c == PINK:
            vox[(px + ox, H - py, 1 + oz - 2)] = PINK
    # the back of the head gets the edge colour on its outline ring too
    return vox


def grass_block(vox, bx, by, bz, n=8, seed=0):
    rnd = random.Random(seed)
    G = [rgb(h) for h in ('#5d9b3a', '#6fae43', '#7fbf4d', '#4f8a31')]
    D = [rgb(h) for h in ('#8a5f3b', '#7a5233', '#9a6c45', '#6c482c')]
    for x in range(n):
        for y in range(n):
            for z in range(n):
                if 0 < x < n - 1 and 0 < y < n - 1 and 0 < z < n - 1: continue
                top = y >= n - 1 - (1 if rnd.random() < 0.35 else 0)
                vox[(bx + x, by + y, bz + z)] = rnd.choice(G) if top else rnd.choice(D)


def cheese_block(vox, bx, by, bz):
    rnd = random.Random(7)
    Y, Yd = rgb('#f7cf4a'), rgb('#d9a520')
    holes = {(1, 2), (4, 4), (2, 5), (5, 1)}
    for x in range(7):
        for y in range(6):
            for z in range(6):
                if y > 5 - (6 - x) * 0.8: continue        # a wedge, tall on the mouse's side
                c = Y
                if (z == 5 and (x, y) in holes) or (x == 6 and (z, y) in holes) or (y == 5 and (x, z) in holes):
                    c = Yd
                vox[(bx + x, by + y, bz + z)] = jitter(c, 0.03, rnd.random())


# ---------------------------------------------------------------- renderer
FACES = {  # normal: (corner offsets, shade)
    (0, 1, 0): ([(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)], 1.00),
    (0, 0, 1): ([(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], 0.86),
    (1, 0, 0): ([(1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)], 0.66),
    (-1, 0, 0): ([(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], 0.74),
}


def render(vox, scale=26, yaw=-28, pitch=24, pad=60, bg=None):
    th, ph = math.radians(yaw), math.radians(pitch)
    ct, st, cp, sp = math.cos(th), math.sin(th), math.cos(ph), math.sin(ph)

    def proj(x, y, z):
        x1 = x * ct + z * st
        z1 = -x * st + z * ct
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        return x1 * scale, -y2 * scale, z2

    faces = []
    for (x, y, z), c in vox.items():
        for n, (corners, shade) in FACES.items():
            if (x + n[0], y + n[1], z + n[2]) in vox: continue
            # visible if the rotated normal points at the viewer
            nx, ny, nz = n
            nz1 = -nx * st + nz * ct
            if ny * sp + nz1 * cp <= 1e-6: continue
            pts = [proj(x + a, y + b, z + d) for a, b, d in corners]
            depth = sum(p[2] for p in pts) / 4
            col = jitter(c, 0.035, hash((x, y, z, n)) & 0xffff)
            col = tuple(round(v * shade) for v in col)
            faces.append((depth, [(p[0], p[1]) for p in pts], col))
    faces.sort(key=lambda f: f[0])
    xs = [p[0] for _, ps, _ in faces for p in ps]; ys = [p[1] for _, ps, _ in faces for p in ps]
    x0, y0 = min(xs) - pad, min(ys) - pad
    W, H = int(max(xs) - x0 + pad), int(max(ys) - y0 + pad)
    SS = 2
    im = Image.new('RGBA', (W * SS, H * SS), bg or (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for _, ps, col in faces:
        poly = [((px - x0) * SS, (py - y0) * SS) for px, py in ps]
        dr.polygon(poly, fill=col + (255,), outline=col + (255,))
    return im.resize((W, H), Image.LANCZOS)


def scene():
    vox = {}
    for i, (bx, bz) in enumerate(((-4, -12), (4, -12), (12, -12), (20, -12), (-4, -4), (4, -4), (12, -4), (20, -4))):
        grass_block(vox, bx, -8, bz, seed=i)
    vox.update(mouse_voxels(ox=0, oz=0))
    cheese_block(vox, -3, 0, -5)
    return vox


def sky(W, H):
    im = Image.new('RGBA', (W, H))
    top, bot = rgb('#7fb2f0'), rgb('#cfe6fb')
    dr = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        dr.line([(0, y), (W, y)], fill=tuple(round(top[i] * (1 - t) + bot[i] * t) for i in range(3)) + (255,))
    rnd = random.Random(3)
    for _ in range(5):  # blocky clouds
        w = rnd.randrange(120, 260); cx, cy = rnd.randrange(20, max(21, W - w - 20)), rnd.randrange(80, H // 3)
        u = 30
        for k in range(w // u):
            for j in range(2 if k in (0, w // u - 1) else 3):
                dr.rectangle([cx + k * u, cy - j * u + (u if k in (0, w // u - 1) else 0),
                              cx + (k + 1) * u, cy - (j - 1) * u + (u if k in (0, w // u - 1) else 0)], fill=(255, 255, 255, 235))
    return im


def main(out):
    os.makedirs(out, exist_ok=True)
    fig = render(mouse_voxels(), scale=30)
    fig.save(os.path.join(out, '方块小老鼠-透明底.png'))
    pic = render(scene(), scale=26, pad=120)
    bg = sky(*pic.size)
    bg.alpha_composite(pic)
    S = max(bg.size)
    sq = sky(S, S)
    sq.alpha_composite(pic, ((S - pic.size[0]) // 2, (S - pic.size[1]) // 2 + S // 20))
    sq = sq.resize((1080, 1080), Image.LANCZOS).convert('RGB')
    sq.save(os.path.join(out, '方块小老鼠-草方块-1080.png'))
    print(fig.size, pic.size)


if __name__ == '__main__':
    main(sys.argv[1])
