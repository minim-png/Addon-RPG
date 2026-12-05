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

    head = box_faces(8, 8, 8, 0, 0)
    earR = box_faces(4, 5, 2, 0, 16)
    earL = box_faces(4, 5, 2, 12, 16)
    nose = box_faces(2, 2, 3, 24, 16)
    body = box_faces(6, 8, 4, 0, 26)
    armR = box_faces(2, 9, 2, 20, 26)
    armL = box_faces(2, 9, 2, 28, 26)
    legR = box_faces(2, 6, 2, 36, 26)
    legL = box_faces(2, 6, 2, 44, 26)

    paint_box(px, head, SKIN_G, r)
    paint_box(px, earR, SKIN_G, r)
    paint_box(px, earL, SKIN_G, r)
    paint_box(px, nose, shade(SKIN_G, 0.82), r, noise=6)
    paint_box(px, body, SKIN_G, r)
    paint_box(px, armR, SKIN_G, r)
    paint_box(px, armL, SKIN_G, r)
    paint_box(px, legR, shade(SKIN_G_DK, 1.1), r)
    paint_box(px, legL, shade(SKIN_G_DK, 1.1), r)

    # rosto: sobrancelhas bravas, olhos amarelos enormes, sorriso serrilhado
    fx, fy = 8, 8
    fill(px, (fx + 1, fy + 2, 2, 1), shade(SKIN_G_DK, 0.55))
    fill(px, (fx + 5, fy + 2, 2, 1), shade(SKIN_G_DK, 0.55))
    for ex in (2, 5):
        fill(px, (fx + ex, fy + 3, 2, 2), EYE_Y)
        dot(px, fx + ex, fy + 3, EYE_Y_GLOW)
        dot(px, fx + ex + 1, fy + 4, (24, 26, 16))
    fill(px, (fx + 3, fy + 5, 2, 1), shade(SKIN_G, 0.7))
    fill(px, (fx + 1, fy + 6, 6, 2), (26, 34, 18))
    for x in (1, 3, 4, 6):
        dot(px, fx + x, fy + 6, TUSK)
    for x in (2, 4, 5):
        dot(px, fx + x, fy + 7, TUSK)

    # orelhas: interior claro e ponta escura
    for ear in (earR, earL):
        ex_, ey_, ew_, eh_ = ear["front"]
        fill(px, (ex_ + 1, ey_ + 1, ew_ - 2, eh_ - 2), shade(SKIN_G_LT, 0.9))
        fill(px, (ex_, ey_, ew_, 1), shade(SKIN_G_DK, 0.8))

    # corpo: costelas marcadas e tanga esfarrapada
    bx, by, bw, bh = body["front"]
    fill(px, (bx, by + bh - 3, bw, 3), CLOTH)
    fill(px, (bx, by + bh - 3, bw, 1), shade(CLOTH, 0.7))
    for i in (0, 3):
        dot(px, bx + i, by + bh - 1, shade(CLOTH, 0.55))
    for j in (2, 4):
        fill(px, (bx + 2, by + j, 2, 1), shade(SKIN_G, 0.85))

    # bracos magros: antebraco claro, garra
    for arm in (armR, armL):
        ax, ay, aw, ah = arm["front"]
        fill(px, (ax, ay + 5, aw, 2), shade(SKIN_G_LT, 0.95))
        dot(px, ax, ay + ah - 1, TUSK)
        dot(px, ax + aw - 1, ay + ah - 1, TUSK)

    save(img, "textures", "entity", "goblin.png")

    spec = [
        ("body", [0, 6, 0], None, [((-3, 6, -2), (6, 8, 4), (0, 26))]),
        (
            "head",
            [0, 14, -2],
            "body",
            [
                ((-4, 14, -6), (8, 8, 8), (0, 0)),
                ((-10, 16, -4), (4, 5, 2), (0, 16)),
                ((6, 16, -4), (4, 5, 2), (12, 16)),
                ((-1, 16, -9), (2, 2, 3), (24, 16)),
            ],
        ),
        ("armR", [-4, 13, 0], "body", [((-5, 4, -1), (2, 9, 2), (20, 26))]),
        ("armL", [4, 13, 0], "body", [((3, 4, -1), (2, 9, 2), (28, 26))]),
        ("legR", [-2, 6, 0], "body", [((-3, 0, -1), (2, 6, 2), (36, 26))]),
        ("legL", [2, 6, 0], "body", [((1, 0, -1), (2, 6, 2), (44, 26))]),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "goblin.geo.json"),
        "geometry.rpg.goblin",
        64,
        64,
        bones_of(spec),
        bounds=(3, 2, 0.9),
    )


