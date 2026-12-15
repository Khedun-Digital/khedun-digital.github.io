"""Regenerate the six conceptual project illustrations with Pillow."""
from pathlib import Path
from random import Random
from math import cos, sin, pi, sqrt

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "src/assets"
OUT.mkdir(exist_ok=True, parents=True)

W, H = 960, 570
titles = ["exocortexos", "digital-patient-access", "time-indexed-knowledge-graph",
          "focus-audio-lab", "medical-intelligence-tools", "human-performance-lab"]
for kind, slug in enumerate(titles):
    rng = Random(69 + kind)
    base, ink, bright = [
        ("#102725", "#578782", "#c1ead8"),
        ("#e1e6da", "#829d89", "#214c40"),
        ("#1e2834", "#657895", "#c4dcf3"),
        ("#302c2b", "#8d7769", "#ffdbc2"),
        ("#e4e6df", "#8e9d91", "#365c50"),
        ("#28322b", "#718875", "#d6e6ba"),
    ][kind]
    art = Image.new("RGB", (W, H), base)
    g = ImageDraw.Draw(art)
    base_rgb = tuple(int(base[i:i+2], 16) for i in (1, 3, 5))
    ink_rgb = tuple(int(ink[i:i+2], 16) for i in (1, 3, 5))
    grid = tuple(round(a * .88 + b * .12) for a, b in zip(base_rgb, ink_rgb))
    for x in range(20, W, 24):
        g.line((x, 0, x, H), fill=grid)
    for y in range(20, H, 24):
        g.line((0, y, W, y), fill=grid)
    g.rectangle((32, 32, W-32, H-32), outline=ink, width=1)
    for x in (44, W-44):
        for y in (44, H-44):
            g.line((x-6, y, x+6, y), fill=bright)
            g.line((x, y-6, x, y+6), fill=bright)
    if kind == 0:
        for y in range(-175, 178, 9):
            width = sqrt(max(0, 182**2 - y*y))
            for x in range(-int(width), int(width)+1, 9):
                z = sqrt(max(0, 182**2 - x*x - y*y))
                r = 1 if (x+y+int(z)) % 11 < 8 else 2
                shade = bright if z > 130 and x < 18 else ink
                px, py = 480+x+y*.17, 288+y-x*.08
                g.ellipse((px-r, py-r, px+r, py+r), fill=shade)
        for angle, size in ((-.40, 300), (.36, 278), (.89, 245)):
            points = []
            for time in range(361):
                t = time*pi/180
                x, y = size*cos(t), 102*sin(t)
                points.append((480+x*cos(angle)-y*sin(angle), 286+x*sin(angle)+y*cos(angle)))
            g.line(points, fill=ink, width=2)
            for time in [30, 210]:
                x, y = points[time]
                g.ellipse((x-6, y-6, x+6, y+6), fill=bright)
    elif kind == 1:
        for zone in [(192,156,343,243),(192,263,343,405),(365,156,500,243),
                     (365,310,500,405),(519,156,674,243),(519,310,674,405),
                     (692,156,766,405)]:
            g.rectangle(zone, outline=ink, width=2)
            x,y,x2,y2 = zone
            g.rectangle((x+10,y+10,x2-10,y2-10), outline=grid, width=2)
        path = [(244,343),(351,343),(351,273),(685,273),(685,200),(736,200)]
        g.line(path, fill=bright, width=4, joint="curve")
        for x,y in (path[0],path[-1]):
            g.ellipse((x-10,y-10,x+10,y+10), fill=base, outline=bright, width=3)
            g.ellipse((x-3,y-3,x+3,y+3), fill=bright)
    elif kind == 2:
        rows = [[] for _ in range(4)]
        for i in range(11):
            x = 100 + i*77
            g.line((x,108,x,476), fill=grid, width=2)
            for j, row in enumerate(rows):
                y = 155 + j*84 + rng.randint(-35,35)
                row.append((x,y))
        for j,row in enumerate(rows):
            g.line(row, fill=ink, width=2)
            for i,(x,y) in enumerate(row):
                if j and i % 3 == j % 3:
                    g.line(((x,y),rows[j-1][i-1]),fill=ink)
                r = 6 if (j+i) % 3 else 11
                g.ellipse((x-r,y-r,x+r,y+r),fill=base,outline=bright,width=2)
    elif kind == 3:
        for j in range(10):
            points = []
            for x in range(77,885,2):
                t = (x-77)/805
                y = 147+j*30+sin(t*28+j*.6)*(14+26*sin(pi*t)**2)*sin(t*17+j*.4)
                points.append((x,y))
            g.line(points, fill=bright if j in (3,4,5) else ink,width=2)
    elif kind == 4:
        for x,y in ((212,285),(480,285),(748,285)):
            g.ellipse((x-69,y-69,x+69,y+69),outline=ink,width=2)
            g.ellipse((x-57,y-57,x+57,y+57),outline=ink,width=1)
            g.line((x-28,y,x+28,y),fill=bright,width=3)
            g.line((x,y-28,x,y+28),fill=bright,width=3)
        g.line((282,285,411,285),fill=bright,width=2)
        g.line((549,285,679,285),fill=bright,width=2)
    else:
        for r in (44,85,126,168,208):
            g.ellipse((480-r,285-r,480+r,285+r),outline=ink,width=2)
        nodes = [(480+(130+37*sin(3*t))*cos(t),285+(126+55*sin(4*t))*sin(t))
                 for t in [i*2*pi/22 for i in range(22)]]
        g.line(nodes+[nodes[0]],fill=bright,width=3,joint="curve")
        for x,y in nodes:
            g.ellipse((x-4,y-4,x+4,y+4),fill=bright)
    art.save(OUT / f"{slug}.webp", quality=85, method=6)
