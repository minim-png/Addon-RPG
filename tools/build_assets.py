#!/usr/bin/env python3
"""Gera todas as texturas pixel art, geometrias 3D e icones do Addon RPG.

Estilo: RPG medieval sombrio (ver referencias/ANOTACOES.md).
Uso:  python3 tools/build_assets.py
"""
import itertools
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
        bone = {"name": b["name"], "pivot": list(b["pivot"])}
        if binding:
            bone["binding"] = binding
        if b.get("parent"):
            bone["parent"] = b["parent"]
        bone["cubes"] = [
            {"origin": list(c[0]), "size": list(c[1]), "uv": list(c[2])}
            for c in b["cubes"]
        ]
        bone_list.append(bone)
    resolve_intersections(bone_list)
    _coplanar_push(bone_list)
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


def _cube_extent(c, axis):
    return c["origin"][axis], c["origin"][axis] + c["size"][axis]


def _cube_overlap(a, b):
    ov = []
    for i in range(3):
        alo, ahi = _cube_extent(a, i)
        blo, bhi = _cube_extent(b, i)
        ov.append(min(ahi, bhi) - max(alo, blo))
    return ov


EMBED = 0.1


def _fix_cube(c, anchor, axis):
    lo, hi = _cube_extent(c, axis)
    alo, ahi = _cube_extent(anchor, axis)
    size = hi - lo
    if lo < alo and hi > ahi:
        if alo - lo >= hi - ahi:
            c["size"][axis] = alo - lo + EMBED
        else:
            c["origin"][axis] = ahi - EMBED
            c["size"][axis] = hi - ahi + EMBED
    elif lo < alo:
        keep = alo - lo
        if keep > 0.01:
            c["size"][axis] = keep + EMBED
        else:
            c["origin"][axis] = alo - size
    elif hi > ahi:
        keep = hi - ahi
        if keep > 0.01:
            c["origin"][axis] = ahi - EMBED
            c["size"][axis] = keep + EMBED
        else:
            c["origin"][axis] = ahi
            c["size"][axis] = size
    elif (lo + hi) / 2 < (alo + ahi) / 2:
        c["origin"][axis] = alo - size - EMBED
    else:
        c["origin"][axis] = ahi + EMBED


def _shift_bone(bone, anchor, axis):
    los, his = zip(*[_cube_extent(c, axis) for c in bone["cubes"]])
    lo, hi = min(los), max(his)
    alo, ahi = _cube_extent(anchor, axis)
    if (lo + hi) / 2 >= (alo + ahi) / 2:
        shift = ahi - lo
    else:
        shift = alo - hi
    bone["pivot"][axis] += shift
    for c in bone["cubes"]:
        c["origin"][axis] += shift


def _resolve_pair(c1, i1, c2, i2):
    ov = _cube_overlap(c1, c2)
    if min(ov) <= 0.001:
        return False
    axis = ov.index(min(ov))
    if i2 > 0 and i1 > 0:
        _fix_cube(c2, c1, axis)
    elif i2 > 0:
        _fix_cube(c2, c1, axis)
    elif i1 > 0:
        _fix_cube(c1, c2, axis)
    else:
        _shift_bone_partial(c2, c1, axis)
    return True


def _shift_bone_partial(anchor, mover, axis):
    lo, hi = _cube_extent(mover, axis)
    alo, ahi = _cube_extent(anchor, axis)
    if (lo + hi) / 2 < (alo + ahi) / 2:
        mover["origin"][axis] = alo - (hi - lo)
    else:
        mover["origin"][axis] = ahi


def _push_pair(a, b, ax, fa, aside, fb, bside, push=0.05):
    oth = [k for k in range(3) if k != ax]
    ox = min(a["origin"][oth[0]] + a["size"][oth[0]], b["origin"][oth[0]] + b["size"][oth[0]]) - max(
        a["origin"][oth[0]], b["origin"][oth[0]]
    )
    oy = min(a["origin"][oth[1]] + a["size"][oth[1]], b["origin"][oth[1]] + b["size"][oth[1]]) - max(
        a["origin"][oth[1]], b["origin"][oth[1]]
    )
    if ox <= 0.3 or oy <= 0.3:
        return False
    area_a = a["size"][oth[0]] * a["size"][oth[1]]
    area_b = b["size"][oth[0]] * b["size"][oth[1]]
    small, big, small_side = (a, b, aside) if area_a <= area_b else (b, a, bside)
    if small is big:
        return False
    if aside != bside:
        if small_side == 0:
            small["origin"][ax] -= push
            small["size"][ax] += push
        else:
            small["size"][ax] += push
    else:
        if small_side == 0:
            small["origin"][ax] += push
        small["size"][ax] -= push
    if small["size"][ax] <= 0.2:
        return False
    return True