# ---------------------------------------------------------------- ORC
def build_orc():
    r = random.Random(22)
    img, px = new_tex(128, 128)

    body = box_faces(26, 26, 18, 0, 0)
    head = box_faces(14, 13, 14, 0, 44)
    armR = box_faces(8, 30, 8, 60, 44)
    armL = box_faces(8, 30, 8, 94, 44)
    legR = box_faces(8, 24, 8, 0, 72)
    legL = box_faces(8, 24, 8, 32, 72)
    padR = box_faces(9, 5, 9, 64, 86)
    padL = box_faces(9, 5, 9, 64, 100)
    jaw = box_faces(10, 4, 4, 0, 106)
    tuskR = box_faces(2, 5, 2, 28, 106)
    tuskL = box_faces(2, 5, 2, 36, 106)
    hornR = box_faces(2, 5, 2, 44, 106)
    hornL = box_faces(2, 5, 2, 52, 106)
    spike = box_faces(2, 4, 2, 60, 106)

    paint_box(px, body, SKIN_G, r)
    paint_box(px, head, SKIN_G, r)
    paint_box(px, armR, SKIN_G, r)
    paint_box(px, armL, SKIN_G, r)
    paint_box(px, legR, shade(SKIN_G_DK, 1.1), r)
    paint_box(px, legL, shade(SKIN_G_DK, 1.1), r)
    paint_box(px, jaw, shade(SKIN_G, 0.9), r)
    paint_box(px, tuskR, TUSK, r, noise=6)
    paint_box(px, tuskL, TUSK, r, noise=6)
    paint_box(px, hornR, shade(TUSK, 0.82), r, noise=6)
    paint_box(px, hornL, shade(TUSK, 0.82), r, noise=6)
    paint_box(px, padR, METAL, r, noise=8)
    paint_box(px, padL, METAL, r, noise=8)
    paint_box(px, spike, SPIKE, r, noise=6)

    # rosto: olhos vermelhos fundos, cicatriz, nariz chato
    fx, fy = 14, 58
    fill(px, (fx + 2, fy + 1, 3, 1), shade(SKIN_G_DK, 0.5))
    fill(px, (fx + 9, fy + 1, 3, 1), shade(SKIN_G_DK, 0.5))
    for ex in (3, 9):
        fill(px, (fx + ex, fy + 2, 2, 2), EYE_R)
        dot(px, fx + ex, fy + 2, EYE_R_GLOW)
        dot(px, fx + ex + 1, fy + 3, (70, 12, 8))
    fill(px, (fx + 6, fy + 4, 2, 2), shade(SKIN_G, 0.72))
    fill(px, (fx + 5, fy + 7, 4, 1), shade(SKIN_G_DK, 0.7))
    dot(px, fx + 12, fy + 0, BLOOD)
    dot(px, fx + 12, fy + 1, BLOOD)
    dot(px, fx + 12, fy + 2, BLOOD)
    fill(px, (fx, fy + 5, 1, 3), shade(SKIN_G_DK, 0.75))

    # mandibula: boca cheia de dentes
    jx, jy = 4, 110
    fill(px, (jx, jy, 10, 2), (40, 28, 18))
    for x in range(0, 10, 2):
        dot(px, jx + x, jy, TUSK)
    for x in range(1, 10, 2):
        dot(px, jx + x, jy + 1, TUSK)

    # corpo: pectorais, barriga clara, cinto de ouro e saia vermelha
    bx, by, bw, bh = body["front"]
    fill(px, (bx + 1, by + 3, 10, 1), shade(SKIN_G, 0.78))
    fill(px, (bx + 15, by + 3, 10, 1), shade(SKIN_G, 0.78))
    fill(px, (bx + 12, by + 2, 2, 8), shade(SKIN_G, 1.06))
    fill(px, (bx + 3, by + 12, 20, 8), shade(SKIN_G, 1.08))
    fill(px, (bx, by + 20, 26, 2), GOLD)
    dot(px, bx + 12, by + 20, shade(GOLD, 1.25))
    dot(px, bx + 13, by + 20, shade(GOLD, 1.25))
    fill(px, (bx, by + 22, 26, 4), RED_CLOTH)
    fill(px, (bx, by + 22, 26, 1), RED_CLOTH_DK)
    for i in range(0, 26, 4):
        dot(px, bx + i, by + 25, RED_CLOTH_DK)
    fill(px, body["top"], SKIN_G_DK)
    for _ in range(6):
        i, j = r.randrange(26), r.randrange(18)
        dot(px, body["top"][0] + i, body["top"][1] + j, MOSS)

    # ombreiras: borda clara e rebites
    for pad in (padR, padL):
        ppx, ppy, pw, ph = pad["top"]
        fill(px, (ppx, ppy, pw, ph), METAL_LT)
        for i in (1, pw - 2):
            for j in (1, ph - 2):
                dot(px, ppx + i, ppy + j, METAL_HI)
        ffx, ffy, fw2, fh2 = pad["front"]
        fill(px, (ffx, ffy + fh2 - 1, fw2, 1), METAL_DK)

    # bracos: punho com nos dos dedos, pulseira de metal, sangue
    for arm in (armR, armL):
        ax, ay, aw, ah = arm["front"]
        fill(px, (ax, ay + ah - 4, aw, 4), shade(SKIN_G, 0.95))
        for i in range(0, aw, 2):
            dot(px, ax + i, ay + ah - 1, TUSK)
        fill(px, (ax, ay + 8, aw, 2), METAL_DK)
        fill(px, (ax, ay + 9, aw, 1), METAL)
        dot(px, ax + 2, ay + 5, BLOOD)
        dot(px, ax + 5, ay + 12, BLOOD)

    # pernas: pe sujo com unhas
    for leg in (legR, legL):
        lx, ly, lw, lh = leg["front"]
        fill(px, (lx, ly + lh - 2, lw, 2), shade(SKIN_G_DK, 0.9))
        for i in (0, lw - 1):
            dot(px, lx + i, ly + lh - 1, TUSK)

    save(img, "textures", "entity", "orc.png")

    spec = [
        ("body", [0, 24, 0], None, [((-13, 24, -9), (26, 26, 18), (0, 0))]),
        (
            "head",
            [0, 52, -3],
            "body",
            [
                ((-7, 50, -17), (14, 13, 14), (0, 44)),
                ((-5, 50, -21), (10, 4, 4), (0, 106)),
                ((-5, 52, -22), (2, 5, 2), (28, 106)),
                ((3, 52, -22), (2, 5, 2), (36, 106)),
                ((-6, 63, -14), (2, 5, 2), (44, 106)),
                ((4, 63, -14), (2, 5, 2), (52, 106)),
            ],
        ),
        (
            "armR",
            [-18, 46, 0],
            "body",
            [
                ((-22, 16, -4), (8, 30, 8), (60, 44)),
                ((-22, 50, -4), (9, 5, 9), (64, 86)),
                ((-20, 55, -2), (2, 4, 2), (60, 106)),
            ],
        ),
        (
            "armL",
            [18, 46, 0],
            "body",
            [
                ((14, 16, -4), (8, 30, 8), (94, 44)),
                ((13, 50, -4), (9, 5, 9), (64, 100)),
                ((18, 55, -2), (2, 4, 2), (60, 106)),
            ],
        ),
        ("legR", [-9, 24, 0], "body", [((-13, 0, -4), (8, 24, 8), (0, 72))]),
        ("legL", [9, 24, 0], "body", [((5, 0, -4), (8, 24, 8), (32, 72))]),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "orc.geo.json"),
        "geometry.rpg.orc",
        128,
        128,
        bones_of(spec),
        bounds=(6, 5.5, 2.8),
    )


