#!/usr/bin/env python3
"""Gera todas as texturas pixel art, geometrias 3D e icones do Addon RPG.

Estilo: RPG medieval sombrio (ver referencias/ANOTACOES.md).
Uso:  python3 tools/build_assets.py
"""
import json
import os
import random
import shutil
import zipfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(ROOT, "Addon_RPG_BP")
RP = os.path.join(ROOT, "Addon_RPG_RP")


# ---------------------------------------------------------------- helpers
def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def new_tex(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, img.load()


def save(img, *parts):
    path = os.path.join(RP, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def box_faces(w, h, d, u, v):
    """Layout classico de box UV (top, bottom, right, front, left, back)."""
    return {
        "top": (u + d, v, w, d),
        "bottom": (u + d + w, v, w, d),
        "right": (u, v + d, d, h),
        "front": (u + d, v + d, w, h),
        "left": (u + d + w, v + d, d, h),
        "back": (u + d + w + d, v + d, w, h),
    }


FACE_SHADE = {
    "top": 1.18,
    "bottom": 0.62,
    "right": 0.86,
    "front": 1.0,
    "left": 0.94,
    "back": 0.78,
}


def paint_face(px, rect, color, r, noise=14, border=0.84, shade_f=1.0):
    x, y, w, h = rect
    for i in range(w):
        for j in range(h):
            d = r.randint(-noise, noise)
            c = tuple(max(0, min(255, v + d)) for v in color)
            edge = i == 0 or j == 0 or i == w - 1 or j == h - 1
            c = shade(c, shade_f * (border if edge else 1.0))
            px[x + i, y + j] = c + (255,)


def paint_box(px, faces, color, r, noise=14, border=0.84, shade_map=None):
    sm = dict(FACE_SHADE)
    if shade_map:
        sm.update(shade_map)
    for name, rect in faces.items():
        paint_face(px, rect, color, r, noise, border, sm.get(name, 1.0))


def fill(px, rect, color, alpha=255):
    x, y, w, h = rect
    for i in range(w):
        for j in range(h):
            px[x + i, y + j] = color + (alpha,)


def dot(px, x, y, color):
    px[x, y] = color + (255,)


def outline(img, color=(24, 26, 32)):
    """Contorno 1px em volta de todo pixel opaco (icones)."""
    w, h = img.size
    src = img.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] > 0:
                dst[x, y] = src[x, y]
            else:
                near = any(
                    0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3] > 0
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                if near:
                    dst[x, y] = color + (255,)
    return out


def emit_geo(path, identifier, tw, th, bones, bounds=(3, 3, 1.2), binding=None, fmt="1.12.0"):
    bone_list = []
    for b in bones:
        bone = {"name": b["name"], "pivot": b["pivot"]}
        if binding:
            bone["binding"] = binding
        if b.get("parent"):
            bone["parent"] = b["parent"]
        bone["cubes"] = [
            {"origin": list(c[0]), "size": list(c[1]), "uv": list(c[2])}
            for c in b["cubes"]
        ]
        bone_list.append(bone)
    data = {
        "format_version": fmt,
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": identifier,
                    "texture_width": tw,
                    "texture_height": th,
                    "visible_bounds_width": bounds[0],
                    "visible_bounds_height": bounds[1],
                    "visible_bounds_offset": [0, bounds[2], 0],
                },
                "bones": bone_list,
            }
        ],
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def bones_of(spec):
    return [
        {"name": name, "pivot": pivot, "parent": parent, "cubes": cubes}
        for name, pivot, parent, cubes in spec
    ]


# paletas principais (da referencia)
SKIN_G = hexc("4a7a30")      # verde pele
SKIN_G_DK = hexc("2e5a23")
SKIN_G_LT = hexc("8bc34a")
MOSS = hexc("5d4037")        # manchas marrons
CLOTH = hexc("6e4a28")       # tecido marrom
RED_CLOTH = hexc("8a1f1a")   # tanga vermelha
RED_CLOTH_DK = hexc("5f1410")
EYE_Y = hexc("ffd23f")       # olho amarelo brilhante
EYE_Y_GLOW = hexc("fff7ae")
EYE_R = hexc("ff2a1a")       # olho vermelho
EYE_R_GLOW = hexc("ff9a8a")
TUSK = hexc("e8dcc0")
METAL = hexc("565b63")       # aco escuro
METAL_LT = hexc("9aa3ad")
METAL_HI = hexc("c8cdd4")
METAL_DK = hexc("3d4046")
BLOOD = hexc("8a1f1a")
GOLD = hexc("c9a227")
WOOD = hexc("6e4a28")
WOOD_DK = hexc("4c3117")
GEM = hexc("d43a2f")
GEM_LT = hexc("ff7a6a")
POISON = hexc("59c135")
FUR = hexc("3d434b")
FUR_DK = hexc("2a2e34")
FUR_LT = hexc("6b727c")
SPIKE = hexc("23262b")


