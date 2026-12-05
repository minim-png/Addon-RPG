#!/usr/bin/env python3
"""Gera todas as texturas pixel art, geometrias 3D e icones do Addon RPG.

Uso:  python3 tools/build_assets.py
"""
import json
import math
import os
import random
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
    """Layout classico de box UV (ordem: top, bottom, right, front, left, back)."""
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
        bone = {
            "name": b["name"],
            "pivot": b["pivot"],
        }
        if binding:
            bone["binding"] = binding
        if b.get("parent"):
            bone["parent"] = b["parent"]
        bone["cubes"] = [
            {
                "origin": list(c[0]),
                "size": list(c[1]),
                "uv": list(c[2]),
            }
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
        {
            "name": name,
            "pivot": pivot,
            "parent": parent,
            "cubes": cubes,
        }
        for name, pivot, parent, cubes in spec
    ]


# ---------------------------------------------------------------- GOBLIN
def build_goblin():
    skin = hexc("5a8f3c")
    dark_skin = hexc("3f6d2b")
    cloth = hexc("7a5230")
    eye = hexc("ffd23f")
    r = random.Random(11)
    img, px = new_tex(64, 64)

    head = box_faces(6, 6, 6, 0, 0)
    body = box_faces(6, 6, 4, 32, 0)
    armR = box_faces(2, 6, 2, 32, 16)
    armL = box_faces(2, 6, 2, 48, 16)
    legR = box_faces(2, 4, 2, 0, 20)
    legL = box_faces(2, 4, 2, 8, 20)
    earR = box_faces(2, 1, 1, 0, 32)
    earL = box_faces(2, 1, 1, 4, 32)
    nose = box_faces(2, 1, 1, 8, 32)

    paint_box(px, head, skin, r)
    paint_box(px, body, cloth, r)
    paint_box(px, armR, skin, r)
    paint_box(px, armL, skin, r)
    paint_box(px, legR, shade(cloth, 0.8), r)
    paint_box(px, legL, shade(cloth, 0.8), r)
    paint_box(px, earR, dark_skin, r)
    paint_box(px, earL, dark_skin, r)
    paint_box(px, nose, shade(skin, 0.75), r, noise=6)

    # rosto (front da cabeca = 6,6,6,6)
    fx, fy = 6, 6
    for x in (1, 4):
        dot(px, fx + x, fy + 1, shade(dark_skin, 0.7))  # sobrancelhas
    for x, y in ((1, 2), (1, 3), (4, 2), (4, 3)):
        dot(px, fx + x, fy + y, eye)
    dot(px, fx + 1, fy + 3, (20, 20, 20))
    dot(px, fx + 4, fy + 3, (20, 20, 20))
    for x in range(1, 5):  # boca
        dot(px, fx + x, fy + 4, (30, 40, 22))
    for x in (1, 2, 4):  # dentes
        dot(px, fx + x, fy + 5, hexc("e8e4d0"))

    # roupa: pele aparecendo no ombro + cinto
    fill(px, (36, 4, 6, 1), skin)  # topo do peito
    fill(px, (36, 9, 6, 1), shade(cloth, 0.55))  # barra da tunica
    fill(px, (36, 8, 6, 1), shade(cloth, 0.5))  # cinto
    dot(px, 38, 8, hexc("c9a227"))
    # bracos: munhecas com faixa
    for arm in (armR, armL):
        ax, ay, aw, ah = arm["right"]
        fill(px, (ax, ay + ah - 2, 2, 2), shade(skin, 1.08))

    # pernas: pes escuros
    for leg in (legR, legL):
        lx, ly, lw, lh = leg["right"]
        fill(px, (lx, ly + lh - 1, 2, 1), shade(cloth, 0.45))

    save(img, "textures", "entity", "goblin.png")

    spec = [
        ("body", [0, 10, 0], None, [((-3, 4, -2), (6, 6, 4), (32, 0))]),
        (
            "head",
            [0, 10, 0],
            "body",
            [
                ((-3, 10, -3), (6, 6, 6), (0, 0)),
                ((-6, 12, -1), (2, 1, 1), (0, 32)),
                ((4, 12, -1), (2, 1, 1), (4, 32)),
                ((-1, 12, -4), (2, 1, 1), (8, 32)),
            ],
        ),
        ("armR", [-4, 9, 0], "body", [((-5, 3, -1), (2, 6, 2), (32, 16))]),
        ("armL", [4, 9, 0], "body", [((3, 3, -1), (2, 6, 2), (48, 16))]),
        ("legR", [-1, 4, 0], "body", [((-2, 0, -1), (2, 4, 2), (0, 20))]),
        ("legL", [1, 4, 0], "body", [((0, 0, -1), (2, 4, 2), (8, 20))]),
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
    skin = hexc("4e7a34")
    dark_skin = hexc("365323")
    leather = hexc("6b4a2b")
    tusk = hexc("e8dcc0")
    r = random.Random(22)
    img, px = new_tex(64, 64)

    head = box_faces(8, 8, 8, 0, 0)
    body = box_faces(10, 10, 6, 32, 0)
    armR = box_faces(4, 10, 4, 0, 16)
    armL = box_faces(4, 10, 4, 16, 16)
    legR = box_faces(4, 8, 4, 32, 16)
    legL = box_faces(4, 8, 4, 48, 16)
    tuskR = box_faces(1, 2, 1, 0, 32)
    tuskL = box_faces(1, 2, 1, 2, 32)

    paint_box(px, head, skin, r)
    paint_box(px, body, skin, r)
    paint_box(px, armR, skin, r)
    paint_box(px, armL, skin, r)
    paint_box(px, legR, shade(leather, 0.75), r)
    paint_box(px, legL, shade(leather, 0.75), r)
    paint_box(px, tuskR, tusk, r, noise=6)
    paint_box(px, tuskL, tusk, r, noise=6)

    fx, fy = 8, 8  # front da cabeca
    # pintura de guerra
    dot(px, fx + 3, fy + 0, hexc("7a2015"))
    dot(px, fx + 4, fy + 0, hexc("7a2015"))
    dot(px, fx + 2, fy + 1, hexc("7a2015"))
    dot(px, fx + 5, fy + 1, hexc("7a2015"))
    # sobrancelhas
    for x in (1, 2, 5, 6):
        dot(px, fx + x, fy + 2, shade(dark_skin, 0.6))
    # olhos vermelhos
    for x, y in ((2, 3), (5, 3)):
        dot(px, fx + x, fy + y, hexc("d43a2f"))
    # nariz chato
    fill(px, (fx + 3, fy + 4, 2, 1), shade(skin, 0.7))
    # boca
    fill(px, (fx + 2, fy + 6, 4, 1), (40, 28, 18))
    fill(px, (fx + 1, fy + 6, 1, 2), tusk)  # presas na face
    fill(px, (fx + 6, fy + 6, 1, 2), tusk)

    # peitoral de couro com faixa diagonal
    bx, by = 38, 6  # front do corpo (10x10)
    fill(px, (bx, by, 10, 3), shade(skin, 0.95))
    fill(px, (bx, by + 3, 10, 7), leather)
    for i in range(10):
        yy = by + 2 + int(i * 0.7)
        if yy < by + 10:
            dot(px, bx + i, yy, shade(leather, 0.6))
    fill(px, (bx, by + 8, 10, 2), shade(leather, 0.55))
    fill(px, (bx + 4, by + 8, 2, 2), hexc("c9a227"))
    # ombreiras
    for arm in (armR, armL):
        ax, ay, aw, ah = arm["top"]
        fill(px, (ax, ay, 4, 4), shade(leather, 0.8))
        fill(px, (ax, ay + 4, 4, 2), shade(leather, 0.55))
    # luvas
    for arm in (armR, armL):
        ax, ay, aw, ah = arm["right"]
        fill(px, (ax, ay + ah - 3, 4, 3), shade(leather, 0.45))

    save(img, "textures", "entity", "orc.png")

    spec = [
        ("body", [0, 18, 0], None, [((-5, 8, -3), (10, 10, 6), (32, 0))]),
        (
            "head",
            [0, 18, 0],
            "body",
            [
                ((-4, 18, -4), (8, 8, 8), (0, 0)),
                ((-3, 18, -5), (1, 2, 1), (0, 32)),
                ((2, 18, -5), (1, 2, 1), (2, 32)),
            ],
        ),
        ("armR", [-7, 17, 0], "body", [((-9, 8, -2), (4, 10, 4), (0, 16))]),
        ("armL", [7, 17, 0], "body", [((5, 8, -2), (4, 10, 4), (16, 16))]),
        ("legR", [-2, 8, 0], "body", [((-4, 0, -2), (4, 8, 4), (32, 16))]),
        ("legL", [2, 8, 0], "body", [((0, 0, -2), (4, 8, 4), (48, 16))]),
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
        # nucleo escuro central arredondado
        cx, cy, cs = x + w // 2 - 3, y + h // 2 - 3, 6
        for i in range(cs):
            for j in range(cs):
                if (i in (0, cs - 1)) and (j in (0, cs - 1)):
                    continue
                c = shade(core, f * (1.0 + 0.06 * ((i + j) % 2)))
                px[cx + i, cy + j] = c + (255,)
        # brilhos
        for _ in range(5):
            i, j = r.randrange(1, w - 1), r.randrange(1, h - 1)
            if not (abs(i - w // 2) < 5 and abs(j - h // 2) < 5):
                px[x + i, y + j] = shade(gel_light, 1.0) + (255,)

    fx, fy = 12, 12  # front
    for ex in (2, 8):  # olhos
        for j in range(3):
            fill(px, (fx + ex, fy + 4 + j, 2, 1), (16, 40, 14))
    fill(px, (fx + 5, fy + 8, 2, 1), (16, 40, 14))  # boca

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
    fur = hexc("5a5f66")
    fur_dark = hexc("42474e")
    belly = hexc("8b9199")
    eye = hexc("ff5030")
    r = random.Random(44)
    img, px = new_tex(128, 64)

    body = box_faces(12, 10, 24, 0, 0)
    head = box_faces(10, 10, 10, 80, 0)
    snout = box_faces(6, 4, 4, 80, 40)
    earR = box_faces(2, 2, 1, 104, 40)
    earL = box_faces(2, 2, 1, 108, 40)
    legFR = box_faces(4, 12, 4, 0, 40)
    legFL = box_faces(4, 12, 4, 16, 40)
    legBR = box_faces(4, 12, 4, 32, 40)
    legBL = box_faces(4, 12, 4, 48, 40)
    tail = box_faces(2, 2, 12, 64, 48)

    paint_box(px, body, fur, r)
    paint_box(px, head, fur, r)
    paint_box(px, snout, shade(fur, 0.95), r)
    paint_box(px, earR, fur_dark, r, noise=8)
    paint_box(px, earL, fur_dark, r, noise=8)
    for leg in (legFR, legFL, legBR, legBL):
        paint_box(px, leg, fur, r)
    paint_box(px, tail, fur, r)

    # faixa escura no dorso (faces top do corpo)
    tx, ty, tw_, td = body["top"]
    fill(px, (tx + 3, ty, tw_ - 6, td), fur_dark)
    # barriga clara (bottom do corpo)
    fill(px, body["bottom"], belly)
    # peito claro (front do corpo)
    fill(px, (24, 24, 12, 10), mix(belly, fur, 0.35))
    fill(px, (24, 30, 12, 4), belly)

    fx, fy = 90, 10  # front da cabeca
    # olhos brilhantes
    for ex in (2, 7):
        fill(px, (fx + ex, fy + 4, 1, 2), eye)
        dot(px, fx + ex, fy + 5, (90, 10, 8))
    # testa escura
    fill(px, (fx + 2, fy, 6, 2), shade(fur_dark, 1.0))
    # focinho preto no snout front
    sx, sy = 84, 44
    fill(px, (sx + 2, sy, 2, 2), (18, 18, 20))
    fill(px, (sx, sy + 3, 6, 1), (35, 32, 30))
    dot(px, sx, sy + 2, hexc("e8e4d0"))  # presas
    dot(px, sx + 5, sy + 2, hexc("e8e4d0"))
    # patas escuras + garras
    for leg in (legFR, legFL, legBR, legBL):
        lx, ly, lw, lh = leg["right"]
        fill(px, (lx, ly + lh - 2, 4, 2), shade(fur_dark, 0.8))
        dot(px, lx, ly + lh - 1, (20, 20, 22))
        dot(px, lx + 3, ly + lh - 1, (20, 20, 22))
    # ponta da cauda escura
    tx2, ty2, tw2, td2 = tail["top"]
    fill(px, (tx2, ty2 + td2 - 5, tw2, 5), fur_dark)

    save(img, "textures", "entity", "dire_wolf.png")

    spec = [
        ("body", [0, 17, 0], None, [((-6, 12, -12), (12, 10, 24), (0, 0))]),
        (
            "head",
            [0, 22, -14],
            "body",
            [
                ((-5, 18, -24), (10, 10, 10), (80, 0)),
                ((-3, 20, -28), (6, 4, 4), (80, 40)),
                ((-5, 28, -22), (2, 2, 1), (104, 40)),
                ((3, 28, -22), (2, 2, 1), (108, 40)),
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


# ---------------------------------------------------------------- ARMAS 3D
STEEL = hexc("cfd6de")
STEEL_DK = hexc("8b95a3")
STEEL_LT = hexc("f2f6fa")
GOLD = hexc("c9a227")
WOOD = hexc("6e4a28")
WOOD_DK = hexc("4c3117")
POISON = hexc("59c135")


def build_sword():
    r = random.Random(55)
    img, px = new_tex(32, 32)
    handle = box_faces(2, 5, 2, 0, 0)
    guard = box_faces(5, 1, 2, 8, 0)
    blade = box_faces(2, 12, 2, 24, 0)

    paint_box(px, handle, WOOD, r, noise=10)
    # empunhadura com tiras
    for _, (x, y, w, h) in handle.items():
        if h > 2:
            for j in range(1, h, 2):
                fill(px, (x, y + j, w, 1), WOOD_DK)
    fill(px, handle["bottom"], GOLD)
    paint_box(px, guard, GOLD, r, noise=10)
    paint_box(px, blade, STEEL, r, noise=8)
    # fio claro na face right, sombra na left
    bx, by, bw, bh = blade["right"]
    for j in range(bh):
        dot(px, bx, by + j, STEEL_LT)
    lx, ly, lw, lh = blade["left"]
    for j in range(lh):
        for i in range(lw):
            c = px[lx + i, ly + j]
            px[lx + i, ly + j] = shade(c[:3], 0.72) + (255,)
    # cume central na front/back
    for name in ("front", "back"):
        cx_, cy_, cw_, ch_ = blade[name]
        for j in range(ch_):
            dot(px, cx_ + 1, cy_ + j, STEEL_LT)

    save(img, "textures", "models", "items", "rpg_sword.png")

    spec = [
        ("rpg_sword", [0, 0, 0], None, [
            ((-1, -9, -1), (2, 5, 2), (0, 0)),
            ((-2, -4, -1), (5, 1, 2), (8, 0)),
            ((-1, -3, -1), (2, 12, 2), (24, 0)),
        ])
    ]
    emit_geo(
        os.path.join(RP, "models", "items", "rpg_sword.geo.json"),
        "geometry.rpg.sword",
        32,
        32,
        bones_of(spec),
        bounds=(2, 3, 0.8),
        binding="query.item_slot_to_bone_name(context.item_slot)",
        fmt="1.16.0",
    )


def build_axe():
    r = random.Random(66)
    img, px = new_tex(32, 32)
    handle = box_faces(2, 13, 2, 0, 0)
    head = box_faces(6, 5, 2, 12, 0)
    beard = box_faces(3, 3, 2, 0, 16)

    paint_box(px, handle, WOOD, r, noise=10)
    for _, (x, y, w, h) in handle.items():
        if h > 2:
            for j in range(1, h, 2):
                fill(px, (x, y + j, w, 1), WOOD_DK)
    fill(px, handle["bottom"], hexc("3a2510"))
    paint_box(px, head, STEEL, r, noise=8)
    paint_box(px, beard, STEEL, r, noise=8)
    # fio de corte claro (face right do cabeca e do beard)
    for face in (head["right"], beard["right"]):
        x, y, w, h = face
        for j in range(h):
            dot(px, x, y + j, STEEL_LT)
    # recesso no centro do cabeca
    hx, hy = 14, 2
    dot(px, hx + 2, hy + 2, STEEL_DK)

    save(img, "textures", "models", "items", "rpg_axe.png")

    spec = [
        ("rpg_axe", [0, 0, 0], None, [
            ((-1, -7, -1), (2, 13, 2), (0, 0)),
            ((1, 2, -1), (6, 5, 2), (12, 0)),
            ((1, -1, -1), (3, 3, 2), (0, 16)),
        ])
    ]
    emit_geo(
        os.path.join(RP, "models", "items", "rpg_axe.geo.json"),
        "geometry.rpg.axe",
        32,
        32,
        bones_of(spec),
        bounds=(2, 3, 0.8),
        binding="query.item_slot_to_bone_name(context.item_slot)",
        fmt="1.16.0",
    )


def build_dagger():
    r = random.Random(77)
    img, px = new_tex(32, 32)
    handle = box_faces(2, 4, 2, 0, 0)
    guard = box_faces(4, 1, 2, 8, 0)
    blade = box_faces(1, 6, 2, 20, 0)

    paint_box(px, handle, hexc("3d2b4f"), r, noise=10)
    fill(px, handle["bottom"], GOLD)
    paint_box(px, guard, GOLD, r, noise=8)
    paint_box(px, blade, STEEL_DK, r, noise=8)
    # lamina com marca de veneno
    for name in ("right", "left"):
        x, y, w, h = blade[name]
        for j in range(h):
            dot(px, x + (0 if name == "right" else w - 1), y + j, POISON)
    fx, fy, fw, fh = blade["front"]
    fill(px, (fx, fy + fh - 2, fw, 2), mix(STEEL_LT, POISON, 0.45))

    save(img, "textures", "models", "items", "rpg_dagger.png")

    spec = [
        ("rpg_dagger", [0, 0, 0], None, [
            ((-1, -6, -1), (2, 4, 2), (0, 0)),
            ((-2, -2, -1), (4, 1, 2), (8, 0)),
            ((-0.5, -1, -1), (1, 6, 2), (20, 0)),
        ])
    ]
    emit_geo(
        os.path.join(RP, "models", "items", "rpg_dagger.geo.json"),
        "geometry.rpg.dagger",
        32,
        32,
        bones_of(spec),
        bounds=(2, 2, 0.6),
        binding="query.item_slot_to_bone_name(context.item_slot)",
        fmt="1.16.0",
    )


# ---------------------------------------------------------------- ICONES
def icon_canvas():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    return img, img.load()


def icon_sword():
    img, px = icon_canvas()
    steel_l, steel_d = STEEL_LT, STEEL_DK
    for t in range(12):  # lamina diagonal
        dot(px, 9 + t, 22 - t, steel_l)
        dot(px, 10 + t, 22 - t, steel_l)
        dot(px, 11 + t, 21 - t, steel_d)
    dot(px, 21, 10, steel_l)
    dot(px, 22, 9, steel_l)
    for gx, gy in ((7, 22), (6, 21), (10, 25), (11, 26)):  # guarda
        dot(px, gx, gy, GOLD)
    for t in range(3):  # cabo
        dot(px, 7 - t, 24 + t, WOOD)
        dot(px, 6 - t, 24 + t, WOOD_DK)
    dot(px, 4, 27, GOLD)
    dot(px, 3, 28, shade(GOLD, 0.8))
    return outline(img)


def icon_axe():
    img, px = icon_canvas()
    for t in range(15):  # cabo
        dot(px, 7 + t, 26 - t, WOOD)
        dot(px, 8 + t, 26 - t, WOOD_DK)
    head = [
        (17, 6), (18, 5), (19, 5), (20, 5), (21, 5), (22, 6), (23, 7),
        (16, 7), (17, 7), (18, 6), (19, 6), (20, 6), (21, 6), (22, 7), (23, 8),
        (15, 8), (16, 8), (17, 8), (18, 7), (19, 7), (20, 7), (21, 7), (22, 8), (23, 9),
        (15, 9), (16, 9), (17, 9), (18, 8), (19, 8), (20, 8), (21, 8), (22, 9), (23, 10),
        (15, 10), (16, 10), (17, 10), (18, 9), (19, 9), (20, 9), (21, 9), (22, 10),
        (16, 11), (17, 11), (18, 10), (19, 10), (20, 10), (21, 10),
        (17, 12), (18, 11), (19, 11), (20, 11),
    ]
    for i, (x, y) in enumerate(head):
        c = STEEL_LT if x <= 16 else (STEEL if x <= 21 else STEEL_DK)
        dot(px, x, y, c)
    for t in range(4):  # bigorna inferior
        dot(px, 17 + t, 13, STEEL_DK)
    return outline(img)


def icon_dagger():
    img, px = icon_canvas()
    for t in range(8):  # lamina curta
        dot(px, 12 + t, 19 - t, mix(STEEL_LT, POISON, 0.25))
        dot(px, 13 + t, 19 - t, STEEL_DK)
    dot(px, 20, 11, STEEL_LT)
    for gx, gy in ((10, 20), (9, 19), (14, 22), (15, 23)):
        dot(px, gx, gy, GOLD)
    for t in range(3):
        dot(px, 10 - t, 22 + t, hexc("3d2b4f"))
        dot(px, 9 - t, 22 + t, hexc("2a1d38"))
    dot(px, 7, 25, GOLD)
    return outline(img)


# ---------------------------------------------------------------- ICONES PACK
def build_pack_icon():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    small = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = small.load()
    bg = hexc("1a1c2c")
    for y in range(32):
        c = mix(bg, hexc("2d2b44"), 1.0 - abs(y - 16) / 18.0)
        for x in range(32):
            px[x, y] = c + (255,)
    # espada diagonal grande atras do escudo
    for t in range(22):
        dot(px, 4 + t, 28 - t, STEEL_DK)
    for t in range(20):
        dot(px, 5 + t, 28 - t, STEEL)
    # escudo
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
        px[x, y] = hexc("d43a2f")
    px[15, 12] = hexc("ff7a6a")
    px[16, 12] = hexc("ff7a6a")
    big = small.resize((256, 256), Image.NEAREST)
    img = big
    save(img, "pack_icon.png")
    import shutil

    shutil.copy(
        os.path.join(RP, "pack_icon.png"), os.path.join(BP, "pack_icon.png")
    )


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

    # empacota .mcaddon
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
