import os
import sys
import json
import time
import subprocess
import imageio_ffmpeg
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw, ImageOps
from models import *

os.chdir(Path(__file__).resolve().parent)
sc = json.loads(Path("cache/scenes.json").read_text())
preview = "render" not in sys.argv
W = 960 if preview and "bench" not in sys.argv else 1920
H = W * 9 // 16
fps = 24
gl.init(W, H)

env = environment()


def step(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def drawgroup(group, *args):
    for o in group:
        o.draw(*args)


def atom(p, r, c, g=0):
    if r > 0.001:
        atoms.append([*p, r, *c, g])


def link(a, b, r, c, g=0):
    p = np.array(a)
    q = np.array(b)
    gl.show(cloud(np.linspace(p, q, max(3, int(np.linalg.norm(p - q) * 1.6 / r) + 1)), r, c, g))


palette = [color(h) for h in ("ff9269", "6ce6c4", "c49afe", "ffcd65")]
cyto = color("35779b")
nuclear = color("785795")


def dots(p, r, c, g=0):
    if len(p):
        gl.show(cloud(p, r, c, g))


def shell(t, center, rx, ry, pinch=0, nucleus=False, remain=1):
    # Open the near hemisphere to show internal structures and the cut rim.
    angles = np.linspace(0, 2 * pi * remain, 200)
    a, d = np.meshgrid(angles, np.linspace(0.04, 1.54, 38))
    x = rx * np.cos(a) * np.cos(d)
    factor = 1 - pinch * np.exp(-((x / (rx * 0.24)) ** 2))
    y = ry * np.sin(a) * np.cos(d) * factor
    z = -ry * np.sin(d) * factor
    wav = (
        1
        + 0.018 * np.sin(7 * a + t * 0.42) * np.cos(d) ** 2
        + 0.011 * np.cos(14 * a - t * 0.3) * np.cos(d)
    )
    p = np.stack([x * wav, y * wav, z * wav], -1) + center
    ob = sheet(p, nuclear if nucleus else cyto)
    ob.draw()
    ob.release()
    edge = p[0]
    dots(edge, 0.063 if nucleus else 0.091, color("ccaff8") if nucleus else mint, 0.08)
    dots(edge[::5], 0.094 if nucleus else 0.118, color("bb92ec") if nucleus else blue, 0.14)
    if not nucleus:
        # Granules along the exposed inner membrane.
        dots(p[3:14:3, ::3].reshape(-1, 3), 0.055, color("65b5ba"))


violet = color("b293fe")
aqua = color("59dada")
amber = color("ff995b")
rose = color("ef759c")
ice = color("a2efff")
seed = np.random.default_rng(884)
points = seed.normal(0, 1, (120, 3))


def curve(x, y, z, r, c, g=0):
    dots(np.column_stack(np.broadcast_arrays(x, y, z)), r, c, g)


def mesh(x, y, z, c):
    o = sheet(np.stack(np.broadcast_arrays(x, y, z), axis=-1), c)
    o.draw()
    o.release()


def oval(x, y, w, h, z, c, tilt=0):
    a, b = np.meshgrid(np.linspace(0, 2 * pi, 72), np.linspace(-pi / 2, pi / 2, 20))
    X = np.cos(a) * np.cos(b) * w
    Y = np.sin(a) * np.cos(b) * h
    mesh(
        x + X * cos(tilt) - Y * sin(tilt), y + X * sin(tilt) + Y * cos(tilt), z + h * 0.7 * np.sin(b), c
    )


def bag(x, y, r, t, c=mint, z=0.1):
    a, b = np.meshgrid(np.linspace(0, 2 * pi, 98), np.linspace(0, 1.56, 25))
    X = np.cos(a) * np.cos(b) * r
    Y = np.sin(a) * np.cos(b) * r
    mesh(x + X, y + Y, z - r * np.sin(b), c * 0.38)
    curve(x + X[0], y + Y[0], z, 0.064 * r + 0.031, c, 0.12)
    curve(x + X[0, ::4], y + Y[0, ::4], z + 0.018, 0.082 * r + 0.026, c * 0.86, 0.14)


def cargo(x, y, t, size=1, n=24):
    a = np.arange(n) * 2.4
    p = (
        np.column_stack([np.sin(a) * np.cos(a * 0.3), np.cos(a) * np.cos(a * 0.3), np.sin(a * 0.3)])
        * 0.235
        * size
    )
    dots(p @ gl.rot(t * 0.5, t * 0.32) + [x, y, 0.68], 0.098 * size, gold, 0.26)


def nucleus_view(x, y, s, t):
    bag(x, y, s, t, violet, -0.23)
    q = np.linspace(0, 2 * pi, 180)
    curve(x + 1.11 * s * np.cos(q), y + 1.11 * s * np.sin(q), -0.26, 0.035 * s, violet, 0.11)
    for a in np.arange(12) * pi / 6:
        b = np.arange(16) * pi / 8
        curve(
            x + s * cos(a) * (1.05 + 0.077 * np.cos(b)) - s * 0.067 * sin(a) * np.sin(b),
            y + s * sin(a) * (1.05 + 0.077 * np.cos(b)) + s * 0.067 * cos(a) * np.sin(b),
            -0.07,
            0.029 * s,
            ice,
            0.15,
        )
    for j in range(3):
        u = q + j * 2 * pi / 3
        r = 0.65 + 0.18 * np.sin(q * 4 + t * 0.26 + j) + 0.055 * np.cos(q * 8)
        phi = j * 2 * pi / 3 + 0.28 + q * 0.27 + 0.22 * np.sin(q * 3)
        curve(
            x + s * r * np.cos(phi),
            y + s * r * np.sin(phi),
            -0.13 + s * 0.08 * np.cos(u * 2),
            0.026 * s,
            [gold, rose, mint][j],
            0.085,
        )
    atom((x - 0.11 * s, y + 0.07 * s, 0.03), 0.335 * s, color("ca639c"))
    dots(points[:75] * s * 0.11 + [x - 0.13 * s, y + 0.1 * s, 0.24 * s], s * 0.064, color("ef92c9"))


def cisternae(x, y, s, t, rough=False, count=5):
    # Flattened sacs with rounded rims. Ribosomes decorate only the cytosolic surface of rough ER.
    for j in range(count):
        u, v = np.meshgrid(np.linspace(-1, 1, 96), np.linspace(0, 2 * pi, 25))
        width = 2.21 + 0.16 * sin(j * 3.7) + 0.08 * sin(t * 0.29 + j)
        X = x + s * (width * u + 0.15 * sin(2 * j))
        center = y + s * (
            (j - (count - 1) / 2) * 0.55 + 0.45 * u * u - 0.21 + 0.08 * np.sin(5 * u + t * 0.42)
        )
        rad = s * (0.14 + 0.173 * u**8) * np.sqrt(1 - u**32)
        Y = center + rad * np.cos(v)
        Z = -0.03 + rad * 1.8 * np.sin(v)
        c = (blue if rough else color("38b190")) * (0.78 + 0.064 * j)
        mesh(X, Y, Z, c)
        if rough:
            for idx in [0, 12]:
                px = X[idx, 5:-5:6]
                py = Y[idx, 5:-5:6]
                curve(px, py, 0.25, 0.098 * s, color("efab83"))
                curve(px + 0.06 * s, py + 0.033 * s, 0.32, 0.064 * s, rose)
        else:
            curve(X[5], Y[5], Z[5], 0.026 * s, mint, 0.14)


def smooth(x, y, s, t):
    for j in range(4):
        a = np.linspace(0, 2 * pi, 145)
        X = x + s * ((j - 1.5) * 0.74 + 0.46 * np.sin(a) + 0.12 * np.cos(5 * a + t * 0.31))
        Y = y + s * (1.23 * np.cos(a) + 0.19 * np.sin(3 * a + t * 0.21 + j))
        curve(X, Y, 0.24 * np.cos(3 * a + j), 0.127 * s, blue)


def mito(x, y, s, t):
    # Cutaway outer membrane and a continuous folded inner rim.
    a, b = np.meshgrid(np.linspace(0, 2 * pi, 250), np.linspace(0, 1.57, 36))
    X = np.cos(a) * np.cos(b)
    Y = np.sin(a) * np.cos(b)

    def bend(u):
        return 0.37 * u * u + 0.16 * np.sin(3 * u + t * 0.25) - 0.15

    mesh(x + 2.25 * s * X, y + s * (Y + bend(X)), -s * np.sin(b), color("ba493d"))
    curve(x + 2.25 * s * X[0], y + s * (Y[0] + bend(X[0])), 0, 0.078 * s, amber, 0.08)
    a = np.linspace(0, 2 * pi, 3320)
    u = np.cos(a)
    f = np.sin(a)
    ridges = np.exp(-((np.sin(4 * pi * u + 0.8 * np.sign(f)) / 0.39) ** 2))
    v = 0.83 * f * (1 - 1.22 * ridges * np.minimum(1, np.abs(f) * 2.4))
    curve(x + 2.04 * s * u, y + s * (v + bend(u)), 0.075 * s, 0.059 * s, color("ffbe65"), 0.12)


COVER_X = 3.32  # Leave room for the film title. The chapter preview centers the cell.


def organelles(k, t, v, line, cue):
    if k == 0:
        x = COVER_X - 0.15 * sin(t * 0.25)
        shell(t, [x, 0, -0.8], 4, 3.32)
        nucleus_view(x - 0.79, 0.12, 1.08, t)
        cisternae(x + 1.5, 0.91, 0.39, t, True, 4)
        cisternae(x + 0.92, -0.76, 0.42, t, False)
        smooth(x - 2.58, 0.06, 0.32, t)
        for j, (dx, dy) in enumerate([(0, 2.14), (-1.52, -1.78), (2.52, -0.15)]):
            mito(x + dx, dy + 0.056 * sin(t + j), 0.4, t + j)
        for j in range(16):
            a = 2 * pi * j / 16
            if j in (0, 4, 6, 8, 11, 12):
                continue
            atom(
                [x + 3.15 * cos(a + 0.05 * sin(t * 0.3)), 2.48 * sin(a), -0.38],
                0.135 + 0.07 * cos(j),
                [gold, rose, blue][j % 3],
            )
        dots(points[:86] * [1.22, 1, 0.09] + [x, 0, -0.6], 0.062, amber)
    elif k == 1:
        nucleus_view(-1.1, 0, 1.99, t)
        p = cue(1, 0.19, 1)
        q = cue(2, 0, 0.78)
        a = np.linspace(0, 1, 110)
        if p > 0:
            curve(0.05 + 1.38 * p * a + 4.35 * q, 0.105 * np.sin(16 * a + t), 0.61, 0.068, gold, 0.23)
        if line == 3:
            for i in range(3):
                j = cue(3, 0.3 + i * 0.1, 0.8 + i * 0.1)
                atom(
                    (-1.2 + j * (1.05 + i * 0.32), 0.07 + j * (0.23 + i * 0.17), 0.79), 0.144 * j, amber
                )
    elif k == 2:
        cisternae(-2.96, 0, 1, t, True, 4)
        smooth(3.45, -0.08, 1.13, t)
        # Show a free ribosome and the attachment of a translating ribosome.
        j = cue(1, 0, 0.41)
        p = cue(1, 0.43, 1)
        b = cue(3)
        x = -2.85 + 2.8 * b
        atom((-2.85, 2.07 - 0.98 * j, 0.47), 0.32, rose)
        atom((-2.78, 2.3 - 0.98 * j, 0.51), 0.21, amber)
        if p > 0:
            cargo(x, 0.64 - 0.67 * b, t, 0.77, int(24 * p))
        if b > 0:
            bag(x, 0.64 - 0.67 * b, 0.4 * b, t, ice, 0.47)
    elif k == 3:
        cisternae(-1.64, 0, 1.1, t)
        a = cue(0, 0.04, 0.8)
        b = cue(1)
        c = cue(2)
        d = cue(3, 0, 0.86)
        x = -6 + 2.16 * a + 4.5 * b + 3.86 * c + 2.06 * step((d - 0.24) / 0.76)
        y = 1.05 - 1.99 * b + 0.94 * c
        r = 0.51 * (1 - step((a - 0.74) / 0.26) + step((b - 0.76) / 0.24))
        if r > 0.01 and d == 0:
            bag(x, y, r, t, mint, 0.46)
        cargo(x, y, t, 0.94)
        # The facing edges open into a single fusion pore and flatten as the protein exits.
        if d > 0:
            opening = 0.12 + 1.34 * step(d * 2)
            arc = np.linspace(opening, 2 * pi - opening, 95)
            flatten = step((d - 0.52) / 0.48)
            lipx = 4.58 + 0.55 * np.cos(arc)
            lipy = 0.55 * np.sin(arc)
            lipx += (5.14 - lipx) * flatten
            lipy = lipy * (1 - flatten) + np.linspace(0.55, -0.55, len(arc)) * flatten
            curve(lipx, lipy, 0.22, 0.092, mint, 0.12)
            for side in [-1, 1]:
                link([lipx[0], side * lipy[0], 0.22], [5.14, side * (lipy[0] + 0.05), 0.12], 0.088, mint)
        for side in [-1, 1]:
            u = np.linspace(lipy[0] if d else 0, 2.43, 85) * side
            for h in [0, 0.17]:
                curve(5.14 + h, u, 0.05, 0.094, mint)
        for i in range(9):
            atom(
                (-1.7 + 2.98 * cos(2.28 * i), 1.68 * sin(2.28 * i) + 0.12 * cos(i + t), -0.25),
                0.168,
                blue,
            )
    elif k == 4:
        mito(0, -0.04, 1.78 + 0.055 * cos(t * 0.47), t)
        for j in range(17):
            a = t * 0.24 + j * 2.4
            p = (0.35 * t + j * 0.193) % 1
            atom(
                ((4.25 + p * 1.5) * cos(a), (1.95 + p * 0.36) * sin(a), 0.44),
                (0.085 + 0.032 * cos(a)) * (1 - p) * cue(0),
                gold,
                0.45,
            )
    elif k == 5:
        for j, x in enumerate([-3.19, 3.19]):
            bag(x, -0.05, 1.53, t, [violet, mint][j])
            for i in range(15):
                a = i * 2.4 + t * 0.24
                atom(
                    [x + 1.2 * cos(a), -0.05 + 1.19 * sin(a), 0], 0.113 + 0.044 * sin(i), [rose, blue][j]
                )
        for i in range(25):
            a = i * 2.4 + t * 0.27
            p = cue(1, 0.09, 0.96)
            r = (0.28 + p * 0.8) * (0.82 + 0.18 * cos(i * 3.1 + t))
            atom((-3.19 + r * cos(a), -0.05 + r * sin(a), 0.21 + 0.13 * cos(i)), 0.19 - 0.082 * p, amber)
        for j in range(4):
            a = t * 0.36 + pi * j / 2
            r = 0.62
            z = cue(3, 0.14, 0.82)
            for u in [-1, 1]:
                atom(
                    (3.19 + r * cos(a) + u * 0.11, -0.05 + r * sin(a) + u * z * 0.27, 0.15),
                    0.137,
                    red if j % 2 == 0 else red * (1 - z) + ice * z,
                )
            atom((3.19 + r * cos(a) + 0.22, -0.05 + r * sin(a) + 0.07, 0.17), 0.071 * (1 - z), white)
    elif k == 6:
        for j in [0, 1]:
            for m in range(9):
                a = m * 2 * pi / 9
                if j:
                    link(
                        [-4.3 + 0.39 * cos(a), 0.56, 0.4 * sin(a)],
                        [-4.3 + 0.39 * cos(a), 1.86, 0.4 * sin(a)],
                        0.115,
                        amber,
                    )
                else:
                    link(
                        [-5.55, -0.35 + 0.39 * cos(a), 0.4 * sin(a)],
                        [-4.25, -0.35 + 0.39 * cos(a), 0.4 * sin(a)],
                        0.115,
                        amber,
                    )
        u = np.linspace(0, 1, 285)
        for j in range(3):
            curve(
                -6.8 + 13.6 * u,
                -1.61 + 0.28 * np.sin(u * 12 + j + t * 0.32),
                j * 0.074,
                0.055 if j < 2 else 0.079,
                [rose, rose, violet][j],
            )
        for j in [-1, 1]:
            for a in np.arange(0, 2 * pi, pi / 5):
                curve(
                    -3.69 + 10.1 * u, -0.06 + j * 0.74 * u + 0.154 * cos(a), 0.154 * sin(a), 0.062, blue
                )
        p = cue(2, 0.18, 0.97)
        x = -1.96 + 6.87 * p
        y = 0.74 * (x + 3.69) / 10.1
        for j in [-1, 1]:
            link(
                [x + j * 0.17 + 0.127 * sin(t * 6 + j * pi / 2), y + 0.19, 0.31],
                [x, y + 0.71, 0.29],
                0.078,
                gold,
            )
        bag(x, y + 1.05, 0.41, t, mint, 0.31)
        cargo(x, y + 1.05, t, 0.68)
    elif k == 7:
        for j in range(2):
            x = -4.83 + j * 4.82
            oval(x, -1.72, 1.86, 0.86, -0.34, blue)
            curve(np.linspace(x - 1.85, x + 1.85, 119), -1.08, 0.24, 0.135, mint)
            for i in range(13):
                q = np.linspace(0, 1, 65)
                a = t * 3.8 - 0.37 * i
                X = x - 1.69 + i * 0.278
                if j:
                    curve(X + 0.48 * np.sin(a + 1.89 * q) * q**1.45, -1.01 + q * 1.66, 0.17, 0.056, ice)
                else:
                    curve(
                        X + 0.029 * np.sin(4 * q + i),
                        -1.01 + q * (1 + 0.076 * sin(i)),
                        0.15,
                        0.115,
                        mint,
                    )
        for i in range(11):
            u = (t * 0.13 + i * 0.09) % 1
            atom((-1.87 + 3.74 * u, 1.05 + 0.084 * cos(2 * pi * u + i), 0.14), 0.123, gold)
        q = np.linspace(0, 1, 167)
        x = 4.93 + 1.04 * v
        y = 1.13 + 0.13 * cos(t)
        oval(x, y, 0.53, 0.323, 0.12, rose, 0.56)
        curve(
            x - 0.35 - 1.93 * q,
            y - 0.18 - 2.36 * q + 0.34 * q * np.sin(q * 10 + t * 5),
            0.17 * q,
            0.057,
            ice,
        )


def frame(t):
    global atoms
    atoms = []
    k = next((i for i, c in enumerate(sc) if t < c["end"]), 8)
    c = sc[min(k, 7)]
    u = t - c["start"]
    v = u / (c["end"] - c["start"])
    line = sum(t >= l[0] for l in c["lines"][1:])

    def cue(i, a=0, b=1):
        x, y, _ = c["lines"][i]
        return step(((t - x) / (y - x) - a) / (b - a))

    gl.begin()
    dark = 0
    if k < 8:
        drift(t)
        drawgroup(
            env,
            (0.4 * sin(t * 0.25), 0.38 * cos(t * 0.28), 0),
            1,
            gl.rot(0.08 * sin(t * 0.18), 0.07 * cos(t * 0.25)),
        )
    dark = 0.95 if k == 0 else 0
    if k < 8:
        organelles(k, u, v, line, cue)
    gl.show(atoms)
    label(k, line)
    fade = (
        step(min(u, c["end"] - t) / 0.35) if k < 8 else step(min(t - c["end"], c["end"] + 4 - t) / 0.48)
    )
    return gl.end(0.25, 0.65, fade, dark)


last = None


def label(k, line):
    global last
    if last == (k, line):
        return
    last = k, line
    im = Image.new("RGBA", (1920, 1080))
    d = ImageDraw.Draw(im)

    def txt(x, y, s, size=46, col="#ffffff", bold=True, anchor="lm"):
        f = ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", size)
        d.text(
            (x + 2, y + 3),
            s,
            font=f,
            fill="#071827",
            anchor=anchor,
            stroke_width=3,
            stroke_fill="#071827",
        )
        d.text((x, y), s, font=f, fill=col, anchor=anchor)

    def tag(x, y, s, col="#ffffff", size=34):
        f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size)
        width = d.textlength(s, font=f) + 44
        d.rounded_rectangle((x - width / 2, y - 33, x + width / 2, y + 33), 14, "#071827ed")
        txt(x, y - 2, s, size, col, True, "mm")

    teal = "#83f6de"
    tan = "#ffd288"
    if k == 8:
        im.paste("#05233e", (0, 0, 1920, 1080))
        logo = Image.open("../app/assets/lsc-north-harris.png").convert("RGBA")
        logo.thumbnail((290, 220))
        d.rectangle(
            (960 - logo.width // 2 - 52, 108, 960 + logo.width // 2 + 52, 212 + logo.height), "white"
        )
        im.alpha_composite(logo, (960 - logo.width // 2, 160))
        pic = ImageOps.fit(
            Image.open("../app/assets/author-victor-garcia.png").convert("RGB"),
            (161, 161),
            centering=(0.5, 0.25),
        )
        mask = Image.new("L", pic.size)
        ImageDraw.Draw(mask).ellipse((0, 0, 160, 160), 255)
        d.ellipse((389, 527, 561, 699), "#C7EAFB")
        im.paste(pic, (395, 533), mask)
        txt(590, 498, "CREATED BY", 30, tan)
        txt(590, 574, "Dr. Victor Garcia Martinez, MSN-FNP, RN", 50)
        txt(590, 651, "Associate Professor", 41, teal, False)
        txt(590, 710, "Lone Star College-North Harris", 41, "white", False)
        txt(
            960,
            926,
            "Narration   /   Kokoro · af_heart       •       Original 3D teaching models",
            31,
            "#C7EAFB",
            False,
            "mm",
        )
    elif k == 0:
        d.rectangle((108, 329, 196, 336), teal)
        txt(108, 391, "CHAPTER 03   /   CELLS", 34, teal)
        txt(102, 511, "Cell organelles", 97)
        txt(108, 633, "Structure and function", 48, tan, False)
        if line > 0:
            tag(1340, 951, "Plasma membrane" if line == 1 else "Cytosol and organelles", teal)
    else:
        txt(84, 77, f"0{k + 1}   /   " + sc[k]["loc"].upper(), 30, teal)
        txt(80, 148, sc[k]["title"], 61)
        tag(
            960,
            876,
            [
                [],
                [
                    "Chromatin   •   DNA and proteins",
                    "A gene is copied into messenger RNA",
                    "Messenger RNA exits through a nuclear pore",
                    "Nucleolus   •   ribosome subunits assemble",
                ],
                [
                    "Ribosomes link amino acids",
                    "A secreted protein enters rough ER",
                    "Smooth ER makes lipids",
                    "A transport vesicle carries the protein",
                ],
                [
                    "A transport vesicle delivers the protein",
                    "The Golgi modifies and sorts proteins",
                    "A secretory vesicle travels to the surface",
                    "Exocytosis   •   the protein leaves the cell",
                ],
                [
                    "ATP supplies energy for cell activities",
                    "Cristae   •   folds of the inner membrane",
                    "Folds increase surface area for ATP production",
                    "Active muscle cells need a steady supply of ATP",
                ],
                [
                    "Similar shapes   •   different enzymes",
                    "Lysosomes digest and recycle",
                    "Peroxisomes break down certain fatty acids",
                    "Catalase converts hydrogen peroxide to water and oxygen",
                ],
                [
                    "Protein fibers support the cell",
                    "Actin aids movement   •   intermediate filaments resist tension",
                    "A motor protein carries a vesicle along a microtubule",
                    "The centrosome organizes microtubules",
                ],
                [
                    "Three cells   •   three functions",
                    "Microvilli increase surface area",
                    "Motile cilia sweep mucus along the airway",
                    "A flagellum propels the sperm cell",
                ],
            ][k][line],
            tan,
            36,
        )
        if k == 1:
            tag(376, 310, "Nuclear envelope", teal)
            if line in [1, 2]:
                tag(1488, 365, "Messenger RNA", tan)
            if line == 3:
                tag(505, 531, "Nucleolus", tan)
        if k == 2:
            tag(352, 263, "Rough ER", teal)
            tag(1376, 263, "Smooth ER", teal)
            if line < 2:
                tag(969, 253, "Ribosome", tan)
        if k == 3:
            tag(412, 271, "Receiving side", teal)
            tag(1084, 271, "Shipping side", teal)
            tag(1567, 188, "Plasma membrane", teal)
        if k == 4:
            tag(1560, 181, "Outer membrane", teal)
            tag(383, 727, "Inner membrane", teal)
        if k == 5:
            tag(577, 257, "Lysosome", teal if line != 1 else tan)
            tag(1343, 257, "Peroxisome", teal if line < 2 else tan)
        if k == 6:
            tag(382, 233, "Centrioles", tan)
            tag(1291, 243, "Transport vesicle", teal)
            tag(1278, 632, "Microtubules", teal)
        if k == 7:
            for j, s in enumerate(["Microvilli", "Cilia", "Flagellum"]):
                tag(383 + j * 577, 268, s, tan if line == j + 1 else teal)
    if W != 1920:
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    gl.overlay.write(im.tobytes())


def still(t):
    im = (
        Image.frombytes("RGBA", (W, H), frame(t))
        .transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        .convert("RGB")
    )
    im.save(f"cache/test{t}.jpg", quality=92)


if __name__ == "__main__":
    start = time.time()
    if preview:
        for i, c in enumerate(sc):
            for j, (a, b, _) in enumerate(c["lines"]):
                still(round(a + 0.72 * (b - a), 2))
        still(round(sc[-1]["end"] + 2, 2))
        if "bench" in sys.argv:
            for j in range(90):
                frame([2, 19, 99][j // 30] + (j % 30) / 24)
        print(time.time() - start)
    else:
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        total = round((sc[-1]["end"] + 4) * fps)
        pipe = subprocess.Popen(
            [
                exe,
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgba",
                "-s",
                f"{W}x{H}",
                "-r",
                str(fps),
                "-i",
                "-",
                "-vf",
                "vflip,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "16",
                "-threads",
                "5",
                "cache/clean.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(total):
            pipe.stdin.write(frame(i / fps))
            if i % 96 == 0:
                print(i, total, round(time.time() - start, 1), flush=True)
        pipe.stdin.close()
        assert pipe.wait() == 0