# ---------------------------------------------------------------- GOBLIN
def build_goblin():
    r = random.Random(11)
    img, px = new_tex(64, 64)

    head = box_faces(6, 7, 7, 0, 0)
    body = box_faces(6, 7, 4, 32, 0)
    armR = box_faces(3, 7, 3, 32, 16)
    armL = box_faces(3, 7, 3, 48, 16)
    legR = box_faces(2, 4, 2, 0, 24)
    legL = box_faces(2, 4, 2, 8, 24)
    earR = box_faces(2, 2, 1, 0, 32)
    earL = box_faces(2, 2, 1, 4, 32)
    nose = box_faces(2, 1, 1, 8, 32)

    paint_box(px, head, SKIN_G, r)
    paint_box(px, body, SKIN_G, r)
    paint_box(px, armR, SKIN_G, r)
    paint_box(px, armL, SKIN_G, r)
    paint_box(px, legR, shade(CLOTH, 0.85), r)
    paint_box(px, legL, shade(CLOTH, 0.85), r)
    paint_box(px, earR, SKIN_G_DK, r)
    paint_box(px, earL, SKIN_G_DK, r)
    paint_box(px, nose, shade(SKIN_G, 0.72), r, noise=6)

    # manchas de musgo (cabeca e corpo)
    for rect in (head["top"], head["right"], head["left"], body["top"]):
        x, y, w, h = rect
        for _ in range(max(2, w * h // 8)):
            i, j = r.randrange(w), r.randrange(h)
            dot(px, x + i, y + j, MOSS if r.random() < 0.6 else SKIN_G_LT)

    # rosto (front da cabeca em 7,7 - 6x7)
    fx, fy = 7, 7
    for x in (1, 4):  # sobrancelhas grossas
        fill(px, (fx + x - 1, fy + 1, 2, 1), shade(SKIN_G_DK, 0.7))
    # olhos amarelos brilhantes com pupila
    for ex in (1, 4):
        dot(px, fx + ex, fy + 2, EYE_Y)
        dot(px, fx + ex, fy + 3, (20, 20, 20))
    dot(px, fx + 1, fy + 2, EYE_Y_GLOW)
    dot(px, fx + 4, fy + 2, EYE_Y_GLOW)
    # boca larga com dentes irregulares
    fill(px, (fx + 1, fy + 5, 4, 1), (30, 40, 22))
    fill(px, (fx + 1, fy + 6, 4, 1), (22, 30, 16))
    for x in (1, 3, 4):
        dot(px, fx + x, fy + 5, TUSK)
    for x in (2, 4):
        dot(px, fx + x, fy + 6, TUSK)

    # tanga marrom no corpo + cicatriz
    fill(px, (36, 9, 6, 2), shade(CLOTH, 0.8))
    fill(px, (36, 8, 6, 1), shade(CLOTH, 0.6))
    dot(px, 38, 5, shade(SKIN_G_LT, 0.9))
    dot(px, 39, 6, shade(SKIN_G_LT, 0.8))
    # bracos: munheca clara + garra branca
    for arm in (armR, armL):
        ax, ay, aw, ah = arm["right"]
        fill(px, (ax, ay + ah - 2, 3, 2), shade(SKIN_G, 1.08))
        axf, ayf, awf, ahf = arm["front"]
        dot(px, axf + 1, ayf + ahf - 1, TUSK)
    # pes escuros
    for leg in (legR, legL):
        lx, ly, lw, lh = leg["right"]
        fill(px, (lx, ly + lh - 1, 2, 1), shade(CLOTH, 0.5))

    save(img, "textures", "entity", "goblin.png")

    spec = [
        ("body", [0, 11, 0], None, [((-3, 4, -2), (6, 7, 4), (32, 0))]),
        (
            "head",
            [0, 11, 0],
            "body",
            [
                ((-3, 11, -3), (6, 7, 7), (0, 0)),
                ((-5, 12, -1), (2, 2, 1), (0, 32)),
                ((3, 12, -1), (2, 2, 1), (4, 32)),
                ((-1, 13, -4), (2, 1, 1), (8, 32)),
            ],
        ),
        ("armR", [-5, 10, 0], "body", [((-6, 3, -1.5), (3, 7, 3), (32, 16))]),
        ("armL", [5, 10, 0], "body", [((3, 3, -1.5), (3, 7, 3), (48, 16))]),
        ("legR", [-1, 4, 0], "body", [((-2, 0, -1), (2, 4, 2), (0, 24))]),
        ("legL", [1, 4, 0], "body", [((0, 0, -1), (2, 4, 2), (8, 24))]),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "goblin.geo.json"),
        "geometry.rpg.goblin",
        64,
        64,
        bones_of(spec),
    )


# ---------------------------------------------------------------- ORC
def build_orc():
    r = random.Random(22)
    img, px = new_tex(64, 64)

    head = box_faces(8, 8, 8, 0, 0)
    body = box_faces(10, 10, 6, 0, 16)
    armR = box_faces(5, 11, 5, 0, 32)
    armL = box_faces(5, 11, 5, 20, 32)
    legR = box_faces(4, 8, 4, 40, 32)
    legL = box_faces(4, 8, 4, 40, 44)
    jaw = box_faces(6, 3, 2, 0, 48)
    tuskR = box_faces(1, 3, 1, 16, 48)
    tuskL = box_faces(1, 3, 1, 20, 48)
    pad = box_faces(5, 3, 5, 0, 53)
    spike = box_faces(1, 2, 1, 20, 53)

    paint_box(px, head, SKIN_G, r)
    paint_box(px, body, SKIN_G, r)
    paint_box(px, armR, SKIN_G, r)
    paint_box(px, armL, SKIN_G, r)
    paint_box(px, legR, shade(SKIN_G_DK, 1.05), r)
    paint_box(px, legL, shade(SKIN_G_DK, 1.05), r)
    paint_box(px, jaw, shade(SKIN_G, 0.92), r)
    paint_box(px, tuskR, TUSK, r, noise=6)
    paint_box(px, tuskL, TUSK, r, noise=6)
    paint_box(px, pad, METAL, r, noise=8)
    paint_box(px, spike, SPIKE, r, noise=6)

    fx, fy = 8, 8  # front da cabeca (8x8)
    fill(px, (fx + 1, fy + 2, 2, 1), shade(SKIN_G_DK, 0.6))
    fill(px, (fx + 5, fy + 2, 2, 1), shade(SKIN_G_DK, 0.6))
    for ex in (2, 5):
        dot(px, fx + ex, fy + 3, EYE_R)
        dot(px, fx + ex, fy + 4, (60, 12, 8))
    dot(px, fx + 2, fy + 3, EYE_R_GLOW)
    dot(px, fx + 5, fy + 3, EYE_R_GLOW)
    fill(px, (fx + 3, fy + 4, 2, 1), shade(SKIN_G, 0.7))
    fill(px, (fx + 2, fy + 6, 4, 2), (40, 28, 18))
    dot(px, fx + 6, fy + 0, BLOOD)
    dot(px, fx + 6, fy + 1, BLOOD)

    jx, jy = 2, 50  # front da mandibula (6x3) em (2,50)
    fill(px, (jx, jy, 6, 1), (40, 28, 18))
    for x in (0, 2, 4):
        dot(px, jx + x, jy + 1, TUSK)

    bx, by = 4, 22  # front do corpo (10x10) em (4,22)
    fill(px, (bx, by, 10, 6), SKIN_G)
    fill(px, (bx + 1, by + 2, 1, 3), shade(SKIN_G, 0.8))
    fill(px, (bx + 5, by + 2, 1, 3), shade(SKIN_G, 0.8))
    fill(px, (bx, by + 6, 10, 4), RED_CLOTH)
    fill(px, (bx, by + 6, 10, 1), RED_CLOTH_DK)
    fill(px, (bx, by + 9, 10, 1), RED_CLOTH_DK)
    dot(px, bx + 4, by + 7, shade(RED_CLOTH, 1.4))
    dot(px, bx + 5, by + 7, shade(RED_CLOTH, 1.4))

    for arm in (armR, armL):
        ax, ay, aw, ah = arm["top"]
        fill(px, (ax, ay, aw, ah), METAL)
        fill(px, (ax, ay, aw, 1), METAL_LT)
        axf, ayf, awf, ahf = arm["right"]
        fill(px, (axf, ayf + ahf - 2, awf, 2), METAL_DK)
        axf2, ayf2, awf2, ahf2 = arm["front"]
        for i in range(awf2):
            dot(px, axf2 + i, ayf2 + ahf2 - 1, TUSK if i % 2 == 0 else METAL_DK)

    pax, pay = 2, 55  # front do pad (5x3) em (2,55)
    fill(px, (pax, pay, 5, 1), METAL_LT)
    dot(px, pax + 1, pay + 1, SPIKE)
    for leg in (legR, legL):
        lx, ly, lw, lh = leg["right"]
        fill(px, (lx, ly, lw, 2), RED_CLOTH)
        lx2, ly2, lw2, lh2 = leg["front"]
        for i in (0, 2):
            dot(px, lx2 + i, ly2 + lh2 - 1, TUSK)

    save(img, "textures", "entity", "orc.png")

    spec = [
        ("body", [0, 18, 0], None, [((-5, 8, -3), (10, 10, 6), (0, 16))]),
        (
            "head",
            [0, 18, 0],
            "body",
            [
                ((-4, 18, -6), (8, 8, 8), (0, 0)),
                ((-3, 18, -8), (6, 3, 2), (0, 48)),
                ((-3, 19, -9), (1, 3, 1), (16, 48)),
                ((2, 19, -9), (1, 3, 1), (20, 48)),
            ],
        ),
        (
            "armR",
            [-7.5, 17, 0],
            "body",
            [
                ((-10, 7, -2.5), (5, 11, 5), (0, 32)),
                ((-10, 17, -2.5), (5, 3, 5), (0, 53)),
                ((-9, 20, -1.5), (1, 2, 1), (20, 53)),
                ((-6, 20, -1.5), (1, 2, 1), (20, 53)),
            ],
        ),
        (
            "armL",
            [7.5, 17, 0],
            "body",
            [
                ((5, 7, -2.5), (5, 11, 5), (20, 32)),
                ((5, 17, -2.5), (5, 3, 5), (0, 53)),
                ((7, 20, -1.5), (1, 2, 1), (20, 53)),
                ((8, 20, -1.5), (1, 2, 1), (20, 53)),
            ],
        ),
        ("legR", [-2, 8, 0], "body", [((-4, 0, -2), (4, 8, 4), (40, 32))]),
        ("legL", [2, 8, 0], "body", [((0, 0, -2), (4, 8, 4), (40, 44))]),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "orc.geo.json"),
        "geometry.rpg.orc",
        64,
        64,
        bones_of(spec),
        bounds=(3, 4, 1.6),
    )