def _coplanar_push(bones):
    for _ in range(20):
        moved = False
        done = set()

        def key(*idx):
            return tuple(idx)

        for bone in bones:
            cubes = bone["cubes"]
            for i1, i2 in itertools.combinations(range(len(cubes)), 2):
                for ax in range(3):
                    if key("s", id(cubes[i1]), id(cubes[i2]), ax) in done:
                        continue
                    alo, ahi = _cube_extent(cubes[i1], ax)
                    blo, bhi = _cube_extent(cubes[i2], ax)
                    hit = False
                    for fa, aside in ((alo, 0), (ahi, 1)):
                        for fb, bside in ((blo, 0), (bhi, 1)):
                            if abs(fa - fb) < 0.02:
                                if _push_pair(cubes[i1], cubes[i2], ax, fa, aside, fb, bside):
                                    hit = True
                    if hit:
                        done.add(key("s", id(cubes[i1]), id(cubes[i2]), ax))
                        moved = True
        for b1, b2 in itertools.combinations(bones, 2):
            for c1 in b1["cubes"]:
                for c2 in b2["cubes"]:
                    for ax in range(3):
                        if key("x", id(c1), id(c2), ax) in done:
                            continue
                        alo, ahi = _cube_extent(c1, ax)
                        blo, bhi = _cube_extent(c2, ax)
                        hit = False
                        for fa, aside in ((alo, 0), (ahi, 1)):
                            for fb, bside in ((blo, 0), (bhi, 1)):
                                if abs(fa - fb) < 0.02:
                                    if _push_pair(c1, c2, ax, fa, aside, fb, bside):
                                        hit = True
                        if hit:
                            done.add(key("x", id(c1), id(c2), ax))
                            moved = True
        if not moved:
            break


