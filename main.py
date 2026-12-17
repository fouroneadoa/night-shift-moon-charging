#!/usr/bin/env python3
"""MOON, CHARGING - retro-futuristic mission patch. Stdlib only.
Draws one 1024x1024 entry.png: warm cream field-guide plate, vermilion /
deep teal / amber screen print, a giant crescent moon being plugged in to
charge by the night-shift operator, cat asleep on the console."""
import math, os, random, struct, zlib

SS = 2
W = H = 1024
CW = W * SS
px = bytearray(CW * CW * 3)

CREAM  = (246, 231, 195)
PAPER  = (250, 240, 214)
INK    = (16, 52, 58)      # deep teal ink
TEAL   = (18, 92, 99)
TEAL_D = (11, 62, 70)
SKY_T  = (13, 58, 68)
SKY_B  = (26, 102, 105)
VERM   = (205, 62, 38)     # vermilion
VERM_D = (164, 42, 28)
AMBER  = (242, 178, 62)
AMBER_D= (214, 138, 38)
PALE   = (252, 214, 130)
WHITE  = (255, 250, 235)

def blend(dst, src, a):
    return (int(dst[0] + (src[0]-dst[0])*a),
            int(dst[1] + (src[1]-dst[1])*a),
            int(dst[2] + (src[2]-dst[2])*a))

def span(y, x0, x1, col, a=1.0):
    """Fill one supersampled row span (coords already in SS space)."""
    if y < 0 or y >= CW:
        return
    x0 = max(0, int(round(x0))); x1 = min(CW-1, int(round(x1)))
    if x1 < x0:
        return
    base = y * CW * 3
    if a >= 0.999:
        row = bytes(col) * (x1 - x0 + 1)
        px[base + x0*3: base + (x1+1)*3] = row
    else:
        for x in range(x0, x1+1):
            i = base + x*3
            px[i]   = int(px[i]   + (col[0]-px[i])  *a)
            px[i+1] = int(px[i+1] + (col[1]-px[i+1])*a)
            px[i+2] = int(px[i+2] + (col[2]-px[i+2])*a)

def rect(x0, y0, x1, y1, col, a=1.0):
    for y in range(int(y0*SS), int(y1*SS)+1):
        span(y, x0*SS, x1*SS, col, a)

def rrect(x0, y0, x1, y1, r, col, a=1.0):
    for yy in range(int(y0*SS), int(y1*SS)+1):
        y = yy / SS
        dy = max(y0 + r - y, y - (y1 - r), 0.0)
        dx = r - math.sqrt(max(0.0, r*r - dy*dy)) if dy > 0 else 0.0
        span(yy, (x0+dx)*SS, (x1-dx)*SS, col, a)

def ellipse(cx, cy, rx, ry, col, a=1.0):
    for yy in range(int((cy-ry)*SS), int((cy+ry)*SS)+1):
        y = yy / SS
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t*t)
        span(yy, (cx-dx)*SS, (cx+dx)*SS, col, a)

def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)