# ---------------------------------------------------------------- SLIME
def build_slime():
    gel = hexc("4fc23a")
    gel_light = hexc("7fe05a")
    core = hexc("2e7d22")
    r = random.Random(33)
    img, px = new_tex(64, 64)

    body = box_faces(12, 12, 12, 0, 0)
    for name, (x, y, w, h) in body.items():
        f = FACE_SHADE[name]
        for i in range(w):
            for j in range(h):
                c = gel
                d = r.randint(-10, 10)
                c = tuple(max(0, min(255, v + d)) for v in c)
                edge = i == 0 or j == 0 or i == w - 1 or j == h - 1
                if edge:
                    c = shade(gel_light if name in ("top",) else gel, f * 1.05)
                else:
                    c = shade(c, f)
                px[x + i, y + j] = c + (255,)
        cx, cy, cs = x + w // 2 - 3, y + h // 2 - 3, 6
        for i in range(cs):
            for j in range(cs):
                if (i in (0, cs - 1)) and (j in (0, cs - 1)):
                    continue
                c = shade(core, f * (1.0 + 0.06 * ((i + j) % 2)))
                px[cx + i, cy + j] = c + (255,)
        for _ in range(5):
            i, j = r.randrange(1, w - 1), r.randrange(1, h - 1)
            if not (abs(i - w // 2) < 5 and abs(j - h // 2) < 5):
                px[x + i, y + j] = shade(gel_light, 1.0) + (255,)

    fx, fy = 12, 12
    for ex in (2, 8):
        for j in range(3):
            fill(px, (fx + ex, fy + 4 + j, 2, 1), (16, 40, 14))
    fill(px, (fx + 5, fy + 8, 2, 1), (16, 40, 14))

    save(img, "textures", "entity", "slime.png")

    spec = [("body", [0, 6, 0], None, [((-6, 0, -6), (12, 12, 12), (0, 0))])]
    emit_geo(
        os.path.join(RP, "models", "entity", "slime.geo.json"),
        "geometry.rpg.slime",
        64,
        64,
        bones_of(spec),
        bounds=(2, 2, 0.8),
    )


# ---------------------------------------------------------------- DIRE WOLF
def build_wolf():
    r = random.Random(44)
    img, px = new_tex(128, 64)

    body = box_faces(12, 10, 24, 0, 0)
    head = box_faces(10, 10, 10, 80, 0)
    snout = box_faces(6, 4, 4, 80, 40)
    earR = box_faces(2, 2, 1, 96, 48)
    earL = box_faces(2, 2, 1, 102, 48)
    spike = box_faces(2, 2, 2, 108, 48)
    legFR = box_faces(4, 12, 4, 0, 40)
    legFL = box_faces(4, 12, 4, 16, 40)
    legBR = box_faces(4, 12, 4, 32, 40)
    legBL = box_faces(4, 12, 4, 48, 40)
    tail = box_faces(2, 2, 12, 64, 48)

    paint_box(px, body, FUR, r)
    paint_box(px, head, FUR, r)
    paint_box(px, snout, shade(FUR, 0.95), r)
    paint_box(px, earR, FUR_DK, r, noise=8)
    paint_box(px, earL, FUR_DK, r, noise=8)
    paint_box(px, spike, SPIKE, r, noise=6)
    for leg in (legFR, legFL, legBR, legBL):
        paint_box(px, leg, FUR, r)
    paint_box(px, tail, FUR, r)

    # ponta vermelha nos espinhos
    spx, spy = 110, 50
    dot(px, spx, spy, EYE_R)
    dot(px, spx + 1, spy, EYE_R)

    # dorso escuro e barriga clara
    tx, ty, tw_, td = body["top"]
    fill(px, (tx + 3, ty, tw_ - 6, td), FUR_DK)
    fill(px, body["bottom"], FUR_LT)
    fill(px, (24, 24, 12, 10), mix(FUR_LT, FUR, 0.35))
    fill(px, (24, 30, 12, 4), FUR_LT)

    fx, fy = 90, 10  # front da cabeca
    for ex in (2, 7):
        fill(px, (fx + ex, fy + 4, 1, 2), EYE_R)
        dot(px, fx + ex, fy + 4, EYE_R_GLOW)
        dot(px, fx + ex, fy + 5, (90, 10, 8))
    fill(px, (fx + 2, fy, 6, 2), FUR_DK)
    for _ in range(8):
        i, j = r.randrange(10), r.randrange(10)
        if not (1 <= i <= 8 and 3 <= j <= 6):
            dot(px, fx + i, fy + j, FUR_DK if r.random() < 0.5 else FUR_LT)

    sx, sy = 84, 44
    fill(px, (sx + 2, sy, 2, 2), (18, 18, 20))
    fill(px, (sx, sy + 3, 6, 1), (35, 32, 30))
    fill(px, (sx, sy + 2, 1, 2), TUSK)
    fill(px, (sx + 5, sy + 2, 1, 2), TUSK)

    for leg in (legFR, legFL, legBR, legBL):
        lx, ly, lw, lh = leg["right"]
        fill(px, (lx, ly + lh - 2, 4, 2), shade(FUR_DK, 0.85))
        lx2, ly2, lw2, lh2 = leg["front"]
        for i in (0, 3):
            dot(px, lx2 + i, ly2 + lh2 - 1, TUSK)
    tx2, ty2, tw2, td2 = tail["top"]
    fill(px, (tx2, ty2 + td2 - 5, tw2, 5), FUR_DK)

    save(img, "textures", "entity", "dire_wolf.png")

    spec = [
        (
            "body",
            [0, 17, 0],
            None,
            [
                ((-6, 12, -12), (12, 10, 24), (0, 0)),
                ((-1, 22, -7), (2, 2, 2), (108, 48)),
                ((-1, 22, -1), (2, 2, 2), (108, 48)),
                ((-1, 22, 5), (2, 2, 2), (108, 48)),
                ((-6, 22, -11), (2, 2, 2), (108, 48)),
                ((4, 22, -11), (2, 2, 2), (108, 48)),
            ],
        ),
        (
            "head",
            [0, 22, -14],
            "body",
            [
                ((-5, 18, -24), (10, 10, 10), (80, 0)),
                ((-3, 20, -28), (6, 4, 4), (80, 40)),
                ((-5, 28, -22), (2, 2, 1), (96, 48)),
                ((3, 28, -22), (2, 2, 1), (102, 48)),
            ],
        ),
        ("legFR", [-4, 12, -9], "body", [((-6, 0, -11), (4, 12, 4), (0, 40))]),
        ("legFL", [4, 12, -9], "body", [((2, 0, -11), (4, 12, 4), (16, 40))]),
        ("legBR", [-4, 12, 9], "body", [((-6, 0, 7), (4, 12, 4), (32, 40))]),
        ("legBL", [4, 12, 9], "body", [((2, 0, 7), (4, 12, 4), (48, 40))]),
        ("tail", [0, 19, 12], "body", [((-1, 18, 12), (2, 2, 12), (64, 48))]),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "dire_wolf.geo.json"),
        "geometry.rpg.dire_wolf",
        128,
        64,
        bones_of(spec),
        bounds=(4, 4, 1.8),
    )


# ---------------------------------------------------------------- ARMAS 3D (64x64)
def build_sword():
    r = random.Random(55)
    img, px = new_tex(64, 64)
    handle = box_faces(2, 6, 2, 0, 0)
    pommel = box_faces(3, 2, 3, 8, 0)
    guard = box_faces(6, 2, 2, 20, 0)
    blade = box_faces(2, 14, 2, 36, 0)
    tip = box_faces(2, 2, 2, 44, 0)

    paint_box(px, handle, WOOD, r, noise=10)
    for _, (x, y, w, h) in handle.items():
        if h > 2:
            for j in range(1, h, 2):
                fill(px, (x, y + j, w, 1), WOOD_DK)
    paint_box(px, pommel, METAL_DK, r, noise=8)
    fill(px, pommel["bottom"], GEM)
    dot(px, 15, 1, GEM_LT)
    paint_box(px, guard, METAL_DK, r, noise=8)
    fill(px, guard["top"], METAL)
    dot(px, 23, 3, BLOOD)
    paint_box(px, blade, METAL, r, noise=8)
    paint_box(px, tip, METAL, r, noise=8)
    bx, by, bw, bh = blade["right"]
    for j in range(bh):
        dot(px, bx, by + j, METAL_HI)
    lx, ly, lw, lh = blade["left"]
    for j in range(lh):
        for i in range(lw):
            c = px[lx + i, ly + j]
            px[lx + i, ly + j] = shade(c[:3], 0.75) + (255,)
    for name in ("front", "back"):
        cx_, cy_, cw_, ch_ = blade[name]
        for j in range(ch_):
            dot(px, cx_, cy_ + j, METAL_LT)
    for name in ("front", "right", "back"):
        x, y, w, h = blade[name]
        for ox, oy in ((0, 3), (1, 8)):
            if ox < w and oy < h:
                dot(px, x + ox, y + oy, BLOOD)

    save(img, "textures", "models", "items", "rpg_sword.png")

    spec = [
        (
            "rpg_sword",
            [0, 0, 0],
            None,
            [
                ((-1.5, -12, -1.5), (3, 2, 3), (8, 0)),
                ((-1, -10, -1), (2, 6, 2), (0, 0)),
                ((-3, -4, -1), (6, 2, 2), (20, 0)),
                ((-1, -2, -1), (2, 14, 2), (36, 0)),
                ((-1, 12, -1), (2, 2, 2), (44, 0)),
            ],
        )
    ]
    emit_geo(
        os.path.join(RP, "models", "items", "rpg_sword.geo.json"),
        "geometry.rpg.sword",
        64,
        64,
        bones_of(spec),
        bounds=(2, 3, 1.0),
        binding="query.item_slot_to_bone_name(context.item_slot)",
        fmt="1.16.0",
    )


def build_axe():
    r = random.Random(66)
    img, px = new_tex(64, 64)
    handle = box_faces(2, 14, 2, 0, 0)
    headL = box_faces(6, 7, 2, 8, 0)
    headR = box_faces(6, 7, 2, 24, 0)

    paint_box(px, handle, WOOD, r, noise=10)
    for _, (x, y, w, h) in handle.items():
        if h > 2:
            for j in range(1, h, 2):
                fill(px, (x, y + j, w, 1), WOOD_DK)
    paint_box(px, headL, METAL, r, noise=8)
    paint_box(px, headR, METAL, r, noise=8)
    fx, fy, fw, fh = headL["front"]
    for j in range(fh):
        dot(px, fx, fy + j, METAL_HI)
    fx, fy, fw, fh = headR["front"]
    for j in range(fh):
        dot(px, fx + fw - 1, fy + j, METAL_HI)
    x, y, w, h = headL["right"]
    for j in range(h):
        dot(px, x, y + j, METAL_HI)
    x, y, w, h = headR["left"]
    for j in range(h):
        dot(px, x + w - 1, y + j, METAL_HI)
    for face in (headL["front"], headR["front"]):
        x, y, w, h = face
        dot(px, x + 2, y + 2, BLOOD)
        dot(px, x + 3, y + 4, BLOOD)

    save(img, "textures", "models", "items", "rpg_axe.png")

    spec = [
        (
            "rpg_axe",
            [0, 0, 0],
            None,
            [
                ((-1, -7, -1), (2, 14, 2), (0, 0)),
                ((-8, 1, -1), (6, 7, 2), (8, 0)),
                ((2, 1, -1), (6, 7, 2), (24, 0)),
            ],
        )
    ]
    emit_geo(
        os.path.join(RP, "models", "items", "rpg_axe.geo.json"),
        "geometry.rpg.axe",
        64,
        64,
        bones_of(spec),
        bounds=(3, 3, 0.8),
        binding="query.item_slot_to_bone_name(context.item_slot)",
        fmt="1.16.0",
    )


def build_dagger():
    r = random.Random(77)
    img, px = new_tex(64, 64)
    handle = box_faces(2, 4, 2, 0, 0)
    guard = box_faces(4, 1, 2, 8, 0)
    blade = box_faces(1, 6, 2, 20, 0)
    tip = box_faces(1, 2, 1, 26, 0)

    paint_box(px, handle, hexc("3d2b4f"), r, noise=10)
    fill(px, handle["bottom"], METAL_DK)
    paint_box(px, guard, METAL_DK, r, noise=8)
    paint_box(px, blade, METAL, r, noise=8)
    paint_box(px, tip, METAL_LT, r, noise=6)
    for name in ("right", "left"):
        x, y, w, h = blade[name]
        for j in range(h):
            dot(
                px,
                x + (0 if name == "right" else w - 1),
                y + j,
                METAL_LT if j % 2 == 0 else METAL,
            )
    fx, fy, fw, fh = blade["front"]
    dot(px, fx, fy + 1, BLOOD)
    dot(px, fx, fy + 4, BLOOD)
    dot(px, 27, 1, POISON)

    save(img, "textures", "models", "items", "rpg_dagger.png")

    spec = [
        (
            "rpg_dagger",
            [0, 0, 0],
            None,
            [
                ((-1, -7, -1), (2, 4, 2), (0, 0)),
                ((-2, -3, -1), (4, 1, 2), (8, 0)),
                ((-0.5, -2, -1), (1, 6, 2), (20, 0)),
                ((-0.5, 4, -0.5), (1, 2, 1), (26, 0)),
            ],
        )
    ]
    emit_geo(
        os.path.join(RP, "models", "items", "rpg_dagger.geo.json"),
        "geometry.rpg.dagger",
        64,
        64,
        bones_of(spec),
        bounds=(1.5, 2, 0.6),
        binding="query.item_slot_to_bone_name(context.item_slot)",
        fmt="1.16.0",
    )


# ---------------------------------------------------------------- ICONES
def icon_canvas():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    return img, img.load()


def icon_sword():
    img, px = icon_canvas()
    for t in range(14):
        dot(px, 8 + t, 23 - t, METAL)
        dot(px, 9 + t, 23 - t, METAL)
        dot(px, 10 + t, 22 - t, METAL_DK)
    for t in (4, 5, 10, 11):
        dot(px, 8 + t, 23 - t, BLOOD)
    dot(px, 21, 10, METAL_HI)
    dot(px, 22, 9, METAL_HI)
    dot(px, 23, 8, METAL_HI)
    for gx, gy in ((6, 21), (7, 22), (7, 23), (10, 25), (11, 26), (10, 24)):
        dot(px, gx, gy, METAL_DK)
    for t in range(3):
        dot(px, 7 - t, 24 + t, WOOD)
        dot(px, 6 - t, 24 + t, WOOD_DK)
    dot(px, 4, 27, GEM)
    return outline(img)


def icon_axe():
    img, px = icon_canvas()
    for t in range(15):
        dot(px, 9 + t, 26 - t, WOOD)
        dot(px, 10 + t, 26 - t, WOOD_DK)
    left_head = [
        (13, 11), (12, 12), (11, 13), (10, 14), (14, 11), (13, 12), (12, 13), (11, 14),
        (15, 12), (14, 13), (13, 14), (12, 15), (15, 13), (14, 14), (13, 15),
        (15, 14), (14, 15), (15, 15),
    ]
    right_head = [
        (20, 5), (21, 5), (22, 5), (19, 6), (20, 6), (21, 6), (22, 6), (23, 6),
        (19, 7), (20, 7), (21, 7), (22, 7), (23, 7), (18, 8), (19, 8), (20, 8),
        (21, 8), (22, 8), (23, 8), (18, 9), (19, 9), (20, 9), (21, 9), (22, 9),
        (19, 10), (20, 10), (21, 10), (20, 11),
    ]
    for x, y in left_head + right_head:
        c = METAL if (x + y) % 3 else METAL_LT
        dot(px, x, y, c)
    dot(px, 10, 14, METAL_HI)
    dot(px, 23, 6, METAL_HI)
    dot(px, 21, 8, BLOOD)
    dot(px, 13, 13, BLOOD)
    return outline(img)


def icon_dagger():
    img, px = icon_canvas()
    for t in range(8):
        dot(px, 12 + t, 19 - t, METAL)
        dot(px, 13 + t, 19 - t, METAL_DK)
    dot(px, 13, 18, BLOOD)
    dot(px, 17, 14, BLOOD)
    dot(px, 20, 11, METAL_HI)
    for gx, gy in ((10, 20), (9, 19), (14, 22), (15, 23)):
        dot(px, gx, gy, METAL_DK)
    for t in range(3):
        dot(px, 10 - t, 22 + t, hexc("3d2b4f"))
        dot(px, 9 - t, 22 + t, hexc("2a1d38"))
    dot(px, 7, 25, METAL_DK)
    return outline(img)


# ---------------------------------------------------------------- ICONES PACK
def build_pack_icon():
    small = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = small.load()
    bg = hexc("1a1c2c")
    for y in range(32):
        c = mix(bg, hexc("2d2b44"), 1.0 - abs(y - 16) / 18.0)
        for x in range(32):
            px[x, y] = c + (255,)
    for t in range(22):
        dot(px, 4 + t, 28 - t, METAL_DK)
    for t in range(20):
        dot(px, 5 + t, 28 - t, METAL)
    shield = []
    for y in range(6, 22):
        half = 6 if y < 18 else max(1, 6 - (y - 17))
        for x in range(16 - half, 16 + half):
            shield.append((x, y))
    for x, y in shield:
        px[x, y] = hexc("3b4a5c")
    edge = {(x, y) for x, y in shield} - {
        (x, y) for x, y in shield if 10 < x < 21 and 7 < y < 21
    }
    for x, y in edge:
        px[x, y] = GOLD
    fill_like = [(x, y) for x, y in shield if 13 <= x <= 18 and 10 <= y <= 15]
    for x, y in fill_like:
        px[x, y] = GEM
    px[15, 12] = GEM_LT
    px[16, 12] = GEM_LT
    big = small.resize((256, 256), Image.NEAREST)
    save(big, "pack_icon.png")
    shutil.copy(os.path.join(RP, "pack_icon.png"), os.path.join(BP, "pack_icon.png"))


# ---------------------------------------------------------------- MAIN
def main():
    os.makedirs(BP, exist_ok=True)
    os.makedirs(RP, exist_ok=True)
    build_goblin()
    build_orc()
    build_slime()
    build_wolf()
    build_sword()
    build_axe()
    build_dagger()

    icons = {
        "rpg_sword": icon_sword(),
        "rpg_axe": icon_axe(),
        "rpg_dagger": icon_dagger(),
    }
    for name, im in icons.items():
        save(im, "textures", "items", f"{name}.png")

    build_pack_icon()

    out = os.path.join(ROOT, "Addon-RPG.mcaddon")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in (BP, RP):
            for base, _, files in os.walk(folder):
                for fn in files:
                    if fn.endswith(".mcaddon"):
                        continue
                    full = os.path.join(base, fn)
                    rel = os.path.relpath(full, ROOT)
                    z.write(full, rel)
    print("Assets gerados em", RP, "e", BP)
    print("Pacote:", out)


if __name__ == "__main__":
    main()
