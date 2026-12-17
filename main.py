#!/usr/bin/env python3
"""Peekaboo Baker: a tiny flour-dusted robot proudly presenting a
hilariously lopsided sourdough loaf. Procedural flat illustration,
stdlib only, deterministic. Renders at 2x and downscales to 1024x1024."""
import binascii
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
rows = [bytearray(W * 3) for _ in range(H)]


def _grad(grad, y):
    (c0, c1, y0, y1) = grad
    t = min(1.0, max(0.0, (y - y0) / max(1.0, y1 - y0)))
    return tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))


def span(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W, int(x1))
    if x1 <= x0:
        return
    row = rows[y]
    if alpha >= 0.999:
        row[x0 * 3:x1 * 3] = bytes(color) * (x1 - x0)
    else:
        ia = 1.0 - alpha
        r, g, b = color
        for x in range(x0, x1):
            i = x * 3
            row[i] = int(row[i] * ia + r * alpha)
            row[i + 1] = int(row[i + 1] * ia + g * alpha)
            row[i + 2] = int(row[i + 2] * ia + b * alpha)


def ellipse(cx, cy, rx, ry, color=None, alpha=1.0, grad=None):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        c = _grad(grad, yy / S) if grad else color
        span(yy, cx - dx, cx + dx, c, alpha)


def rrect(x, y, w, h, r, color=None, alpha=1.0, grad=None):
    x, y, w, h, r = x * S, y * S, w * S, h * S, r * S
    for yy in range(int(y), int(y + h) + 1):
        if yy < y + r:
            dy = (y + r) - yy
        elif yy > y + h - r:
            dy = yy - (y + h - r)
        else:
            dy = 0
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        c = _grad(grad, yy / S) if grad else color
        span(yy, x + inset, x + w - inset, c, alpha)


def poly(points, color=None, alpha=1.0, grad=None):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) / (y2 - y1) * (x2 - x1))
        xs.sort()
        c = _grad(grad, yy / S) if grad else color
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], c, alpha)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def stroke(points, r, color, alpha=1.0):
    for i in range(len(points) - 1):
        (x1, y1), (x2, y2) = points[i], points[i + 1]
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for k in range(steps + 1):
            t = k / steps
            ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color, alpha)


def scaled(points, cx, cy, f):
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in points]


def star(cx, cy, r, color, alpha=1.0):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, color, alpha)


# palette
INK = (94, 52, 36)
CREAM = (255, 244, 222)
WHITE = (255, 252, 246)