# ---------------------------------------------------------------- SLIME
def build_slime():
    gel = hexc("4fc23a")
    gel_light = hexc("8ce86a")
    core = hexc("2e7d22")
    dark = hexc("359126")
    r = random.Random(33)
    img, px = new_tex(64, 64)

    top = box_faces(8, 3, 8, 0, 22)
    body = box_faces(14, 8, 14, 0, 0)
    bottom = box_faces(8, 3, 8, 0, 33)

    def gel_face(rect, f):
        x, y, w, h = rect
        for i in range(w):
            for j in range(h):
                d = r.randint(-8, 8)
                c = tuple(max(0, min(255, v + d)) for v in gel)
                edge = i == 0 or j == 0 or i == w - 1 or j == h - 1
                if edge:
                    c = shade(dark, f * 1.02)
                else:
                    c = shade(c, f)
                px[x + i, y + j] = c + (255,)

    for name, rect in body.items():
        gel_face(rect, FACE_SHADE[name])
    for box in (top, bottom):
        for name, rect in box.items():
            gel_face(rect, FACE_SHADE[name] * 0.98)

    # brilho translucido: centro mais claro em todas as faces do nucleo
    for name in ("front", "back", "left", "right", "top"):
        x, y, w, h = body[name]
        for i in range(2, w - 2):
            for j in range(2, h - 2):
                if r.random() < 0.35:
                    px[x + i, y + j] = shade(gel_light, FACE_SHADE[name]) + (255,)
    # bolhas
    for _ in range(14):
        x, y, w, h = body[r.choice(["front", "left", "right", "back"])]
        i, j = r.randrange(2, w - 3), r.randrange(2, h - 3)
        px[x + i, y + j] = shade(gel_light, 1.1) + (255,)
        px[x + i + 1, y + j] = shade(core, 1.05) + (255,)

    # nucleo interno nas laterais
    for name in ("right", "left", "back"):
        x, y, w, h = body[name]
        cx, cy = x + w // 2 - 2, y + h // 2 - 2
        for i in range(4):
            for j in range(4):
                if i in (0, 3) and j in (0, 3):
                    continue
                px[cx + i, cy + j] = shade(core, FACE_SHADE[name]) + (255,)

    # carinho: olhos grandes e boquinha
    fx, fy = 14, 14
    for ex in (3, 9):
        fill(px, (fx + ex, fy + 2, 2, 3), (16, 40, 14))
        dot(px, fx + ex, fy + 2, (235, 255, 235))
    fill(px, (fx + 6, fy + 5, 2, 1), (16, 40, 14))

    save(img, "textures", "entity", "slime.png")

    spec = [
        (
            "body",
            [0, 0, 0],
            None,
            [
                ((-4, 0, -4), (8, 3, 8), (0, 33)),
                ((-7, 3, -7), (14, 8, 14), (0, 0)),
                ((-4, 11, -4), (8, 3, 8), (0, 22)),
            ],
        )
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "slime.geo.json"),
        "geometry.rpg.slime",
        64,
        64,
        bones_of(spec),
        bounds=(2, 1.5, 0.8),
    )