def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(int(min(ys)*SS), int(max(ys)*SS)+1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            span(yy, xs[i]*SS, xs[i+1]*SS, col, a)

def seg(p, q, w, col, a=1.0):
    """Thick line: quad + round caps."""
    dx, dy = q[0]-p[0], q[1]-p[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy/ln*w/2, dx/ln*w/2
    poly([(p[0]+nx, p[1]+ny), (q[0]+nx, q[1]+ny),
          (q[0]-nx, q[1]-ny), (p[0]-nx, p[1]-ny)], col, a)
    circle(p[0], p[1], w/2, col, a)
    circle(q[0], q[1], w/2, col, a)

def path(pts, w, col, a=1.0, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for i in range(len(seq)-1):
        seg(seq[i], seq[i+1], w, col, a)

def arc_pts(cx, cy, rx, ry, a0, a1, steps=40):
    return [(cx + rx*math.cos(math.radians(a0 + (a1-a0)*i/steps)),
             cy + ry*math.sin(math.radians(a0 + (a1-a0)*i/steps)))
            for i in range(steps+1)]

def ring(cx, cy, r, w, col, a=1.0):
    path(arc_pts(cx, cy, r, r, 0, 360, 72), w, col, a)

# ---- geometric block-sans glyphs: polylines on a 6 x 10 grid (y down) ----
def _a(cx, cy, rx, ry, a0, a1):
    return arc_pts(cx, cy, rx, ry, a0, a1, 28)

GLYPH = {
 'A': [[(0,10),(3,0),(6,10)], [(1.15,6.6),(4.85,6.6)]],
 'B': [[(0,0),(0,10)], [(0,0),(3.4,0)] + _a(3.4,2.5,2.4,2.5,-90,90) + [(0,5)],
       [(0,5),(3.7,5)] + _a(3.7,7.5,2.5,2.5,-90,90) + [(0,10)]],
 'C': [_a(3.1,5,2.9,5,-52,-308)],
 'D': [[(0,0),(0,10)], [(0,0),(2.6,0)] + _a(2.6,5,3.2,5,-90,90) + [(0,10)]],
 'E': [[(5.6,0),(0,0),(0,10),(5.8,10)], [(0,5),(4.6,5)]],
 'F': [[(5.6,0),(0,0),(0,10)], [(0,5),(4.6,5)]],
 'G': [_a(3.1,5,2.9,5,-48,-318), [(3.2,5.6),(6,5.6),(6,8.2)]],
 'H': [[(0,0),(0,10)], [(6,0),(6,10)], [(0,5),(6,5)]],
 'I': [[(3,0),(3,10)], [(0.8,0),(5.2,0)], [(0.8,10),(5.2,10)]],
 'J': [_a(3,7,3,3,0,180)[::-1], [(6,0),(6,7)]],
 'K': [[(0,0),(0,10)], [(5.8,0),(0.4,5.4)], [(2.2,3.9),(6,10)]],
 'L': [[(0,0),(0,10),(5.8,10)]],
 'M': [[(0,10),(0,0),(3,4.6),(6,0),(6,10)]],
 'N': [[(0,10),(0,0),(6,10),(6,0)]],
 'O': [_a(3,5,3,5,0,360)],
 'P': [[(0,10),(0,0),(3.4,0)] + _a(3.4,2.7,2.5,2.7,-90,90) + [(0,5.4)]],
 'Q': [_a(3,5,3,5,0,360), [(3.8,7.4),(6.2,10.2)]],
 'R': [[(0,10),(0,0),(3.4,0)] + _a(3.4,2.7,2.5,2.7,-90,90) + [(0,5.4)],
       [(2.9,5.4),(6,10)]],
 'S': [_a(3.05,2.65,2.75,2.65,-55,-262), _a(2.95,7.35,2.75,2.65,-98,138)],
 'T': [[(0,0),(6,0)], [(3,0),(3,10)]],
 'U': [[(0,0),(0,6.8)] + _a(3,6.8,3,3.2,180,0) + [(6,0)]],
 'V': [[(0,0),(3,10),(6,0)]],
 'W': [[(0,0),(1.5,10),(3,3.8),(4.5,10),(6,0)]],
 'X': [[(0,0),(6,10)], [(6,0),(0,10)]],
 'Y': [[(0,0),(3,4.8),(6,0)], [(3,4.8),(3,10)]],
 'Z': [[(0,0),(6,0),(0,10),(6,10)]],
 '0': [_a(3,5,2.7,5,0,360)],
 '1': [[(1.2,2.2),(3.4,0),(3.4,10)], [(1,10),(5.6,10)]],
 '2': [_a(3,2.9,2.8,2.9,-180,18), [(5.6,3.9),(0.2,10),(6,10)]],
 '3': [_a(2.9,2.6,2.7,2.6,-130,95), _a(2.9,7.4,2.85,2.6,-95,150)],
 '4': [[(4.2,10),(4.2,0),(0,7.2),(6,7.2)]],
 '5': [[(5.7,0),(0.6,0),(0.4,4.4)] + _a(3,6.9,2.85,3.1,-115,145)],
 '6': [_a(3.4,2.2,2.5,2.2,-40,-215), _a(3,7,2.9,3,0,360)],
 '7': [[(0,0),(6,0),(2.4,10)]],
 '8': [_a(3,2.6,2.45,2.6,0,360), _a(3,7.4,2.85,2.6,0,360)],
 '9': [_a(3,3,2.9,3,0,360), _a(2.6,7.8,2.5,2.2,140,-35)],
 '%': [_a(1.7,2,1.55,2,0,360), [(5.6,0),(0.4,10)], _a(4.3,8,1.55,2,0,360)],
 ':': [[(3,2.6),(3,2.7)], [(3,7.4),(3,7.5)]],
 '-': [[(0.6,5),(5.4,5)]],
 ',': [[(3.4,8.2),(2.6,10.4)]],
 '.': [[(3,9.6),(3,9.7)]],
 '/': [[(5.6,0),(0.4,10)]],
 '+': [[(3,1.6),(3,8.4)], [(0.8,5),(5.2,5)]],
 "'": [[(3.2,0),(2.8,2.4)]],
 ' ': [],
}

def text_w(s, size, tracking=0.0):
    u = size / 10.0
    w = 0.0
    for ch in s:
        w += (4.0 if ch == ' ' else 7.4) * u + tracking
    return w - tracking if s else 0.0

def text(s, cx, y, size, col, tracking=0.0, weight=1.5, a=1.0, align='c'):
    """y = top of cap height. align c/l/r around cx."""
    u = size / 10.0
    total = text_w(s, size, tracking)
    x = cx - total/2 if align == 'c' else (cx if align == 'l' else cx - total)
    for ch in s:
        if ch != ' ':
            for line in GLYPH[ch]:
                pts = [(x + gx*u, y + gy*u) for gx, gy in line]
                path(pts, weight*u, col, a)
        x += (4.0 if ch == ' ' else 7.4) * u + tracking
    return total

# ---- scene helpers ----
def sparkle(cx, cy, r, col, a=1.0):
    pts = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad*math.cos(ang), cy + rad*math.sin(ang)))
    poly(pts, col, a)

def dashed_rrect(x0, y0, x1, y1, r, col, w=5, dash=17, gap=11):
    corners = [(x1-r, y0+r, -90, 0), (x1-r, y1-r, 0, 90),
               (x0+r, y1-r, 90, 180), (x0+r, y0+r, 180, 270)]
    pts = []
    for i, (cx, cy, a0, a1) in enumerate(corners):
        pts += arc_pts(cx, cy, r, r, a0, a1, 24)
        ncx, ncy, na0, _ = corners[(i+1) % 4]
        end = pts[-1]
        nxt = (ncx + r*math.cos(math.radians(na0)),
               ncy + r*math.sin(math.radians(na0)))
        steps = max(2, int(math.hypot(nxt[0]-end[0], nxt[1]-end[1]) / 7))
        for k in range(1, steps):
            t = k / steps
            pts.append((end[0] + (nxt[0]-end[0])*t,
                        end[1] + (nxt[1]-end[1])*t))
    # walk the loop, drawing dash-length runs
    seq = pts + [pts[0]]
    run, on = 0.0, True
    for i in range(len(seq)-1):
        p, q = seq[i], seq[i+1]
        ln = math.hypot(q[0]-p[0], q[1]-p[1])
        if on:
            seg(p, q, w, col)
        run += ln
        if run >= (dash if on else gap):
            run, on = 0.0, not on

def crescent(cx, cy, r, col, a=1.0):
    outer = arc_pts(cx, cy, r, r, -55, -305, 90)
    inner = arc_pts(cx + r*0.45, cy, r*0.845, r*0.845, 81, 279, 80)
    poly(outer + inner, col, a)

def arch(x0, y0, x1, y1, r):
    for yy in range(int(y0*SS), int(y1*SS)+1):
        y = yy / SS
        t = (y - y0) / (y1 - y0)
        col = blend(SKY_T, SKY_B, t)
        dy = max(y0 + r - y, 0.0)
        dx = r - math.sqrt(max(0.0, r*r - dy*dy)) if dy > 0 else 0.0
        span(yy, (x0+dx)*SS, (x1-dx)*SS, col)

def draw():
    rng = random.Random(2307)
    rect(0, 0, 1024, 1024, INK)
    # faint halftone on the ink ground, corners only
    for gy in range(18, 1024, 34):
        for gx in range(18, 1024, 34):
            if gx < 90 or gx > 934 or gy < 90 or gy > 934:
                circle(gx, gy, 3.2, TEAL, 0.55)
    rrect(34, 34, 990, 990, 48, CREAM)
    rrect(34, 34, 990, 990, 48, PAPER, 0.35)
    dashed_rrect(57, 57, 967, 967, 36, VERM, w=5)

    # title block
    text("NIGHT SHIFT", 512, 74, 94, VERM, tracking=4, weight=1.6)
    seg((118, 208), (282, 208), 6, VERM); seg((742, 208), (906, 208), 6, VERM)
    sparkle(300, 208, 13, AMBER_D); sparkle(724, 208, 13, AMBER_D)
    text("OPERATOR", 512, 184, 47, TEAL_D, tracking=17, weight=1.55)

    # night window (far layer)
    arch(104, 252, 920, 772, 96)
    for _ in range(110):
        x, y = rng.uniform(140, 888), rng.uniform(282, 640)
        if math.hypot(x-372, y-492) < 205 or x > 620 and y > 320:
            continue
        r = rng.choice([2.2, 2.8, 3.6])
        circle(x, y, r, PALE, rng.uniform(0.5, 0.95))
    for (x, y, r) in [(196,330,15),(560,318,12),(862,318,14),(612,420,10)]:
        sparkle(x, y, r, PALE)
    # server skyline silhouettes + lit windows
    sx = 118
    while sx < 640:
        wdt = rng.choice([44, 56, 68]); hgt = rng.choice([70, 104, 138, 168])
        rect(sx, 772-hgt, sx+wdt, 772, INK, 0.82)
        for wy in range(772-hgt+16, 756, 26):
            for wx in range(sx+10, sx+wdt-8, 20):
                if rng.random() < 0.55:
                    rect(wx, wy, wx+7, wy+9, AMBER, 0.9)
        sx += wdt + 10

    # lamp beam from the operator's eye toward the moon (directed light)
    # distant rooftops between moon and operator
    for (rx, rw, rh) in [(486,64,120),(556,52,86),(612,58,140)]:
        rect(rx, 772-rh, rx+rw, 772, INK, 0.75)
        for wy in range(772-rh+14, 700, 24):
            rect(rx+12, wy, rx+20, wy+9, AMBER, 0.85)
            rect(rx+rw-22, wy, rx+rw-14, wy+9, AMBER, 0.6)
    poly([(730, 428), (452, 372), (486, 566)], (222, 192, 118), 0.55)
    poly([(730, 428), (470, 412), (492, 530)], PALE, 0.35)
    seg((730, 428), (452, 372), 5, AMBER, 0.8)
    seg((730, 428), (486, 566), 5, AMBER, 0.8)

    # long cast shadow, one direction (down-left)
    poly([(700,560),(920,640),(920,772),(470,772)], INK, 0.20)

    # the moon, huge, being charged
    crescent(364, 492, 188, PALE, 0.55)
    crescent(372, 492, 178, AMBER)
    crescent(372, 492, 178, AMBER_D, 0.0)
    for (x, y, r) in [(296,424,21),(258,522,27),(318,586,16),(282,356,13)]:
        circle(x, y, r, AMBER_D, 0.5)
        circle(x-r*0.3, y-r*0.3, r*0.55, PALE, 0.35)
    path(arc_pts(372, 492, 178, 178, -55, -305, 90), 7, AMBER_D)
    sparkle(492, 330, 17, AMBER); sparkle(528, 560, 12, PALE)

    # console / switchboard (mid layer)
    poly([(116,772),(140,664),(688,664),(716,772)], TEAL_D)
    poly([(140,664),(688,664),(694,690),(134,690)], VERM)
    rect(116, 758, 716, 772, INK)
    # charge gauge: label + bar, filled exactly 87%
    text("MOON 87%", 176, 696, 30, CREAM, weight=1.5, align='l')
    rrect(392, 698, 648, 724, 12, CREAM)
    rrect(396, 702, 396 + (648-396-4)*0.87, 720, 8, AMBER)
    # three dials
    for (gx, ang) in [(212, -38), (306, 24), (400, -70)]:
        circle(gx, 748, 19, CREAM); ring(gx, 748, 19, 5, INK)
        for ta in range(-120, 121, 40):
            p1 = (gx + 12*math.cos(math.radians(ta-90)),
                  748 + 12*math.sin(math.radians(ta-90)))
            p2 = (gx + 16*math.cos(math.radians(ta-90)),
                  748 + 16*math.sin(math.radians(ta-90)))
            seg(p1, p2, 3.2, INK)
        seg((gx, 748), (gx + 12*math.cos(math.radians(ang-90)),
                        748 + 12*math.sin(math.radians(ang-90))), 5, VERM)
        circle(gx, 748, 4.5, INK)
    # toggle switches + pilot lamps
    for i, gx in enumerate((478, 534, 590)):
        rrect(gx-13, 732, gx+13, 764, 7, INK)
        seg((gx, 758), (gx + (9 if i % 2 else -9), 738), 7, CREAM)
        circle(gx + (9 if i % 2 else -9), 738, 7, AMBER if i != 1 else VERM)

    # cat asleep on the console (the human moment's other half)
    ellipse(252, 652, 82, 30, INK)
    circle(322, 640, 31, INK)
    poly([(300,618),(306,592),(324,612)], INK)
    poly([(330,610),(348,590),(350,618)], INK)
    path(arc_pts(196, 648, 34, 22, 150, 330, 30), 13, INK)
    path(arc_pts(330, 640, 11, 8, 15, 165, 20), 4.5, CREAM)
    seg((196, 636), (232, 644), 6, VERM, 0.8)
    seg((210, 628), (242, 638), 6, VERM, 0.8)
    text("Z", 372, 588, 30, PALE, weight=1.4)
    text("Z", 398, 562, 22, PALE, weight=1.4)

    # coiled charging cable: console -> plug -> moon socket
    coil = []
    for i in range(97):
        t = i / 96
        x = 540 + (618-540)*t
        y = 682 + (702-682)*t + 52*math.sin(t*math.pi)
        off = 24*math.sin(t*math.pi*4) * math.sin(t*math.pi)
        coil.append((x + off*0.8, y + off*0.45))
    path(coil, 17, VERM_D)
    path(coil, 11, VERM)
    rrect(606, 688, 640, 716, 8, VERM_D)
    seg((623, 688), (623, 672), 9, INK)
    # socket on the moon's lower horn + plug + prongs
    circle(458, 606, 18, PALE); ring(458, 606, 18, 6, AMBER_D)
    seg((486, 614), (464, 600), 8, INK); seg((492, 634), (470, 618), 8, INK)
    poly([(478,598),(548,626),(536,674),(468,642)], VERM)
    poly([(478,598),(548,626),(542,644),(474,620)], VERM_D)
    seg((508, 618), (498, 652), 7, CREAM)

    # operator (near layer, big silhouette right)
    poly([(646,772),(664,596),(706,522),(816,498),(894,544),(920,646),
          (920,772)], TEAL_D)
    path([(664,596),(706,522),(816,498)], 8, AMBER)       # rim light
    poly([(700,540),(820,512),(846,556),(724,592)], VERM)  # scarf
    poly([(724,592),(772,578),(760,668),(716,650)], VERM_D)
    for by in (640, 688, 736):
        circle(768, by, 9, AMBER)
    sparkle(706, 726, 17, AMBER)
    # reaching arm + hand gripping the plug
    seg((702, 582), (566, 648), 66, INK, 0.4)
    seg((702, 582), (566, 648), 56, VERM)
    seg((604, 628), (580, 640), 60, TEAL)
    circle(544, 656, 27, CREAM)
    path(arc_pts(544, 656, 27, 27, 120, 300, 24), 5, INK, 0.45)
    seg((528, 638), (514, 656), 13, CREAM)
    # mug arm
    seg((880, 596), (858, 686), 54, TEAL_D)
    circle(856, 694, 24, CREAM)
    rrect(800, 688, 876, 752, 12, CREAM)
    rect(800, 712, 876, 730, VERM)
    path(arc_pts(884, 720, 20, 24, -80, 80, 24), 11, CREAM)
    for sxo in (824, 850):
        steam = [(sxo + 8*math.sin(i/9*math.pi*1.6), 678 - i*6.4)
                 for i in range(10)]
        path(steam, 6, PALE, 0.9)
    # head: dome, face plate, headset, antenna
    seg((806, 356), (846, 292), 9, INK)
    circle(850, 286, 17, VERM); circle(844, 280, 6, PALE)
    circle(780, 434, 94, TEAL_D)
    path(arc_pts(780, 434, 94, 94, 150, 300, 40), 8, AMBER)
    ellipse(748, 444, 60, 70, CREAM)
    path(arc_pts(780, 434, 97, 97, 185, 345, 44), 15, VERM)  # headset band
    circle(826, 452, 27, VERM); circle(826, 452, 14, CREAM)
    circle(826, 452, 6, INK)
    seg((812, 474), (764, 500), 8, INK)                     # mic boom
    circle(758, 502, 9, VERM)
    circle(726, 430, 15, AMBER); circle(726, 430, 7, INK)   # lamp eye
    circle(721, 425, 3.4, WHITE)
    path(arc_pts(726, 414, 20, 12, 195, 330, 20), 7, INK)   # brow
    path(arc_pts(736, 478, 17, 12, 25, 140, 20), 6, INK)    # small smile
    circle(700, 470, 12, VERM, 0.45)                        # cheek
    sparkle(772, 392, 11, AMBER)                            # forehead star

    # bottom ribbon: shift hours + record
    rrect(104, 794, 920, 892, 26, VERM)
    dashed_rrect(120, 808, 904, 878, 18, CREAM, w=4, dash=13, gap=9)
    text("23:00-07:00", 292, 825, 37, CREAM, weight=1.55)
    sparkle(482, 844, 14, AMBER)
    text("0 ALARMS MISSED", 690, 825, 37, CREAM, weight=1.55)
    # plate caption
    seg((150, 932), (300, 932), 5, TEAL); seg((724, 932), (874, 932), 5, TEAL)
    text("MOON, CHARGING", 512, 914, 36, TEAL_D, tracking=8, weight=1.5)

    # hand-printed grain over the whole plate
    for _ in range(5200):
        x, y = rng.uniform(40, 984), rng.uniform(40, 984)
        col = INK if rng.random() < 0.6 else VERM
        circle(x, y, rng.choice([1.1, 1.5, 2.0]), col, 0.07)

def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2*y) * CW * 3; r1 = (2*y+1) * CW * 3; ro = y * W * 3
        for x in range(W):
            i0 = r0 + 6*x; i1 = r1 + 6*x; o = ro + 3*x
            out[o]   = (px[i0]   + px[i0+3] + px[i1]   + px[i1+3]) >> 2
            out[o+1] = (px[i0+1] + px[i0+4] + px[i1+1] + px[i1+4]) >> 2
            out[o+2] = (px[i0+2] + px[i0+5] + px[i1+2] + px[i1+5]) >> 2
    return bytes(out)

def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        row = rgb[y*stride:(y+1)*stride]
        raw.append(1)  # Sub filter
        prev = 0
        for i in range(0, stride, 3):
            for c in range(3):
                left = row[i+c-3] if i >= 3 else 0
                raw.append((row[i+c] - left) & 0xFF)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("OUT_DIR") \
        or "/output"
    os.makedirs(out_dir, exist_ok=True)
    draw()
    write_png(os.path.join(out_dir, "entry.png"), downsample())

if __name__ == "__main__":
    main()