def resolve_intersections(bones):
    for _ in range(10):
        fixed = False
        for bone in bones:
            cubes = bone["cubes"]
            for (i1, i2) in itertools.combinations(range(len(cubes)), 2):
                if _resolve_pair(cubes[i1], i1, cubes[i2], i2):
                    fixed = True
        for b1, b2 in itertools.combinations(bones, 2):
            for i1, c1 in enumerate(b1["cubes"]):
                for i2, c2 in enumerate(b2["cubes"]):
                    ov = _cube_overlap(c1, c2)
                    if min(ov) <= 0.001:
                        continue
                    axis = ov.index(min(ov))
                    if i2 > 0:
                        _fix_cube(c2, c1, axis)
                    elif i1 > 0:
                        _fix_cube(c1, c2, axis)
                    else:
                        _shift_bone(b2, c1, axis)
                    fixed = True
        if not fixed:
            break
    return bones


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
    for ex, gx, dx_ in ((2, 0, 1), (5, 1, 0)):
        fill(px, (fx + ex, fy + 3, 2, 2), EYE_Y)
        dot(px, fx + ex + gx, fy + 3, EYE_Y_GLOW)
        dot(px, fx + ex + dx_, fy + 4, (24, 26, 16))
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

    # costas: espinha marcada e cabelo punk na nuca
    hx, hy, _, _ = head["back"]
    fill(px, (hx + 2, hy + 1, 4, 3), shade(SKIN_G_DK, 0.8))
    for i in (2, 5):
        fill(px, (hx + i, hy, 1, 2), shade(SKIN_G_DK, 0.6))
    bxx, byy, _, _ = body["back"]
    fill(px, (bxx + 2, byy + 1, 2, 6), shade(SKIN_G, 0.82))
    fill(px, (bxx + 3, byy + 2, 1, 5), shade(SKIN_G_DK, 0.9))
    fill(px, (bxx, byy + 5, 6, 3), CLOTH)
    fill(px, (bxx, byy + 5, 6, 1), shade(CLOTH, 0.7))
    for i in (1, 4):
        dot(px, bxx + i, byy + 7, shade(CLOTH, 0.55))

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
                ((-8, 16, -4), (4, 5, 2), (0, 16)),
                ((4, 16, -4), (4, 5, 2), (12, 16)),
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

    chest = box_faces(20, 18, 14, 0, 0)
    belly = box_faces(14, 6, 8, 68, 0)
    spike = box_faces(3, 4, 3, 112, 0)
    nose = box_faces(3, 2, 2, 112, 8)
    ear = box_faces(2, 3, 1, 112, 14)
    hornTip = box_faces(1, 3, 1, 112, 20)
    tooth = box_faces(1, 2, 1, 112, 26)
    tusk = box_faces(2, 4, 2, 112, 32)
    pelvis = box_faces(18, 8, 12, 0, 34)
    armor = box_faces(16, 12, 2, 60, 34)
    finger = box_faces(2, 3, 2, 96, 34)
    toe = box_faces(2, 2, 2, 104, 34)
    brow = box_faces(10, 2, 2, 96, 40)
    hornBase = box_faces(2, 3, 2, 96, 46)
    shTop = box_faces(7, 2, 7, 96, 52)
    belt = box_faces(18, 2, 13, 0, 54)
    skirtF = box_faces(12, 8, 2, 62, 54)
    skirtB = box_faces(12, 8, 2, 84, 64)
    skull = box_faces(12, 12, 12, 0, 70)
    jaw = box_faces(9, 4, 9, 48, 70)
    upperArm = box_faces(6, 6, 6, 48, 83)
    wrist = box_faces(6, 2, 6, 72, 83)
    forearm = box_faces(5, 9, 5, 72, 91)
    fist = box_faces(6, 6, 6, 96, 91)
    shPlate = box_faces(9, 4, 9, 0, 94)
    shin = box_faces(6, 9, 6, 0, 107)
    thigh = box_faces(7, 10, 7, 24, 107)
    foot = box_faces(7, 3, 8, 52, 107)

    SKIN = SKIN_G
    SKIN_DK = SKIN_G_DK
    SKIN_LT = hexc("6e9a44")
    GUT = hexc("7d9a4e")
    BONE = hexc("d8cba6")

    paint_box(px, chest, SKIN, r)
    paint_box(px, belly, mix(SKIN, GUT, 0.55), r)
    paint_box(px, pelvis, SKIN_DK, r)
    paint_box(px, belt, GOLD, r, noise=10)
    paint_box(px, skirtF, RED_CLOTH, r, noise=10)
    paint_box(px, skirtB, RED_CLOTH, r, noise=10)
    paint_box(px, armor, METAL, r, noise=9)
    paint_box(px, spike, SPIKE, r, noise=6)
    paint_box(px, skull, SKIN, r)
    paint_box(px, brow, shade(SKIN_DK, 0.6), r, noise=6)
    paint_box(px, nose, shade(SKIN, 0.72), r, noise=6)
    paint_box(px, jaw, shade(SKIN, 0.92), r)
    paint_box(px, tooth, TUSK, r, noise=5)
    paint_box(px, tusk, TUSK, r, noise=5)
    paint_box(px, hornBase, shade(BONE, 0.75), r, noise=5)
    paint_box(px, hornTip, shade(BONE, 0.95), r, noise=5)
    paint_box(px, ear, SKIN_DK, r, noise=6)
    paint_box(px, shPlate, METAL, r, noise=8)
    paint_box(px, shTop, METAL_LT, r, noise=8)
    paint_box(px, upperArm, SKIN, r)
    paint_box(px, wrist, METAL_DK, r, noise=7)
    paint_box(px, forearm, shade(SKIN, 0.96), r)
    paint_box(px, fist, shade(SKIN, 0.88), r)
    paint_box(px, finger, shade(SKIN, 0.82), r, noise=6)
    paint_box(px, shin, SKIN_DK, r)
    paint_box(px, thigh, shade(SKIN_DK, 1.08), r)
    paint_box(px, foot, shade(SKIN_DK, 0.9), r)
    paint_box(px, toe, TUSK, r, noise=5)

    # ----- torso: peitorais, cicatriz, musgo no dorso
    x, y, w, h = chest["front"]
    fill(px, (x + 9, y + 2, 2, 8), shade(SKIN, 0.82))
    fill(px, (x + 2, y + 3, 6, 1), shade(SKIN, 0.82))
    fill(px, (x + 12, y + 3, 6, 1), shade(SKIN, 0.82))
    fill(px, (x + 3, y + 11, 14, 7), mix(SKIN, GUT, 0.65))
    fill(px, (x + 4, y + 12, 1, 5), shade(SKIN, 0.85))
    fill(px, (x + 15, y + 12, 1, 5), shade(SKIN, 0.85))
    fill(px, (x, y + 18, 20, 2), shade(SKIN_DK, 0.9))
    fill(px, (x + 5, y + 5, 3, 1), BLOOD)
    fill(px, (x + 7, y + 6, 1, 2), BLOOD)
    x, y, w, h = chest["top"]
    for _ in range(10):
        dot(px, x + r.randrange(w), y + r.randrange(h), MOSS)
    x, y, w, h = chest["back"]
    fill(px, (x + 2, y + 2, 16, 10), shade(SKIN_DK, 1.02))
    for _ in range(8):
        dot(px, x + 2 + r.randrange(16), y + 2 + r.randrange(10), MOSS)

    # ----- barriga: umbigo
    x, y, w, h = belly["front"]
    dot(px, x + 6, y + 5, shade(SKIN_DK, 0.8))
    dot(px, x + 7, y + 5, shade(SKIN_DK, 0.8))

    # ----- cinto: fivela
    x, y, w, h = belt["front"]
    fill(px, (x, y, w, h), GOLD)
    fill(px, (x + 7, y, 4, 3), METAL_HI)
    dot(px, x + 8, y + 1, GEM)

    # ----- saia esfarrapada (base transparente irregular)
    for skirt in (skirtF, skirtB):
        x, y, w, h = skirt["front"]
        fill(px, (x, y + h - 1, w, 1), RED_CLOTH_DK)
        for i in range(0, w, 2):
            px[x + i, y + h - 1] = (0, 0, 0, 0)
        fill(px, (x, y, w, 1), RED_CLOTH_DK)

    # ----- peitoral de metal: rebites, brasao, sangue
    x, y, w, h = armor["front"]
    for i, j in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        dot(px, x + i, y + j, METAL_HI)
    fill(px, (x + 2, y + 1, w - 4, 1), METAL_LT)
    fill(px, (x + 2, y + h - 2, w - 4, 1), METAL_DK)
    fill(px, (x + 6, y + 3, 4, 6), METAL_DK)
    fill(px, (x + 7, y + 4, 2, 4), GEM)
    dot(px, x + 7, y + 4, GEM_LT)
    dot(px, x + 12, y + 8, BLOOD)
    dot(px, x + 13, y + 9, BLOOD)

    # ----- espinhos com ponta vermelha
    x, y, w, h = spike["top"]
    for i in range(w):
        for j in range(h):
            if (i + j) % 2 == 0:
                dot(px, x + i, y + j, EYE_R)

    # ----- rosto
    x, y, w, h = skull["front"]
    for j in range(4, 12, 3):
        fill(px, (x + 1, y + j, 10, 1), shade(SKIN, 0.94))
    fill(px, (x + 2, y + 3, 3, 1), shade(SKIN_DK, 0.5))
    fill(px, (x + 7, y + 3, 3, 1), shade(SKIN_DK, 0.5))
    for ex, gx, dx_ in ((3, 0, 1), (8, 1, 0)):
        fill(px, (x + ex, y + 4, 2, 2), EYE_R)
        dot(px, x + ex + gx, y + 4, EYE_R_GLOW)
        dot(px, x + ex + dx_, y + 5, (70, 12, 8))
    fill(px, (x + 5, y + 6, 2, 3), shade(SKIN, 0.75))
    fill(px, (x + 1, y + 7, 2, 4), shade(SKIN_DK, 0.85))
    fill(px, (x + 9, y + 7, 2, 1), BLOOD)
    fill(px, (x + 10, y + 8, 1, 2), BLOOD)
    x, y, w, h = skull["top"]
    fill(px, (x + 4, y, 4, 12), shade(SKIN_DK, 0.95))
    for _ in range(6):
        dot(px, x + r.randrange(w), y + r.randrange(h), MOSS)
    x, y, w, h = jaw["front"]
    fill(px, (x, y, 9, 2), (40, 28, 18))
    for i in range(0, 9, 2):
        dot(px, x + i, y, TUSK)
    fill(px, (x, y + 2, 9, 2), shade(SKIN, 0.85))
    # presas com ponta clara
    x, y, w, h = tusk["top"]
    for i in range(w):
        dot(px, x + i, y, METAL_HI)
    # orelhas: interior claro
    x, y, w, h = ear["front"]
    dot(px, x, y, SKIN_LT)

    # ----- ombreiras: borda viva e rebites
    x, y, w, h = shPlate["top"]
    fill(px, (x, y, w, h), METAL_LT)
    for i, j in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        dot(px, x + i, y + j, METAL_HI)
    x, y, w, h = shPlate["front"]
    fill(px, (x, y + h - 1, w, 1), METAL_DK)
    dot(px, x + 2, y + 2, BLOOD)

    # ----- bracos: sangue, punhos, garras
    x, y, w, h = upperArm["front"]
    fill(px, (x + 1, y + 4, 2, 3), BLOOD)
    x, y, w, h = forearm["front"]
    fill(px, (x + 2, y + 2, 1, 4), BLOOD)
    x, y, w, h = fist["front"]
    for i in range(0, 6, 2):
        fill(px, (x + i, y + 1, 1, 2), shade(SKIN, 0.78))
    x, y, w, h = finger["front"]
    dot(px, x, y + h - 1, TUSK)

    # ----- pernas: faixas de tecido
    x, y, w, h = shin["front"]
    for j in (1, 4, 7):
        fill(px, (x, y + j, w, 1), shade(CLOTH, 0.7))
    x, y, w, h = foot["top"]
    fill(px, (x, y, w, h), shade(SKIN_DK, 0.8))

    save(img, "textures", "entity", "orc.png")

    def limb(side):
        s = 1 if side == "R" else -1
        arm_x = 13 * s
        cubes = []
        if side == "R":
            cubes = [
                ((-17, 44, -4.5), (9, 4, 9), (0, 94)),
                ((-16, 48, -3.5), (7, 2, 7), (96, 52)),
                ((-16, 50, -3.5), (2, 3, 2), (112, 62)),
                ((-11, 50, -3.5), (2, 3, 2), (112, 62)),
                ((-16, 38, -3), (6, 6, 6), (48, 83)),
                ((-16, 36, -3), (6, 2, 6), (72, 83)),
                ((-15.5, 27, -2.5), (5, 9, 5), (72, 91)),
                ((-16, 21, -3), (6, 6, 6), (96, 91)),
                ((-16, 18, -3), (2, 3, 2), (96, 34)),
                ((-14, 18, -3), (2, 3, 2), (96, 34)),
                ((-12, 18, -3), (2, 3, 2), (96, 34)),
            ]
        else:
            cubes = [
                ((8, 44, -4.5), (9, 4, 9), (0, 94)),
                ((9, 48, -3.5), (7, 2, 7), (96, 52)),
                ((14, 50, -3.5), (2, 3, 2), (112, 62)),
                ((9, 50, -3.5), (2, 3, 2), (112, 62)),
                ((10, 38, -3), (6, 6, 6), (48, 83)),
                ((10, 36, -3), (6, 2, 6), (72, 83)),
                ((10.5, 27, -2.5), (5, 9, 5), (72, 91)),
                ((10, 21, -3), (6, 6, 6), (96, 91)),
                ((10, 18, -3), (2, 3, 2), (96, 34)),
                ((12, 18, -3), (2, 3, 2), (96, 34)),
                ((14, 18, -3), (2, 3, 2), (96, 34)),
            ]
        return cubes

    def leg(side):
        if side == "R":
            return [
                ((-11, 12, -3.5), (7, 10, 7), (24, 107)),
                ((-10, 3, -3), (6, 9, 6), (0, 107)),
                ((-11, 0, -6), (7, 3, 8), (52, 107)),
                ((-11, 0, -8), (2, 2, 2), (104, 34)),
                ((-8, 0, -8), (2, 2, 2), (104, 34)),
            ]
        return [
            ((4, 12, -3.5), (7, 10, 7), (24, 107)),
            ((4, 3, -3), (6, 9, 6), (0, 107)),
            ((4, 0, -6), (7, 3, 8), (52, 107)),
            ((4, 0, -8), (2, 2, 2), (104, 34)),
            ((7, 0, -8), (2, 2, 2), (104, 34)),
        ]

    spec = [
        (
            "body",
            [0, 22, 0],
            None,
            [
                ((-10, 32, -7), (20, 18, 14), (0, 0)),
                ((-7, 32, -11), (14, 6, 8), (68, 0)),
                ((-9, 22, -6), (18, 8, 12), (0, 34)),
                ((-9, 30, -6.5), (18, 2, 13), (0, 54)),
                ((-6, 22, -8), (12, 8, 2), (62, 54)),
                ((-6, 22, 6), (12, 8, 2), (84, 64)),
                ((-8, 38, -9), (16, 12, 2), (60, 34)),
                ((-1.5, 50, -4), (3, 4, 3), (112, 0)),
                ((-1.5, 50, -0.5), (3, 4, 3), (112, 0)),
                ((-1.5, 50, 3.5), (3, 4, 3), (112, 0)),
            ],
        ),
        (
            "head",
            [0, 48, -4],
            "body",
            [
                ((-6, 48, -16), (12, 12, 12), (0, 70)),
                ((-5, 56, -17), (10, 2, 2), (96, 40)),
                ((-1.5, 52, -18), (3, 2, 2), (112, 8)),
                ((-4.5, 45, -15), (9, 4, 9), (48, 70)),
                ((-2, 45, -16.5), (1, 2, 1), (112, 26)),
                ((1, 45, -16.5), (1, 2, 1), (112, 26)),
                ((-4, 47, -18), (2, 4, 2), (112, 32)),
                ((2, 47, -18), (2, 4, 2), (112, 32)),
                ((-6, 60, -15), (2, 3, 2), (96, 46)),
                ((-6.5, 63, -15.5), (1, 3, 1), (112, 20)),
                ((4, 60, -15), (2, 3, 2), (96, 46)),
                ((5.5, 63, -15.5), (1, 3, 1), (112, 20)),
                ((-8, 53, -12), (2, 3, 1), (112, 14)),
                ((6, 53, -12), (2, 3, 1), (112, 14)),
            ],
        ),
        ("armR", [-13, 48, 0], "body", limb("R")),
        ("armL", [13, 48, 0], "body", limb("L")),
        ("legR", [-7.5, 22, 0], "body", leg("R")),
        ("legL", [7.5, 22, 0], "body", leg("L")),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "orc.geo.json"),
        "geometry.rpg.orc",
        128,
        128,
        bones_of(spec),
        bounds=(6, 5, 2.8),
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

    torso = box_faces(14, 11, 26, 0, 0)
    chest = box_faces(12, 10, 8, 80, 0)
    hips = box_faces(12, 10, 8, 80, 18)
    neck = box_faces(10, 8, 4, 0, 37)
    mane = box_faces(2, 9, 8, 60, 62)
    skull = box_faces(10, 9, 10, 48, 37)
    snout = box_faces(6, 5, 5, 88, 37)
    ear = box_faces(3, 4, 1, 110, 37)
    nose = box_faces(2, 2, 2, 110, 43)
    fang = box_faces(1, 2, 1, 119, 37)
    spike = box_faces(3, 4, 3, 88, 49)
    jaw = box_faces(6, 3, 6, 100, 49)
    tailBase = box_faces(3, 3, 10, 0, 49)
    tailTip = box_faces(2, 2, 6, 26, 49)
    legUpper = box_faces(4, 7, 5, 0, 80)
    legLower = box_faces(3, 6, 4, 0, 62)
    paw = box_faces(4, 2, 5, 14, 62)
    claw = box_faces(1, 1, 1, 32, 62)
    brow = box_faces(4, 1, 1, 20, 80)
    cheek = box_faces(2, 4, 2, 32, 80)
    chestFluff = box_faces(8, 6, 2, 44, 80)
    bellyFur = box_faces(10, 1, 10, 0, 94)
    hipTuft = box_faces(2, 5, 3, 42, 94)
    elbowTuft = box_faces(2, 3, 2, 54, 94)

    paint_box(px, torso, FUR, r)
    paint_box(px, chest, mix(FUR, FUR_LT, 0.25), r)
    paint_box(px, hips, FUR, r)
    paint_box(px, neck, FUR_DK, r)
    paint_box(px, mane, FUR_DK, r, noise=8)
    paint_box(px, skull, FUR, r)
    paint_box(px, snout, shade(FUR, 0.95), r)
    paint_box(px, ear, FUR_DK, r, noise=6)
    paint_box(px, nose, (18, 18, 20), r, noise=4)
    paint_box(px, fang, TUSK, r, noise=4)
    paint_box(px, spike, SPIKE, r, noise=6)
    paint_box(px, jaw, shade(FUR, 0.9), r)
    paint_box(px, tailBase, FUR, r)
    paint_box(px, tailTip, FUR_DK, r)
    paint_box(px, legUpper, FUR, r)
    paint_box(px, legLower, FUR_DK, r)
    paint_box(px, paw, shade(FUR_DK, 0.92), r)
    paint_box(px, claw, TUSK, r, noise=4)
    paint_box(px, brow, FUR_DK, r, noise=5)
    paint_box(px, cheek, FUR, r, noise=8)
    paint_box(px, chestFluff, mix(FUR, FUR_LT, 0.4), r, noise=10)
    paint_box(px, bellyFur, FUR_LT, r, noise=8)
    paint_box(px, hipTuft, FUR, r, noise=8)
    paint_box(px, elbowTuft, FUR_DK, r, noise=6)

    # dorso escuro com faixa, barriga clara
    x, y, w, h = torso["top"]
    fill(px, (x + 3, y + 2, w - 6, h - 4), FUR_DK)
    fill(px, (x + 5, y + 2, w - 10, h - 4), shade(FUR, 0.8))
    x, y, w, h = torso["bottom"]
    fill(px, (x, y, w, h), FUR_LT)
    x, y, w, h = torso["right"]
    fill(px, (x, y + 7, w, 4), FUR_LT)
    x, y, w, h = torso["left"]
    fill(px, (x, y + 7, w, 4), FUR_LT)

    # juba: pinceladas escuras no peito
    x, y, w, h = chest["front"]
    for j in range(h):
        for i in range(0, w, 2):
            if (i + j) % 4 < 2 and 0 < i < w - 1:
                dot(px, x + i, y + j, FUR_DK)
    x, y, w, h = chest["bottom"]
    fill(px, (x, y, w, h), FUR_LT)

    # crina no dorso (entre espinhos)
    x, y, w, h = torso["back"]
    fill(px, (x + 4, y + 2, 6, 6), FUR_DK)

    # rosto
    x, y, w, h = skull["front"]
    fill(px, (x + 1, y + 2, 8, 1), FUR_DK)
    for ex, gx, dx_ in ((2, 0, 1), (6, 1, 0)):
        fill(px, (x + ex, y + 3, 2, 2), EYE_R)
        dot(px, x + ex + gx, y + 3, EYE_R_GLOW)
        dot(px, x + ex + dx_, y + 4, (90, 10, 8))
    for _ in range(6):
        i, j = r.randrange(w), r.randrange(h)
        if not (1 <= i <= 8 and 2 <= j <= 6):
            dot(px, x + i, y + j, FUR_DK if r.random() < 0.5 else FUR_LT)
    x, y, w, h = snout["top"]
    fill(px, (x + 2, y, 2, h), shade(FUR, 0.8))
    x, y, w, h = jaw["front"]
    fill(px, (x, y, 6, 2), (18, 18, 20))
    for i in (0, 3, 5):
        dot(px, x + i, y, TUSK)
    # orelha: interior claro
    x, y, w, h = ear["front"]
    dot(px, x + 1, y + 1, FUR_LT)
    # ponta vermelha nos espinhos
    x, y, w, h = spike["top"]
    for i in range(w):
        for j in range(h):
            if (i + j) % 2 == 0:
                dot(px, x + i, y + j, EYE_R)
    # cauda: ponta escura
    x, y, w, h = tailTip["back"]
    fill(px, (x, y, w, h), (18, 20, 24))
    # juba do peito: pontas claras
    x, y, w, h = chestFluff["front"]
    for i in range(0, w, 2):
        dot(px, x + i, y, FUR_LT)
    # barriga: pelo claro com sombra no centro
    x, y, w, h = bellyFur["bottom"]
    fill(px, (x + 2, y, w - 4, h), shade(FUR_LT, 0.88))
    # cicatriz no flanco
    x, y, w, h = torso["right"]
    dot(px, x + 4, y + 3, BLOOD)
    dot(px, x + 5, y + 4, BLOOD)

    save(img, "textures", "entity", "dire_wolf.png")

    def leg_cubes(side, front):
        if front:
            upper = (2.5 if side == "L" else -6.5, 8, -15)
            return [
                (upper, (4, 7, 5), (0, 80)),
                ((3.0 if side == "L" else -6.0, 2, -14.5), (3, 6, 4), (0, 62)),
                ((2.5 if side == "L" else -6.5, 0, -16), (4, 2, 5), (14, 62)),
                ((3.0 if side == "L" else -6.0, 0, -17), (1, 1, 1), (32, 62)),
                ((5.0 if side == "L" else -4.0, 0, -17), (1, 1, 1), (32, 62)),
                ((6.5 if side == "L" else -8.5, 11, -14), (2, 3, 2), (54, 94)),
            ]
        return [
            ((2.5 if side == "L" else -6.5, 8, 9), (4, 7, 5), (0, 80)),
            ((3.0 if side == "L" else -6.0, 2, 9.5), (3, 6, 4), (0, 62)),
            ((2.5 if side == "L" else -6.5, 0, 9), (4, 2, 5), (14, 62)),
            ((3.0 if side == "L" else -6.0, 0, 8), (1, 1, 1), (32, 62)),
            ((5.0 if side == "L" else -4.0, 0, 8), (1, 1, 1), (32, 62)),
        ]

    spec = [
        (
            "body",
            [0, 18, 0],
            None,
            [
                ((-7, 15, -13), (14, 11, 26), (0, 0)),
                ((-6, 16, -19), (12, 10, 8), (80, 0)),
                ((-6, 15, 8), (12, 10, 8), (80, 18)),
                ((-5, 22, -18), (10, 8, 4), (0, 37)),
                ((-9, 18, -18), (2, 9, 8), (60, 62)),
                ((7, 18, -18), (2, 9, 8), (60, 62)),
                ((-1.5, 26, -11), (3, 4, 3), (88, 49)),
                ((-1.5, 26, -5), (3, 4, 3), (88, 49)),
                ((-1.5, 26, 1), (3, 4, 3), (88, 49)),
                ((-1.5, 26, 7), (3, 4, 3), (88, 49)),
                ((-6, 26, -14), (3, 4, 3), (88, 49)),
                ((3, 26, -14), (3, 4, 3), (88, 49)),
                ((-5, 17, -21), (8, 6, 2), (44, 80)),
                ((-5, 14, -10), (10, 1, 10), (0, 94)),
                ((-9, 17, 10), (2, 5, 3), (42, 94)),
                ((7, 17, 10), (2, 5, 3), (42, 94)),
            ],
        ),
        (
            "head",
            [0, 28, -19],
            "body",
            [
                ((-5, 24, -29), (10, 9, 10), (48, 37)),
                ((-3, 26, -34), (6, 5, 5), (88, 37)),
                ((-3, 24, -34), (6, 3, 6), (100, 49)),
                ((-1, 29, -35), (2, 2, 2), (110, 43)),
                ((-3, 26, -35), (1, 2, 1), (119, 37)),
                ((2, 26, -35), (1, 2, 1), (119, 37)),
                ((-5, 33, -28), (3, 4, 1), (110, 37)),
                ((2, 33, -28), (3, 4, 1), (110, 37)),
                ((-4.5, 32, -30), (4, 1, 1), (20, 80)),
                ((0.5, 32, -30), (4, 1, 1), (20, 80)),
                ((-7, 25, -27), (2, 4, 2), (32, 80)),
                ((5, 25, -27), (2, 4, 2), (32, 80)),
            ],
        ),
        ("tail", [0, 24, 13], "body", [((-1.5, 23, 13), (3, 3, 10), (0, 49)), ((-1, 24, 23), (2, 2, 6), (26, 49))]),
        ("legFR", [-4.5, 15, -13], "body", leg_cubes("R", True)),
        ("legFL", [4.5, 15, -13], "body", leg_cubes("L", True)),
        ("legBR", [-4.5, 15, 11], "body", leg_cubes("R", False)),
        ("legBL", [4.5, 15, 11], "body", leg_cubes("L", False)),
    ]
    emit_geo(
        os.path.join(RP, "models", "entity", "dire_wolf.geo.json"),
        "geometry.rpg.dire_wolf",
        128,
        128,
        bones_of(spec),
        bounds=(6, 3.5, 2.9),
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