# ---------------------------------------------------------------- DIRE WOLF
def build_wolf():
    r = random.Random(44)
    img, px = new_tex(128, 128)

    body = box_faces(14, 12, 28, 0, 0)
    chest = box_faces(12, 10, 8, 0, 40)
    head = box_faces(12, 12, 12, 42, 40)
    jaw = box_faces(8, 4, 6, 90, 40)
    earR = box_faces(2, 3, 1, 118, 40)
    earL = box_faces(2, 3, 1, 118, 44)
    spike = box_faces(3, 3, 3, 90, 50)
    legFR = box_faces(5, 14, 5, 0, 58)
    legFL = box_faces(5, 14, 5, 20, 58)
    legBR = box_faces(5, 14, 5, 40, 58)
    legBL = box_faces(5, 14, 5, 60, 58)
    tail = box_faces(3, 3, 14, 80, 58)

    paint_box(px, body, FUR, r)
    paint_box(px, chest, mix(FUR, FUR_LT, 0.3), r)
    paint_box(px, head, FUR, r)
    paint_box(px, jaw, mix(FUR, FUR_LT, 0.2), r)
    paint_box(px, earR, FUR_DK, r, noise=8)
    paint_box(px, earL, FUR_DK, r, noise=8)
    paint_box(px, spike, SPIKE, r, noise=6)
    for leg in (legFR, legFL, legBR, legBL):
        paint_box(px, leg, FUR, r)
    paint_box(px, tail, FUR, r)

    # ponta vermelha nos espinhos
    spx, spy, spw, sph = spike["top"]
    for i in range(spw):
        for j in range(sph):
            if (i + j) % 2 == 0:
                dot(px, spx + i, spy + j, EYE_R)

    # dorso escuro, barriga clara, juba no peito
    tx, ty, tw_, td = body["top"]
    fill(px, (tx + 2, ty + 2, tw_ - 4, td - 4), FUR_DK)
    fill(px, body["bottom"], FUR_LT)
    cx, cy, cw, ch = chest["front"]
    for j in range(ch):
        for i in range(cw):
            if (i + j) % 3 == 0 and 1 <= i < cw - 1:
                dot(px, cx + i, cy + j, FUR_DK)
    fill(px, chest["bottom"], FUR_LT)

    # rosto: olhos vermelhos, testa escura, cicatrizes
    fx, fy = 54, 52
    for ex in (2, 8):
        fill(px, (fx + ex, fy + 4, 2, 2), EYE_R)
        dot(px, fx + ex, fy + 4, EYE_R_GLOW)
        dot(px, fx + ex + 1, fy + 5, (90, 10, 8))
    fill(px, (fx + 1, fy + 1, 10, 2), FUR_DK)
    fill(px, (fx + 5, fy + 6, 2, 3), mix(FUR, FUR_LT, 0.4))
    dot(px, fx + 10, fy + 2, BLOOD)
    dot(px, fx + 11, fy + 3, BLOOD)
    for _ in range(8):
        i, j = r.randrange(12), r.randrange(12)
        if not (1 <= i <= 10 and 3 <= j <= 7):
            dot(px, fx + i, fy + j, FUR_DK if r.random() < 0.5 else FUR_LT)

    # mandibula: boca escura e presas
    jx, jy = 96, 46
    fill(px, (jx, jy, 8, 2), (18, 18, 20))
    for i in (0, 3, 7):
        dot(px, jx + i, jy, TUSK)
    fill(px, (jx, jy + 2, 1, 2), TUSK)
    fill(px, (jx + 7, jy + 2, 1, 2), TUSK)

    # patas: garras brancas
    for leg in (legFR, legFL, legBR, legBL):
        lx, ly, lw, lh = leg["front"]
        fill(px, (lx, ly + lh - 2, lw, 2), shade(FUR_DK, 0.85))
        for i in (0, 2, 4):
            if i < lw:
                dot(px, lx + i, ly + lh - 1, TUSK)

    # cauda com ponta escura
    tx2, ty2, tw2, td2 = tail["top"]
    fill(px, (tx2, ty2 + td2 - 6, tw2, 6), FUR_DK)

    save(img, "textures", "entity", "dire_wolf.png")

    spec = [
        (
            "body",
            [0, 18, 0],
            None,
            [
                ((-7, 14, -14), (14, 12, 28), (0, 0)),
                ((-6, 16, -20), (12, 10, 8), (0, 40)),
                ((-1.5, 26, -8), (3, 3, 3), (90, 50)),
                ((-1.5, 26, -1), (3, 3, 3), (90, 50)),
                ((-1.5, 26, 6), (3, 3, 3), (90, 50)),
                ((-6, 24, -13), (3, 3, 3), (90, 50)),
                ((3, 24, -13), (3, 3, 3), (90, 50)),
            ],
        ),
        (
            "head",
            [0, 26, -20],
            "body",
            [
                ((-6, 20, -32), (12, 12, 12), (42, 40)),
                ((-4, 20, -38), (8, 4, 6), (90, 40)),
                ((-4, 32, -30), (2, 3, 1), (118, 40)),
                ((2, 32, -30), (2, 3, 1), (118, 44)),
            ],
        ),
        ("legFR", [-3.5, 14, -11], "body", [((-6, 0, -13), (5, 14, 5), (0, 58))]),
        ("legFL", [3.5, 14, -11], "body", [((1, 0, -13), (5, 14, 5), (20, 58))]),
        ("legBR", [-3.5, 14, 11], "body", [((-6, 0, 8), (5, 14, 5), (40, 58))]),
        ("legBL", [3.5, 14, 11], "body", [((1, 0, 8), (5, 14, 5), (60, 58))]),
        ("tail", [0, 24, 14], "body", [((-1.5, 22, 14), (3, 3, 14), (80, 58))]),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "dire_wolf.geo.json"),
        "geometry.rpg.dire_wolf",
        128,
        128,
        bones_of(spec),
        bounds=(5, 3, 2.8),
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
    # lamina longa diagonal (aço escuro com clarão)
    for t in range(16):
        dot(px, 9 + t, 22 - t, METAL)
        dot(px, 10 + t, 22 - t, METAL)
        dot(px, 11 + t, 22 - t, METAL_DK)
        if t > 1:
            dot(px, 9 + t, 21 - t, METAL_HI)
    for t in (3, 4, 9, 10, 13):
        dot(px, 10 + t, 22 - t, BLOOD)
    dot(px, 12, 20, BLOOD)
    dot(px, 18, 14, BLOOD)
    # ponta
    dot(px, 25, 7, METAL_HI)
    dot(px, 26, 6, METAL)
    # guarda transversal
    for gx, gy in ((5, 20), (6, 19), (7, 18), (6, 21), (7, 20), (8, 19), (9, 18), (8, 21), (9, 20)):
        dot(px, gx, gy, METAL_DK)
    dot(px, 7, 18, METAL)
    # cabo com gema no pomo
    for t in range(4):
        dot(px, 4 + t, 23 + t, WOOD)
        dot(px, 5 + t, 23 + t, WOOD_DK)
    dot(px, 3, 26, GEM)
    dot(px, 4, 27, GEM)
    dot(px, 3, 27, GEM_LT)
    return outline(img)