def draw():
    # ---- warm background + arch ----
    for yy in range(H):
        c = _grad(((255, 231, 199), (246, 176, 128), 0, 1024), yy / S)
        span(yy, 0, W, c)
    arch = bez((112, 920), (112, 300), (250, 64), (512, 64), 36) + \
        bez((512, 64), (774, 64), (912, 300), (912, 920), 36)
    poly(arch, grad=((255, 248, 231), (255, 226, 188), 64, 920))
    poly(scaled(arch, 512, 920, 0.965), alpha=0.0, color=CREAM)  # no-op keep
    # wall polka dots (deterministic)
    rng = random.Random(42)
    for _ in range(46):
        x, y = rng.uniform(60, 964), rng.uniform(50, 620)
        ellipse(x, y, rng.uniform(4, 9), rng.uniform(4, 9),
                (255, 255, 255), 0.35)
    # table
    rrect(-40, 838, 1104, 230, 30, grad=((196, 122, 74), (150, 84, 48), 838, 1024))

    # ---- steam heart curl (behind robot, right of loaf) ----
    steam = bez((830, 560), (896, 468), (812, 424), (856, 350), 30)
    stroke(steam, 13, WHITE, 0.55)
    stroke(steam, 7, WHITE, 0.75)
    hx, hy = 862, 292
    ellipse(hx - 24, hy, 27, 25, (255, 150, 140), 0.9)
    ellipse(hx + 24, hy, 27, 25, (255, 150, 140), 0.9)
    poly([(hx - 48, hy + 6), (hx + 48, hy + 6), (hx, hy + 62)],
         (255, 150, 140), 0.9)
    ellipse(hx - 20, hy - 8, 10, 7, WHITE, 0.65)

    # ---- robot arms (behind loaf) ----
    stroke(bez((392, 540), (300, 560), (300, 520), (338, 492), 20), 26, (110, 168, 178))
    stroke(bez((392, 540), (300, 560), (300, 520), (338, 492), 20), 19, (150, 205, 210))
    stroke(bez((724, 545), (800, 575), (790, 600), (748, 592), 20), 26, (110, 168, 178))
    stroke(bez((724, 545), (800, 575), (790, 600), (748, 592), 20), 19, (150, 205, 210))

    # ---- robot head ----
    # antenna (right side, flour-dusted ball)
    stroke([(668, 238), (716, 158)], 9, INK)
    stroke([(668, 238), (716, 158)], 5, (140, 190, 198))
    ellipse(722, 148, 27, 27, INK)
    ellipse(722, 148, 22, 22, (255, 176, 92))
    ellipse(714, 140, 8, 6, WHITE, 0.9)          # flour blob
    ellipse(730, 156, 6, 5, WHITE, 0.8)
    # panel ears
    for ex in (302, 754):
        rrect(ex, 330, 56, 118, 24, INK)
        rrect(ex + 6, 336, 44, 106, 19,
              grad=((255, 196, 110), (240, 150, 76), 336, 442))
        ellipse(ex + 28, 389, 15, 15, INK)
        ellipse(ex + 28, 389, 11, 11, (255, 120, 96))
        for ry in (352, 426):                     # rivets
            ellipse(ex + 28, ry, 5, 5, INK)
            ellipse(ex + 27, ry - 1, 2, 2, WHITE, 0.8)
    # head shell
    rrect(356, 222, 400, 330, 118, INK)
    rrect(364, 230, 384, 314, 112,
          grad=((196, 232, 234), (132, 196, 204), 230, 544))
    # face screen
    rrect(396, 272, 320, 238, 92, INK)
    rrect(403, 279, 306, 224, 86,
          grad=((255, 250, 238), (255, 233, 205), 279, 503))
    # shell rivets
    for rx, ry in ((384, 258), (728, 258), (384, 516), (728, 516)):
        ellipse(rx, ry, 7, 7, INK)
        ellipse(rx - 2, ry - 2, 2.5, 2.5, WHITE, 0.85)
    # flour dusting on shell + face
    for fx, fy, fr in ((420, 248, 20), (470, 240, 13), (690, 252, 16),
                       (640, 242, 10), (430, 300, 12), (688, 312, 10),
                       (452, 478, 11), (668, 470, 13)):
        ellipse(fx, fy, fr, fr * 0.55, WHITE, 0.85)
    # huge sparkling eyes, looking down proudly at loaf
    for ex in (478, 634):
        ellipse(ex, 382, 47, 58, INK)
        ellipse(ex, 382, 42, 53, WHITE)
        ellipse(ex, 398, 27, 34, (52, 40, 48))
        ellipse(ex - 10, 382, 11, 13, WHITE)
        ellipse(ex + 11, 410, 6, 7, WHITE, 0.9)
        star(ex + 16, 368, 10, (255, 205, 92))
    # raised happy brows
    stroke(bez((438, 322), (466, 302), (496, 302), (518, 320), 16), 7, INK)
    stroke(bez((596, 320), (618, 302), (648, 302), (676, 322), 16), 7, INK)
    # rosy cheeks
    ellipse(440, 452, 34, 20, (255, 150, 140), 0.75)
    ellipse(674, 452, 34, 20, (255, 150, 140), 0.75)
    # proud open grin
    grin = bez((512, 442), (540, 492), (576, 492), (602, 442), 24)
    poly(grin + [(602, 442), (512, 442)], INK)
    poly(scaled(grin + [(602, 442), (512, 442)], 557, 458, 0.88), (122, 54, 48))
    ellipse(557, 471, 21, 9, (255, 138, 138))    # tongue, inside grin
    # flour smudges on the face itself
    ellipse(446, 306, 22, 11, WHITE, 0.9)
    ellipse(472, 296, 12, 7, WHITE, 0.85)
    ellipse(664, 486, 17, 9, WHITE, 0.85)
    ellipse(640, 496, 10, 6, WHITE, 0.8)
    rrect(528, 442, 58, 13, 6, WHITE)            # top teeth
    # tiny nose rivet
    ellipse(557, 428, 7, 6, (240, 150, 76))

    # ---- tiny chef hat, tilted by the ballooned dome side ----
    for hx2, hy2, hr in ((452, 196, 52), (522, 168, 62), (592, 192, 52),
                         (488, 150, 46), (562, 146, 44)):
        ellipse(hx2, hy2, hr + 5, hr * 0.82 + 5, INK)
    for hx2, hy2, hr in ((452, 196, 52), (522, 168, 62), (592, 192, 52),
                         (488, 150, 46), (562, 146, 44)):
        ellipse(hx2, hy2, hr, hr * 0.82,
                grad=(WHITE, (240, 228, 208), hy2 - hr, hy2 + hr))
    rrect(436, 208, 212, 52, 20, INK)
    rrect(442, 214, 200, 40, 16, grad=(WHITE, (238, 224, 200), 214, 254))
    ellipse(500, 200, 16, 8, WHITE, 0.9)         # extra flour on hat

    # ---- wooden board ----
    ellipse(512, 884, 448, 96, INK)
    ellipse(512, 876, 448, 96, grad=((214, 152, 96), (172, 108, 62), 780, 972))
    ellipse(512, 868, 402, 78, (226, 168, 112), 0.8)
    for gy, grx in ((838, 360), (868, 392), (898, 372)):
        arc = [(512 + grx * math.cos(math.pi * t),
                gy + 26 * math.sin(math.pi * t)) for t in
               [i / 24 for i in range(25)]]
        stroke(arc, 3.5, (150, 92, 52), 0.55)
    ellipse(512, 852, 380, 62, (90, 50, 30), 0.28)   # loaf shadow

    # ---- the hilariously lopsided loaf ----
    loaf = (bez((158, 838), (132, 700), (168, 560), (262, 478), 26) +
            bez((262, 478), (330, 424), (430, 438), (508, 512), 26) +
            bez((508, 512), (560, 560), (620, 552), (694, 572), 22) +
            bez((694, 572), (806, 600), (884, 668), (876, 760), 24) +
            bez((876, 760), (868, 830), (800, 860), (700, 864), 20) +
            bez((700, 864), (500, 874), (320, 872), (232, 858), 22) +
            bez((232, 858), (182, 850), (160, 848), (158, 838), 8))
    poly(scaled(loaf, 512, 700, 1.022), INK)
    poly(loaf, grad=((246, 190, 104), (196, 116, 54), 440, 866))
    # golden dome highlight + slumped-side shade
    ellipse(320, 560, 150, 96, (255, 222, 150), 0.55)
    ellipse(740, 720, 140, 92, (160, 88, 40), 0.35)
    ellipse(512, 830, 320, 44, (140, 74, 34), 0.30)
    # flour dusting on crust
    for fx, fy, fr in ((300, 500, 66), (410, 520, 44), (640, 610, 52),
                       (770, 668, 40), (230, 600, 36)):
        ellipse(fx, fy, fr, fr * 0.42, WHITE, 0.5)
    rng2 = random.Random(7)
    for _ in range(90):
        x = rng2.uniform(200, 840)
        y = rng2.uniform(480, 800)
        if y > 560 + (x - 200) * 0.28:           # roughly inside crust top
            ellipse(x, y, rng2.uniform(2.5, 6), rng2.uniform(2, 4),
                    WHITE, rng2.uniform(0.35, 0.8))
    # scoring slashes (shadow + pale opening)
    for pts in (bez((252, 584), (332, 522), (424, 514), (484, 560), 22),
                bez((240, 682), (332, 620), (440, 614), (504, 656), 22),
                bez((596, 668), (672, 622), (758, 626), (804, 672), 22),
                bez((330, 786), (430, 738), (540, 736), (612, 776), 22)):
        stroke([(x, y + 9) for x, y in pts], 13, (150, 82, 36), 0.8)
        stroke(pts, 12, (255, 236, 196))
        stroke(pts, 5, (255, 250, 232))

    # ---- little hands gripping the loaf's top edge ----
    def hand(cx, cy, flip):
        ellipse(cx, cy, 44, 38, INK)
        ellipse(cx, cy, 39, 33, grad=((170, 218, 222), (120, 182, 192),
                                      cy - 33, cy + 33))
        for i, off in enumerate((-27, -9, 9, 27)):   # fingers over crust
            fx = cx + off * flip
            stroke([(fx, cy + 6), (fx + off * 0.25 * flip, cy + 40)], 11, INK)
            stroke([(fx, cy + 6), (fx + off * 0.25 * flip, cy + 40)], 8,
                   (150, 205, 210))
            ellipse(fx + off * 0.25 * flip, cy + 42, 6, 5, WHITE, 0.85)
        ellipse(cx - 14 * flip, cy - 16, 13, 8, WHITE, 0.9)  # flour
        ellipse(cx + 16 * flip, cy - 8, 8, 5, WHITE, 0.8)
    hand(342, 478, 1)
    hand(742, 586, -1)

    # flour puff by the left hand + board dust
    for px, py, pr in ((262, 452, 26), (228, 478, 19), (292, 430, 16)):
        ellipse(px, py, pr, pr * 0.8, WHITE, 0.75)
    # toasted crumb speckles so the lower crust is not blank
    rng4 = random.Random(23)
    for _ in range(130):
        ellipse(rng4.uniform(210, 830), rng4.uniform(600, 830),
                rng4.uniform(2, 5), rng4.uniform(1.5, 3.5),
                (150, 84, 38), rng4.uniform(0.25, 0.55))
    for fx, fy, fr in ((220, 902, 46), (800, 908, 42), (512, 930, 58)):
        ellipse(fx, fy, fr, fr * 0.26, WHITE, 0.38)
    rng3 = random.Random(11)
    for _ in range(70):
        ellipse(rng3.uniform(120, 910), rng3.uniform(856, 952),
                rng3.uniform(2, 5), rng3.uniform(1.5, 3.5), WHITE,
                rng3.uniform(0.4, 0.9))

    # sparkles of pride
    for sx, sy, sr in ((176, 300, 26), (876, 470, 22), (150, 470, 17),
                       (884, 210, 18)):
        star(sx, sy, sr, (255, 196, 84))
        star(sx, sy, sr * 0.55, (255, 232, 160))


def downscale():
    out = []
    for y in range(1024):
        a, b = rows[2 * y], rows[2 * y + 1]
        line = bytearray(1024 * 3)
        for x in range(1024):
            i, j = x * 6, x * 3
            line[j] = (a[i] + a[i + 3] + b[i] + b[i + 3]) >> 2
            line[j + 1] = (a[i + 1] + a[i + 4] + b[i + 1] + b[i + 4]) >> 2
            line[j + 2] = (a[i + 2] + a[i + 5] + b[i + 2] + b[i + 5]) >> 2
        out.append(bytes(line))
    return out


def write_png(path, lines):
    raw = b"".join(b"\x00" + ln for ln in lines)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale())


if __name__ == "__main__":
    main()