def icon_axe():
    img, px = icon_canvas()
    # cabo diagonal
    for t in range(16):
        dot(px, 8 + t, 27 - t, WOOD)
        dot(px, 9 + t, 27 - t, WOOD_DK)
    # cabeca dupla: duas lulas opostas
    left_head = [
        (3, 9), (4, 8), (5, 8), (3, 10), (4, 10), (5, 9), (6, 9), (4, 11),
        (5, 11), (6, 10), (7, 10), (5, 12), (6, 12), (7, 11), (8, 11), (6, 13),
        (7, 13), (8, 12), (9, 12),
    ]
    right_head = [
        (17, 3), (18, 3), (19, 3), (16, 4), (17, 4), (18, 4), (19, 4), (20, 4),
        (16, 5), (17, 5), (18, 5), (19, 5), (20, 5), (21, 5), (16, 6), (17, 6),
        (18, 6), (19, 6), (20, 6), (21, 6), (17, 7), (18, 7), (19, 7), (20, 7),
        (18, 8), (19, 8), (20, 8), (19, 9),
    ]
    for x, y in left_head + right_head:
        c = METAL if (x + y) % 3 else METAL_LT
        dot(px, x, y, c)
    # bordas de corte claras
    dot(px, 3, 9, METAL_HI)
    dot(px, 4, 10, METAL_HI)
    dot(px, 5, 11, METAL_HI)
    dot(px, 21, 5, METAL_HI)
    dot(px, 20, 6, METAL_HI)
    dot(px, 19, 7, METAL_HI)
    # sangue
    dot(px, 19, 5, BLOOD)
    dot(px, 18, 7, BLOOD)
    dot(px, 5, 10, BLOOD)
    return outline(img)


def icon_dagger():
    img, px = icon_canvas()
    # lamina curta e fina
    for t in range(10):
        dot(px, 13 + t, 18 - t, METAL)
        dot(px, 14 + t, 18 - t, METAL_DK)
    for t in (2, 6):
        dot(px, 14 + t, 18 - t, BLOOD)
    dot(px, 15, 17, BLOOD)
    dot(px, 19, 13, METAL_HI)
    dot(px, 22, 10, METAL_HI)
    dot(px, 23, 9, METAL)
    # guarda
    for gx, gy in ((10, 19), (11, 18), (11, 20), (12, 19), (12, 21), (13, 20)):
        dot(px, gx, gy, METAL_DK)
    # cabo escuro com gota de veneno
    for t in range(4):
        dot(px, 9 + t, 22 + t, hexc("3d2b4f"))
        dot(px, 10 + t, 22 + t, hexc("2a1d38"))
    dot(px, 8, 26, POISON)
    dot(px, 8, 27, hexc("3f8f28"))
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
