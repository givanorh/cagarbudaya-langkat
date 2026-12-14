# -*- coding: utf-8 -*-
"""Aset 3D bagian B: Museum (Gedung Kerapatan), Taman Puisi Amir Hamzah, Komplek Pertokoan,
Komplek Pertokoan Lama (Pecinan + tepekong + dermaga), Rumah Datuk Bendahara,
Pesanggrahan Kesultanan Siak, Kapal Dagang. Muka menghadap -Y."""
import math, random
import lib
from lib import G, Kit, PI, arch_panel2, arched_window, onion, finial, octagon_prism, drum_windows, balustrade_line, lattice_x
from assets_a import _root, frame_ring

rect_faces = G['rect_faces']
tebar_layar = G['tebar_layar']
malay_door = G['malay_door']
window_da = G['window_da']


# ================================================================== MUSEUM / GEDUNG KERAPATAN (1905)
def build_museum(coll):
    C, P = _root('Museum_Kerapatan', coll)
    K = Kit('MU')
    PL, TOP = 0.8, 5.6
    K['mas'].box(-13.0, -9.6, 0, 13.0, 8.2, PL)
    for i in range(4):
        K['mas'].box(-3.6, -12.6 - 0.32 * (i + 1), 0, 3.6, -12.6 - 0.32 * i, PL - 0.2 * (i + 1))
    K['mas'].box(-3.8, -12.6, 0, 3.8, -9.6, PL)
    # dinding badan utama
    X0, X1, Y0, Y1 = -11.0, 11.0, -6.2, 7.0
    t = 0.35
    for (a, b, c, d) in ((X0, Y0, X1, Y0 + t), (X0, Y1 - t, X1, Y1), (X0, Y0, X0 + t, Y1), (X1 - t, Y0, X1, Y1)):
        K['plaster_white'].box(a, b, PL, c, d, TOP)
    for face, c, u0, u1 in rect_faces(X0, Y0, X1, Y1):
        K['green_paint'].fbox(face, c, u0, u1, PL, PL + 0.5, 0, 0.04)
        n = max(1, round((u1 - u0) / 3.0))
        for i in range(n):
            uc = u0 + (u1 - u0) * (i + 0.5) / n
            if face == 'S' and abs(uc) < 4.5:
                continue
            window_da(K, face, c, uc, PL + 1.0, 1.1, 2.7)
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            K['plaster_white'].fbox(face, c, u - 0.22, u + 0.22, PL, TOP, 0, 0.1)
        K['plaster_white'].fbox(face, c, u0 - 0.2, u1 + 0.2, TOP - 0.45, TOP, 0, 0.2)
    # serambi tiang di depan dan samping
    K['marble'].box(-12.6, -9.4, PL, 12.6, Y0, PL + 0.05)
    for x in [-12.2 + 2.44 * i for i in range(11)]:
        K['column'].cyl(x, -9.0, PL, PL + 0.3, 0.32, 0.3, 12)
        K['column'].cyl(x, -9.0, PL + 0.3, TOP - 0.6, 0.22, 0.19, 12)
        K['column'].box(x - 0.3, -9.3, TOP - 0.6, x + 0.3, -8.7, TOP - 0.45)
    K['plaster_white'].box(-12.6, -9.4, TOP - 0.45, 12.6, Y0, TOP)
    for x in (-12.2, 12.2):
        for y in (-6.0, -3.0, 0.0, 3.0, 6.0):
            K['column'].cyl(x, y, PL, TOP - 0.45, 0.2, 0.18, 12)
    for sgn in (-1, 1):
        balustrade_line(K, 'white', sgn * 12.4, -9.2, sgn * 4.0, -9.2, PL, 0.8, 0.22, 'white', 0.06)
    # atap sayap (perisai hijau) + atap tengah
    K['green_dark'].hip(-12.6, -9.4, -3.8, 7.0, TOP, 2.2, 0.6)
    K['green_dark'].hip(3.8, -9.4, 12.6, 7.0, TOP, 2.2, 0.6)
    K['green_dark'].hip(-3.8, -1.5, 3.8, 7.0, TOP, 1.6, 0.6)
    # blok tengah meninggi + tambur + kubah biru tua
    K['plaster_white'].box(-4.2, -6.4, PL, 4.2, 3.8, TOP + 2.0)
    K['plaster_white'].box(-4.45, -6.65, TOP + 1.6, 4.45, 4.05, TOP + 2.0)
    for face, c, u0, u1 in rect_faces(-4.2, -6.4, 4.2, 3.8):
        if face == 'S':
            continue
        arched_window(K, face, c, (u0 + u1) / 2, TOP + 0.1, 1.0, 1.1, 0.5, 'green_paint', 'glass', 0.0, 'round', 'white')
    zd = TOP + 2.0
    K['plaster_white'].lathe(0, -1.3, [(3.1, zd), (3.1, zd + 1.7)], 32)
    for i in range(8):
        a = 2 * PI * (i + 0.5) / 8
        K['glass'].boxr(3.1 * math.cos(a), -1.3 + 3.1 * math.sin(a), zd + 0.45, 0.7, 0.12, zd + 1.25, a + PI / 2)
    K['white'].ring(0, -1.3, zd + 1.6, zd + 1.85, 0.01, 3.35, 32)
    prof = [(3.15 * math.cos(PI / 2 * k / 12) ** 0.85, zd + 1.85 + 3.1 * math.sin(PI / 2 * k / 12)) for k in range(13)]
    prof[-1] = (0.02, prof[-1][1])
    K['museum_dome'].lathe(0, -1.3, prof, 36)
    K['white'].lathe(0, -1.3, [(0.45, zd + 4.85), (0.45, zd + 5.6), (0.6, zd + 5.7), (0.01, zd + 6.1)], 12)
    finial(K, 0, -1.3, zd + 6.05, 0.6, crescent=False)
    # beranda depan beratap pelana Melayu
    for x in (-3.3, -1.2, 1.2, 3.3):
        K['column'].cyl(x, -12.2, PL, PL + 0.25, 0.3, 0.28, 12)
        K['column'].cyl(x, -12.2, PL + 0.25, 4.8, 0.2, 0.18, 12)
    K['plaster_white'].box(-3.7, -12.6, 4.8, 3.7, -9.2, 5.1)
    K['green_dark'].gable_y(-4.4, -13.2, 4.4, -6.2, 5.0, 3.0)
    tebar_layar(K, 'S', -13.2, 0.0, 5.05, 4.1, 2.75, 0.0, 'plaster_white', 'green_paint')
    K['green_paint'].ribbon('S', -13.2, [(-4.5, 4.95), (0, 8.15), (4.5, 4.95)], 0.28, -0.03, 0.12)
    for sg in (-1, 1):
        K['green_paint'].ribbon('S', -13.25, [(0, 7.9), (sg * 0.9, 9.1)], 0.16, 0.0, 0.08)
    malay_door(K, 'S', -6.4, 0.0, PL, 2.2, 3.0, 0.0, body='da_win', orn='white', back='shadow', frame='green_paint', transom=True)
    K['plaster_white'].box(-1.8, -17.0, 0, 1.8, -16.7, 1.3)
    K['green_dark'].box(-1.6, -17.06, 0.45, 1.6, -16.98, 1.15)
    K.emit(C, P)
    lib.text_mesh('MUSEUM DAERAH', 0.24, (0, -17.08, 0.86), 0.0, C, 'carve', 0.015)
    lib.text_mesh('KABUPATEN LANGKAT', 0.2, (0, -17.08, 0.55), 0.0, C, 'carve', 0.015)
    V = G['new_coll']('Museum_Pohon', C)
    palms = G['palm_meshes']()
    for (x, y) in ((-10, -16), (10, -16), (-16, 4), (16, 4)):
        G['place'](palms[1], V, x, y, random.uniform(0, 6.28), 0.9)
    return P


# ================================================================== TAMAN PUISI AMIR HAMZAH (2022)
def build_taman_puisi(coll):
    C, P = _root('Taman_Puisi', coll)
    K = Kit('TP')
    W, D = 21.0, 16.0
    K['grass'].box(-W, -D, -0.05, W, D, 0.0)
    K['paving'].box(-1.4, -D, 0, 1.4, D - 2, 0.05)
    K['paving'].box(-W + 2, -1.4, 0, W - 2, 1.4, 0.05)
    K['paving'].lathe(0, 0, [(0.01, 0.0), (7.5, 0.0), (7.5, 0.06), (0.01, 0.06)], 48)
    # pagar: dinding rendah + jeruji hijau, gerbang depan dengan papan nama
    for face, c, u0, u1 in rect_faces(-W, -D, W, D):
        segs = [(u0, -2.2), (2.2, u1)] if face == 'S' else [(u0, u1)]
        for (a, b) in segs:
            K['plaster_white'].fbox(face, c, a, b, 0, 0.55, -0.25, 0.0)
            for i in range(int((b - a) / 0.16)):
                u = a + 0.08 + i * 0.16
                K['green_dark'].fbox(face, c, u - 0.02, u + 0.02, 0.55, 1.35, -0.14, -0.1)
            K['green_dark'].fbox(face, c, a, b, 1.3, 1.38, -0.16, -0.08)
            n = max(1, int((b - a) / 3.0))
            for i in range(n + 1):
                u = a + (b - a) * i / n
                K['stone_grey'].fbox(face, c, u - 0.22, u + 0.22, 0, 1.6, -0.3, 0.05)
    for sx in (-1, 1):
        K['stone_grey'].box(sx * 2.6 - 0.45, -D - 0.45, 0, sx * 2.6 + 0.45, -D + 0.45, 3.2)
        K['zinc_green'].frustum(sx * 2.6, -D, 3.2, 1.3, 1.3, 3.8, 0.1, 0.1)
    K['stone_grey'].box(-2.6, -D - 0.25, 3.2, 2.6, -D + 0.25, 3.9)
    K['green_dark'].box(-2.4, -D - 0.31, 3.28, 2.4, -D - 0.26, 3.82)
    # balai (paviliun) Melayu di tengah
    K['paving'].box(-4.0, -4.0, 0, 4.0, 4.0, 0.6)
    for i in range(3):
        K['paving'].box(-1.2, -4.0 - 0.35 * (i + 1), 0, 1.2, -4.0 - 0.35 * i, 0.6 - 0.2 * (i + 1))
    for x in (-3.4, 0.0, 3.4):
        for y in (-3.4, 0.0, 3.4):
            if x == 0 and y == 0:
                continue
            K['green_paint'].box(x - 0.13, y - 0.13, 0.6, x + 0.13, y + 0.13, 3.6)
            K['yel'].box(x - 0.18, y - 0.18, 0.6, x + 0.18, y + 0.18, 0.85)
    for (a, b, c2, d) in ((-3.4, -3.4, -1.0, -3.4), (1.0, -3.4, 3.4, -3.4), (-3.4, 3.4, 3.4, 3.4), (-3.4, -3.4, -3.4, 3.4), (3.4, -3.4, 3.4, 3.4)):
        balustrade_line(K, 'yel', a, b, c2, d, 0.6, 0.7, 0.18, 'green_paint', 0.045)
    K['green_paint'].box(-3.6, -3.6, 3.5, 3.6, 3.6, 3.7)
    K['zinc_green'].hip(-3.4, -3.4, 3.4, 3.4, 3.6, 1.6, 0.9)
    G['eave_dress'](K, -3.4, -3.4, 3.4, 3.4, 3.6, 0.9)
    K['green_paint'].frustum(0, 0, 4.9, 2.6, 2.6, 5.4, 2.6, 2.6)
    K['zinc_green'].hip(-1.6, -1.6, 1.6, 1.6, 5.4, 1.3, 0.35)
    finial(K, 0, 0, 6.65, 0.6, crescent=False)
    # monumen buku terbuka di atas alas
    K['stone_grey'].box(-1.1, 5.0, 0, 1.1, 6.6, 0.9)
    for sg in (-1, 1):
        x0 = 0.0
        verts = [(x0, 5.25, 0.95), (x0, 6.35, 0.95), (sg * 1.0, 6.35, 1.25), (sg * 1.0, 5.25, 1.25),
                 (x0, 5.25, 1.02), (x0, 6.35, 1.02), (sg * 1.0, 6.35, 1.32), (sg * 1.0, 5.25, 1.32)]
        K['marble'].add(verts, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    # panel puisi granit
    for i in range(6):
        a = PI * (0.18 + 0.64 * i / 5)
        r = 10.5
        x, y = r * math.cos(a + PI), r * math.sin(a) * 0.95
        ang = math.atan2(-y, -x)
        K['stone_grey'].boxr(x, y, 0, 0.4, 0.4, 0.9, ang)
        cx, cy = x, y
        ux, uy = math.cos(ang + PI / 2), math.sin(ang + PI / 2)
        nx, ny = math.cos(ang), math.sin(ang)
        hw, hh = 0.8, 0.55
        tilt = 0.35
        base_z, top_z = 0.75, 0.75 + 2 * hh * math.cos(tilt)
        off = 2 * hh * math.sin(tilt)
        v = [(cx - ux * hw - nx * 0.0, cy - uy * hw - ny * 0.0, base_z), (cx + ux * hw, cy + uy * hw, base_z),
             (cx + ux * hw - nx * off, cy + uy * hw - ny * off, top_z), (cx - ux * hw - nx * off, cy - uy * hw - ny * off, top_z)]
        v2 = [(p[0] - nx * 0.08, p[1] - ny * 0.08, p[2]) for p in v]
        K['granite_text'].add(v, [(0, 1, 2, 3)])
        K['stone_grey'].add(v2, [(3, 2, 1, 0)])
        K['stone_grey'].add(v + v2, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    # bangku dan lampu taman
    for (x, y, rot) in ((-6, -9, 0), (6, -9, 0), (-6, 9, PI), (6, 9, PI), (-14, -4, PI / 2), (14, 4, -PI / 2)):
        for dx in (-0.8, 0.8):
            K['lamp_post'].boxr(x + dx * math.cos(rot), y + dx * math.sin(rot), 0, 0.08, 0.5, 0.42, rot)
        K['wood_dark'].boxr(x, y, 0.42, 2.0, 0.5, 0.48, rot)
        K['wood_dark'].boxr(x - 0.22 * math.sin(rot), y + 0.22 * math.cos(rot), 0.5, 2.0, 0.06, 0.9, rot)
    for (x, y) in ((-1.9, -12), (1.9, -12), (-9, -1.9), (9, 1.9), (-1.9, 12), (9, -1.9)):
        K['lamp_post'].cyl(x, y, 0, 3.4, 0.07, 0.05, 8)
        K['lamp_glass'].sphere(x, y, 3.55, 0.22, 12)
    K.emit(C, P)
    lib.text_mesh('TAMAN PUISI TENGKU AMIR HAMZAH', 0.26, (0, -D - 0.33, 3.45), 0.0, C, 'carve', 0.015)
    V = G['new_coll']('Taman_Puisi_Tanaman', C)
    bushes = G['bush_meshes']()
    trees = G['tree_meshes']()
    random.seed(4)
    for i in range(22):
        a = 2 * PI * i / 22
        G['place'](bushes[i % 2], V, 8.6 * math.cos(a), 8.6 * math.sin(a), random.uniform(0, 6.28), 0.55)
    for (x, y) in ((-16, -11), (16, -11), (-16, 11), (16, 11), (-17, 0), (17, 0)):
        G['place'](trees[2], V, x, y, random.uniform(0, 6.28), 0.8, 'Tree')
    return P


# ================================================================== KOMPLEK PERTOKOAN (PEKAN, KAYU)
SHOP_COLORS = ['wood_cream', 'wood_green', 'wood_blue', 'wood_nat', 'wood_cream', 'wood_green']


def shop_unit(K, x0, x1, y0=0.0, depth=12.0, two=False, wall='wood_cream', roof='zinc', seed=0):
    r = random.Random(seed)
    w = x1 - x0
    xc = (x0 + x1) / 2
    H = 6.8 if two else 4.4
    K['mas'].box(x0, y0, 0, x1, y0 + depth, 0.45)
    K[wall].box(x0 + 0.05, y0, 0.45, x1 - 0.05, y0 + depth, H)
    # muka toko: pintu papan lipat
    nb = 6
    for i in range(nb):
        a = x0 + 0.35 + (w - 0.7) * i / nb
        b = x0 + 0.35 + (w - 0.7) * (i + 1) / nb
        K['wood_dark'].fbox('S', y0, a + 0.02, b - 0.02, 0.5, 3.3, 0.0, 0.05)
    K['green_dark' if r.random() < 0.5 else 'teal'].fbox('S', y0, x0 + 0.25, x1 - 0.25, 3.3, 3.5, 0, 0.08)
    if two:
        for k in range(2):
            uc = x0 + w * (k + 1) / 3
            K['green_dark'].fbox('S', y0, uc - 0.55, uc + 0.55, 4.4, 6.2, 0, 0.06)
            K['glass'].fbox('S', y0, uc - 0.45, uc + 0.45, 4.5, 6.1, 0.06, 0.07)
        K['cream_paint'].fbox('S', y0, x0 + 0.1, x1 - 0.1, H - 0.3, H, 0, 0.1)
    # papan nama
    K['cream_paint' if r.random() < 0.5 else 'white'].fbox('S', y0 - 2.25, x0 + 0.5, x1 - 0.5, 3.95, 4.5 if not two else 4.25, -0.06, 0.0)
    # selasar beratap seng
    for x in (x0 + 0.15, x1 - 0.15):
        K['wood_dark'].box(x - 0.08, y0 - 2.3, 0.0, x + 0.08, y0 - 2.14, 3.6)
    K['wood_dark'].box(x0, y0 - 2.35, 3.55, x1, y0 - 2.1, 3.7)
    verts = [(x0, y0 - 2.5, 3.6), (x1, y0 - 2.5, 3.6), (x1, y0, 4.1), (x0, y0, 4.1)]
    K[roof].add(verts + [(p[0], p[1], p[2] + 0.04) for p in verts], [(0, 1, 2, 3), (7, 6, 5, 4)])
    K['wood_dark'].box(x0, y0 - 2.4, 0.0, x1, y0, 0.3)
    # atap pelana menghadap jalan + papan lisplang
    K[roof].gable_y(x0 - 0.1, y0 - 0.3, x1 + 0.1, y0 + depth + 0.3, H, 1.8 if w < 6 else 2.2)
    K[wall].panel('S', y0, [(x0 + 0.05, H), (x1 - 0.05, H), (xc, H + (1.75 if w < 6 else 2.15))], 0.0, 0.05)
    K['white'].ribbon('S', y0 - 0.3, [(x0 - 0.1, H - 0.05), (xc, H + (1.8 if w < 6 else 2.2)), (x1 + 0.1, H - 0.05)], 0.22, -0.02, 0.06)
    K['white'].fringe('S', y0 - 0.32, x0, x1, H - 0.05, 0.22, 0.2, 0.0) if r.random() < 0.6 else None


def build_pertokoan(coll):
    C, P = _root('Komplek_Pertokoan', coll)
    K = Kit('PK')
    widths = [5.0, 4.6, 5.4, 4.8, 6.0, 5.0, 4.6, 5.2, 5.6, 4.8]
    x = -sum(widths) / 2
    for i, w in enumerate(widths):
        shop_unit(K, x, x + w, 0.0, 12.0, two=(i in (2, 4, 7)), wall=SHOP_COLORS[i % len(SHOP_COLORS)], roof='zinc', seed=i)
        x += w
    K['asphalt'].box(-30, -10, -0.02, 30, -2.5, 0.02)
    K.emit(C, P)
    return P


# ================================================================== KOMPLEK PERTOKOAN LAMA (PECINAN)
SH_COL = ['shop_green', 'shop_yellow', 'shop_white', 'shop_blue', 'shop_pink', 'shop_white', 'shop_green', 'shop_yellow']
SHUT = ['green_dark', 'teal', 'blue_paint', 'green_dark', 'red_lacq', 'teal', 'blue_paint', 'green_dark']


def shophouse(K, x0, x1, y0=0.0, depth=16.0, i=0):
    w = x1 - x0
    wall = SH_COL[i % len(SH_COL)]
    sh = SHUT[i % len(SHUT)]
    G1, G2 = 4.0, 7.4
    K['mas'].box(x0, y0 - 2.2, 0, x1, y0 + depth, 0.3)
    K[wall].box(x0 + 0.15, y0, 0.3, x1 - 0.15, y0 + depth, G1)
    K[wall].box(x0 + 0.05, y0 - 2.2, G1, x1 - 0.05, y0 + depth, G2)
    # tiang selasar lima kaki + dinding sekat
    for x in (x0, x1):
        K[wall].box(x - 0.22, y0 - 2.2, 0.3, x + 0.22, y0 + depth, G1)
        K['plaster_white'].box(x - 0.26, y0 - 2.26, 0.3, x + 0.26, y0 - 1.74, 0.7)
    K['plaster_white'].fbox('S', y0 - 2.2, x0, x1, G1 - 0.3, G1 + 0.05, 0, 0.12)
    # pintu lipat kayu di lantai dasar
    nb = 6
    for k in range(nb):
        a = x0 + 0.4 + (w - 0.8) * k / nb
        b = x0 + 0.4 + (w - 0.8) * (k + 1) / nb
        K['wood_dark'].fbox('S', y0, a + 0.02, b - 0.02, 0.3, 3.0, 0.0, 0.05)
    K[sh].fbox('S', y0, x0 + 0.4, x1 - 0.4, 3.0, 3.6, 0.0, 0.06)
    for k in range(int((w - 0.8) / 0.25)):
        u = x0 + 0.5 + k * 0.25
        K['plaster_white'].fbox('S', y0, u, u + 0.12, 3.15, 3.5, 0.06, 0.08)
    # lantai atas: tiga jendela berdaun krepyak
    for k in range(3):
        uc = x0 + w * (k + 0.5) / 3
        K['plaster_white'].fbox('S', y0 - 2.2, uc - 0.62, uc + 0.62, G1 + 0.5, G1 + 2.75, 0, 0.06)
        K[sh].fbox('S', y0 - 2.2, uc - 0.5, uc - 0.02, G1 + 0.6, G1 + 2.6, 0.06, 0.12)
        K[sh].fbox('S', y0 - 2.2, uc + 0.02, uc + 0.5, G1 + 0.6, G1 + 2.6, 0.06, 0.12)
        for z in [G1 + 0.75 + 0.18 * j for j in range(10)]:
            K['black_paint'].fbox('S', y0 - 2.2, uc - 0.46, uc + 0.46, z, z + 0.03, 0.12, 0.13)
        K['plaster_white'].fbox('S', y0 - 2.2, uc - 0.75, uc + 0.75, G1 + 2.75, G1 + 2.95, 0, 0.15)
    balustrade_line(K, 'black_paint', x0 + 0.3, y0 - 2.35, x1 - 0.3, y0 - 2.35, G1 + 0.05, 0.75, 0.12, 'black_paint', 0.025)
    K['plaster_white'].fbox('S', y0 - 2.2, x0, x1, G2 - 0.35, G2, 0, 0.18)
    # dinding api di batas unit
    for x in (x0, x1):
        K[wall].box(x - 0.15, y0 - 2.2, G2, x + 0.15, y0 + depth, G2 + 0.5)


def tepekong(K, cx, cy):
    """Kelenteng tua (Tepekong) dengan atap bubungan melengkung."""
    K['brick'].box(cx - 6, cy - 2, 0, cx + 6, cy + 14, 0.5)
    K['plaster_white'].box(cx - 4.5, cy + 3, 0.5, cx + 4.5, cy + 12, 4.0)
    for x in (cx - 4.2, cx - 1.4, cx + 1.4, cx + 4.2):
        K['red_lacq'].cyl(x, cy + 1.2, 0.5, 4.0, 0.2, 0.18, 12)
        K['stone_grey'].cyl(x, cy + 1.2, 0.5, 0.75, 0.3, 0.3, 12)
    K['red_lacq'].fbox('S', cy + 3, cx - 1.4, cx + 1.4, 0.5, 3.3, 0, 0.08)
    for sx in (-1, 1):
        K['red_lacq'].fbox('S', cy + 3, cx + sx * 3.0 - 0.6, cx + sx * 3.0 + 0.6, 1.4, 2.6, 0, 0.08)
    K['red_lacq'].box(cx - 5.0, cy + 0.6, 3.9, cx + 5.0, cy + 12.4, 4.2)
    # atap pelana melintang (bubungan sejajar muka)
    verts = [(cx - 5.8, cy + 0.0, 4.1), (cx + 5.8, cy + 0.0, 4.1), (cx + 5.8, cy + 13.0, 4.1), (cx - 5.8, cy + 13.0, 4.1),
             (cx - 5.4, cy + 6.5, 6.6), (cx + 5.4, cy + 6.5, 6.6)]
    K['rooftile'].add(verts, [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5), (0, 3, 2, 1)])
    ridge = [(cx - 6.6 + 13.2 * k / 20, 0) for k in range(21)]
    pts = []
    for k in range(21):
        u = -1 + 2 * k / 20
        pts.append((cx + 6.4 * u, 6.75 + 0.9 * abs(u) ** 4))
    K['red_lacq'].ribbon('S', cy + 6.5, pts, 0.3, -0.18, 0.18)
    for sx in (-1, 1):
        K['gold'].sphere(cx + sx * 6.45, cy + 6.5, 7.7, 0.15, 8)
    K['gold'].sphere(cx, cy + 6.5, 7.05, 0.35, 12)
    # singa batu dan tempat dupa
    for sx in (-1, 1):
        K['stone_grey'].box(cx + sx * 2.6 - 0.35, cy - 1.6, 0.5, cx + sx * 2.6 + 0.35, cy - 0.9, 1.5)
        K['stone_grey'].sphere(cx + sx * 2.6, cy - 1.25, 1.75, 0.35, 8)
    K['copper'].cyl(cx, cy - 1.0, 0.5, 1.4, 0.45, 0.35, 12)
    # gerbang berpagar bata
    K['brick'].box(cx - 6, cy - 2.3, 0, cx - 2, cy - 2, 1.6)
    K['brick'].box(cx + 2, cy - 2.3, 0, cx + 6, cy - 2, 1.6)


def build_pertokoan_lama(coll):
    C, P = _root('Komplek_Pertokoan_Lama', coll)
    K = Kit('PL')
    n = 12
    w = 4.6
    x0 = -n * w / 2 - 8
    for i in range(n):
        shophouse(K, x0 + i * w, x0 + (i + 1) * w, 0.0, 16.0, i)
    G2 = 7.4
    K['rooftile'].add([(x0 - 0.3, -2.6, G2), (x0 + n * w + 0.3, -2.6, G2), (x0 + n * w + 0.3, 7.0, G2 + 3.4), (x0 - 0.3, 7.0, G2 + 3.4)], [(0, 1, 2, 3)])
    K['rooftile'].add([(x0 - 0.3, 16.4, G2), (x0 + n * w + 0.3, 16.4, G2), (x0 + n * w + 0.3, 7.0, G2 + 3.4), (x0 - 0.3, 7.0, G2 + 3.4)], [(3, 2, 1, 0)])
    K['stone_grey'].box(x0 - 0.3, 6.8, G2 + 3.3, x0 + n * w + 0.3, 7.2, G2 + 3.55)
    for i in range(n + 1):
        x = x0 + i * w
        K['plaster_white'].add([(x - 0.15, -2.2, G2 + 0.3), (x + 0.15, -2.2, G2 + 0.3), (x + 0.15, 7.0, G2 + 3.8), (x - 0.15, 7.0, G2 + 3.8)], [(0, 1, 2, 3)])
    tepekong(K, x0 + n * w + 10.0, -2.0)
    # jalan depan + tepian sungai dan dermaga di ujung
    K['asphalt'].box(x0 - 6, -12, -0.02, x0 + n * w + 22, -2.3, 0.02)
    K['mud'].box(x0 + n * w + 18, -12, -1.2, x0 + n * w + 22, 18, 0.0)
    K['water'].box(x0 + n * w + 20, -30, -0.9, x0 + n * w + 60, 30, -0.88)
    jx = x0 + n * w + 20
    K['wood_dark'].box(jx, -5, 0.0, jx + 12, -2, 0.25)
    for xx in range(int(jx), int(jx + 13), 2):
        for yy in (-4.8, -2.2):
            K['wood_dark'].box(xx - 0.1, yy - 0.1, -2.5, xx + 0.1, yy + 0.1, 0.2)
    K.emit(C, P)
    return P


# ================================================================== RUMAH DATUK BENDAHARA
def build_datuk_bendahara(coll):
    C, P = _root('Rumah_Datuk_Bendahara', coll)
    K = Kit('DB')
    FL = 2.2
    # tiang di atas umpak bata
    def posts(x0, y0, x1, y1, top, sp=2.5):
        nx, ny = max(1, round((x1 - x0) / sp)), max(1, round((y1 - y0) / sp))
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                K['mas'].box(x - 0.32, y - 0.32, 0, x + 0.32, y + 0.32, 0.5)
                K['wood_dark'].box(x - 0.15, y - 0.15, 0.5, x + 0.15, y + 0.15, top)
    # rumah ibu
    posts(-7, 0, 7, 10, FL)
    K['floor'].box(-7.3, -0.3, FL - 0.25, 7.3, 10.3, FL)
    K['wood_nat'].box(-7, 0, FL, 7, 0.2, FL + 3.4)
    K['wood_nat'].box(-7, 9.8, FL, 7, 10, FL + 3.4)
    K['wood_nat'].box(-7, 0, FL, -6.8, 10, FL + 3.4)
    K['wood_nat'].box(6.8, 0, FL, 7, 10, FL + 3.4)
    for face, c, u0, u1 in rect_faces(-7, 0, 7, 10):
        K['yel'].fbox(face, c, u0, u1, FL + 3.0, FL + 3.35, 0, 0.04)
        G['kerawang_strip'](K, face, c, u0 + 0.1, u1 - 0.1, FL + 3.17, 0.26, 0.04, 'green_dark')
        K['green_dark'].fbox(face, c, u0, u1, FL - 0.05, FL + 0.18, 0, 0.06)
        n = max(1, int((u1 - u0) / 2.4))
        for i in range(n):
            uc = u0 + (u1 - u0) * (i + 0.5) / n
            if face == 'S' and abs(uc) < 1.4:
                continue
            K['green_dark'].fbox(face, c, uc - 0.6, uc + 0.6, FL + 0.6, FL + 2.6, 0, 0.06)
            K['wood_dark'].fbox(face, c, uc - 0.5, uc - 0.02, FL + 0.7, FL + 2.5, 0.06, 0.1)
            K['wood_dark'].fbox(face, c, uc + 0.02, uc + 0.5, FL + 0.7, FL + 2.5, 0.06, 0.1)
            lattice_x(K, 'yel', face, c, uc - 0.5, uc + 0.5, FL + 0.75, FL + 1.25, 0.1, 0.25, 0.03)
    malay_door(K, 'S', 0.0, 0.0, FL, 1.6, 2.3, 0.0, body='wood_dark', orn='yel', back='shadow', frame='green_dark', transom=False)
    K['ds_roof'].gable_y(-8.0, -0.9, 8.0, 10.9, FL + 3.35, 4.2)
    for (face, c) in (('S', -0.9), ('N', 10.9)):
        tebar_layar(K, face, c, 0.0, FL + 3.45, 7.0, 3.9, 0.0, 'wood_nat', 'yel')
        K['green_dark'].ribbon(face, c, [(-8.1, FL + 3.25), (0, FL + 7.65), (8.1, FL + 3.25)], 0.3, -0.02, 0.12)
        K['yel'].fringe(face, c, -7.9, 7.9, FL + 3.3, 0.3, 0.26, 0.0)
        for sg in (-1, 1):
            K['green_dark'].ribbon(face, c, [(0, FL + 7.4), (sg * 0.7, FL + 8.4)], 0.16, 0.0, 0.06)
    for sg in (-1, 1):
        K['green_dark'].box(sg * 8.0 - 0.1, -0.9, FL + 3.2, sg * 8.0 + 0.1, 10.9, FL + 3.4)
        K['yel'].fringe('E' if sg > 0 else 'W', sg * 8.05, -0.9, 10.9, FL + 3.25, 0.28, 0.26, 0.0)
    # serambi depan
    SF = FL - 0.35
    posts(-5.5, -4.5, 5.5, 0, SF, 2.75)
    K['floor'].box(-5.7, -4.7, SF - 0.2, 5.7, 0, SF)
    for x in (-5.5, -2.75, 2.75, 5.5):
        K['green_dark'].box(x - 0.12, -4.5 - 0.12, SF, x + 0.12, -4.5 + 0.12, SF + 2.9)
    for (a, b) in ((-5.5, -1.0), (1.0, 5.5)):
        lattice_x(K, 'yel', 'S', -4.5, a, b, SF + 0.1, SF + 0.9, 0.0, 0.3, 0.035)
    for sx in (-1, 1):
        lattice_x(K, 'yel', 'E' if sx > 0 else 'W', sx * 5.5, -4.5, 0, SF + 0.1, SF + 0.9, 0.0, 0.3, 0.035)
    K['ds_roof'].gable_y(-6.3, -5.4, 6.3, 0.5, SF + 2.9, 2.6)
    tebar_layar(K, 'S', -5.4, 0.0, SF + 2.98, 5.6, 2.35, 0.0, 'wood_nat', 'yel')
    K['green_dark'].ribbon('S', -5.4, [(-6.4, SF + 2.8), (0, SF + 5.6), (6.4, SF + 2.8)], 0.26, -0.02, 0.1)
    K['yel'].fringe('S', -5.42, -6.2, 6.2, SF + 2.85, 0.28, 0.26, 0.0)
    # tangga bata
    G['stair_y'](K, -1.0, 1.0, -4.7, SF, -1, 0.17, 0.3, 'mas')
    # selang dan dapur di belakang
    posts(-1.5, 10, 1.5, 12, FL, 2.0)
    K['floor'].box(-1.6, 10, FL - 0.25, 1.6, 12, FL)
    K['wood_nat'].box(-1.6, 10, FL, -1.5, 12, FL + 1.0)
    K['wood_nat'].box(1.5, 10, FL, 1.6, 12, FL + 1.0)
    K['zinc'].add([(-2.0, 10.0, FL + 2.7), (2.0, 10.0, FL + 2.7), (2.0, 12.0, FL + 2.7), (-2.0, 12.0, FL + 2.7)], [(0, 1, 2, 3)])
    for x in (-1.5, 1.5):
        for y in (10.2, 11.8):
            K['wood_dark'].box(x - 0.08, y - 0.08, FL, x + 0.08, y + 0.08, FL + 2.7)
    posts(-4.5, 12, 4.5, 18, FL - 0.3)
    K['floor'].box(-4.7, 11.8, FL - 0.55, 4.7, 18.2, FL - 0.3)
    K['wood_grey'].box(-4.5, 12, FL - 0.3, 4.5, 18, FL + 2.5)
    K['thatch'].gable_y(-5.3, 11.3, 5.3, 18.7, FL + 2.5, 2.6)
    K['wood_grey'].panel('S', 11.3, [(-4.5, FL + 2.5), (4.5, FL + 2.5), (0, FL + 4.7)], 0.0, 0.05)
    K['wood_grey'].panel('N', 18.7, [(-4.5, FL + 2.5), (4.5, FL + 2.5), (0, FL + 4.7)], 0.0, 0.05)
    for uc in (-2.5, 2.5):
        K['wood_dark'].fbox('E', 4.5, 13.5 + (uc + 2.5) * 0.6, 14.5 + (uc + 2.5) * 0.6, FL + 0.4, FL + 1.8, 0, 0.05)
    K['brick'].box(3.0, 16.0, FL + 2.0, 3.8, 16.8, FL + 5.5)
    K.emit(C, P)
    V = G['new_coll']('DB_Pohon', C)
    palms = G['palm_meshes']()
    trees = G['tree_meshes']()
    G['place'](palms[1], V, -11, -6, 0.5, 1.0)
    G['place'](palms[2], V, 11, 3, 1.5, 0.95)
    G['place'](trees[0], V, 12, 16, 0.3, 0.9, 'Tree')
    return P


# ================================================================== PESANGGRAHAN KESULTANAN SIAK
def build_pesanggrahan(coll):
    C, P = _root('Pesanggrahan_Siak', coll)
    K = Kit('PS')
    X0, X1, Y0, Y1 = -8.5, 8.5, -6.0, 7.0
    G1, G2 = 3.9, 7.4
    K['mas'].box(X0 - 0.3, Y0 - 0.3, 0, X1 + 0.3, Y1 + 0.3, 0.4)
    t = 0.4
    for (a, b, c, d) in ((X0, Y0, X1, Y0 + t), (X0, Y1 - t, X1, Y1), (X0, Y0, X0 + t, Y1), (X1 - t, Y0, X1, Y1)):
        K['plaster_cream'].box(a, b, 0.4, c, d, G1)
    for face, c, u0, u1 in rect_faces(X0, Y0, X1, Y1):
        K['stone_grey'].fbox(face, c, u0, u1, 0.4, 1.0, 0, 0.05)
        K['plaster_white'].fbox(face, c, u0 - 0.1, u1 + 0.1, G1 - 0.35, G1, 0, 0.22)
        n = max(1, round((u1 - u0) / 2.8))
        for i in range(n):
            uc = u0 + (u1 - u0) * (i + 0.5) / n
            if face == 'S' and abs(uc) < 1.5:
                continue
            arched_window(K, face, c, uc, 1.2, 1.15, 1.6, 0.58, 'wood_grey', 'wood_dark', 0.0, 'round', 'plaster_white')
            for z in [1.3 + 0.16 * j for j in range(10)]:
                K['black_paint'].fbox(face, c, uc - 0.5, uc + 0.5, z, z + 0.03, 0.05, 0.06)
    pts = [(-1.0, 0.4)] + lib.arch_outline(-1.0, 1.0, 2.6, 0.95, 'round', 12)[1:] + [(1.0, 0.4)]
    K['wood_dark'].panel('S', Y0, pts, 0.0, 0.06)
    K['plaster_white'].ribbon('S', Y0, pts, 0.18, 0.0, 0.1)
    # lantai atas kayu
    K['floor'].box(X0 - 0.4, Y0 - 0.4, G1, X1 + 0.4, Y1 + 0.4, G1 + 0.25)
    for (a, b, c, d) in ((X0, Y0, X1, Y0 + 0.2), (X0, Y1 - 0.2, X1, Y1), (X0, Y0, X0 + 0.2, Y1), (X1 - 0.2, Y0, X1, Y1)):
        K['wood_grey'].box(a, b, G1 + 0.25, c, d, G2)
    for face, c, u0, u1 in rect_faces(X0, Y0, X1, Y1):
        n = max(1, round((u1 - u0) / 2.2))
        for i in range(n):
            uc = u0 + (u1 - u0) * (i + 0.5) / n
            K['wood_dark'].fbox(face, c, uc - 0.6, uc + 0.6, G1 + 0.6, G1 + 3.0, 0, 0.05)
            for z in [G1 + 0.75 + 0.15 * j for j in range(15)]:
                K['wood_grey'].fbox(face, c, uc - 0.55, uc + 0.55, z, z + 0.04, 0.05, 0.08)
            K['plaster_white'].fbox(face, c, uc - 0.7, uc + 0.7, G1 + 3.0, G1 + 3.15, 0, 0.1)
        K['wood_dark'].fbox(face, c, u0, u1, G2 - 0.25, G2, 0, 0.06)
    # atap perisai seng, tritisan lebar
    K['zinc'].hip(X0, Y0, X1, Y1, G2, 3.0, 1.4)
    for face, cc, u0, u1 in rect_faces(X0 - 1.4, Y0 - 1.4, X1 + 1.4, Y1 + 1.4):
        K['wood_dark'].fbox(face, cc, u0, u1, G2 - 0.28, G2 + 0.02, -0.05, 0.03)
    # tangga putih ke lantai atas dengan atap beranda
    K['plaster_white'].box(-2.2, Y0 - 3.0, 0, 2.2, Y0, G1)
    K['floor'].box(-2.3, Y0 - 3.1, G1, 2.3, Y0, G1 + 0.25)
    for sx in (-1, 1):
        n = 12
        for i in range(n):
            z = G1 - (i + 1) * G1 / (n + 1)
            x0 = sx * (2.2 + i * 0.3)
            K['plaster_white'].box(min(x0, x0 + sx * 0.3), Y0 - 2.6, 0, max(x0, x0 + sx * 0.3), Y0 - 1.0, z)
    for x in (-2.1, 2.1):
        K['wood_dark'].box(x - 0.12, Y0 - 2.95, G1 + 0.25, x + 0.12, Y0 - 2.7, G1 + 2.9)
    balustrade_line(K, 'wood_grey', -2.1, Y0 - 2.85, 2.1, Y0 - 2.85, G1 + 0.25, 0.85, 0.15, 'wood_dark', 0.04)
    K['zinc'].gable_y(-2.8, Y0 - 3.7, 2.8, Y0 + 0.5, G1 + 2.9, 1.5)
    K['wood_grey'].panel('S', Y0 - 3.7, [(-2.6, G1 + 2.95), (2.6, G1 + 2.95), (0, G1 + 4.3)], 0.0, 0.05)
    K['white'].fringe('S', Y0 - 3.72, -2.7, 2.7, G1 + 2.92, 0.22, 0.2, 0.0)
    malay_door(K, 'S', Y0, 0.0, G1 + 0.25, 1.5, 2.3, 0.0, body='wood_dark', orn='white', back='shadow', frame='wood_grey', transom=False)
    K.emit(C, P)
    V = G['new_coll']('PS_Pohon', C)
    trees = G['tree_meshes']()
    palms = G['palm_meshes']()
    G['place'](trees[1], V, -14, 4, 0.4, 1.0, 'Tree')
    G['place'](palms[0], V, 12, -6, 1.2, 1.0)
    return P


# ================================================================== KAPAL DAGANG
def hull(K, key, L, B, D, cx=0.0, cy=0.0, z0=0.0, sheer=0.7, transom=0.0, n=28, m=6, band=None, deck='floor'):
    """Lambung kapal sepanjang sumbu X (haluan +X). transom 0..1 = lebar buritan."""
    secs = []
    for i in range(n + 1):
        tt = -1 + 2 * i / n
        if tt < 0:
            w = B / 2 * (1 - (abs(tt)) ** 2.4) ** 0.5
            w = max(w, B / 2 * transom * (1 if tt < -0.98 else 0)) if transom else w
            if transom:
                w = max(w, B / 2 * transom * min(1.0, (1 + tt) * 0 + 1)) if tt < -0.9 else w
        else:
            w = B / 2 * (1 - tt ** 2.0) ** 0.6
        zt = z0 + D + sheer * tt ** 2 + (0.5 * sheer if (transom and tt < -0.9) else 0)
        zb = z0 + 0.35 * D * abs(tt) ** 3
        x = cx + tt * L / 2
        sec = []
        for k in range(-m, m + 1):
            s = abs(k) / m
            y = cy + math.copysign(w * s ** 0.55, k) if k else cy
            z = zb + (zt - zb) * s ** 1.7
            sec.append((x, y, z))
        secs.append(sec)
    v, f = [], []
    cols = 2 * m + 1
    for sec in secs:
        v.extend(sec)
    for i in range(n):
        for k in range(cols - 1):
            a = i * cols + k
            f.append((a, a + 1, a + cols + 1, a + cols))
    if transom:
        f.append(tuple(range(cols - 1, -1, -1)))
    K[key].add(v, f)
    # geladak
    dv, df = [], []
    for i, sec in enumerate(secs):
        x = sec[0][0]
        zt = sec[0][2] - 0.18
        dv += [(x, sec[0][1] + (cy - sec[0][1]) * 0.04, zt), (x, sec[-1][1] + (cy - sec[-1][1]) * 0.04, zt)]
    for i in range(n):
        df.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    K[deck].add(dv, df)
    if band:
        for side in (0, -1):
            pts3 = [(sec[side][0], sec[side][1], sec[side][2]) for sec in secs]
            for i in range(n):
                p0, p1 = pts3[i], pts3[i + 1]
                K[band].add([p0, p1, (p1[0], p1[1], p1[2] - 0.28), (p0[0], p0[1], p0[2] - 0.28)], [(0, 1, 2, 3)])
    return secs


def quad3(K, key, pts, thick=0.0):
    K[key].add(pts, [tuple(range(len(pts)))])


def mast(K, x, y, z0, h, r=0.12):
    K['wood_dark'].cyl(x, y, z0, z0 + h, r, r * 0.6, 8)


def perahu_layar(K, cx=0.0, cy=0.0, rot=0.0):
    """Perahu dagang Melayu dua tiang dengan layar tanja dan atap kajang."""
    L, B, D = 17.0, 4.4, 1.9
    hull(K, 'hull_dark', L, B, D, cx, cy, -0.9, 0.8, 0.0, band='green_dark')
    zd = -0.9 + D - 0.2
    for i in range(9):
        a0, a1 = PI * i / 9, PI * (i + 1) / 9
        r = 1.7
        v = [(cx - 6.5, cy + r * math.cos(a0), zd + 0.4 + r * 0.9 * math.sin(a0)), (cx - 1.5, cy + r * math.cos(a0), zd + 0.4 + r * 0.9 * math.sin(a0)),
             (cx - 1.5, cy + r * math.cos(a1), zd + 0.4 + r * 0.9 * math.sin(a1)), (cx - 6.5, cy + r * math.cos(a1), zd + 0.4 + r * 0.9 * math.sin(a1))]
        K['thatch'].add(v, [(0, 1, 2, 3)])
    mast(K, cx + 1.2, cy, zd, 11.5, 0.16)
    mast(K, cx + 5.2, cy, zd, 8.0, 0.12)
    from mathutils import Vector
    G['tube'](K['wood_dark'], (cx + 7.5, cy, zd + 0.5), (cx + 11.0, cy, zd + 1.6), 0.1, 0.06, 6)
    # layar tanja (segi empat miring) pada tiap tiang
    for (mx, h, w) in ((cx + 1.2, 11.0, 6.5), (cx + 5.2, 7.6, 4.6)):
        p = [(mx - 0.4 * w, cy + 0.25, zd + 1.4), (mx + 0.55 * w, cy + 0.25, zd + 0.9 + 0.1 * h),
             (mx + 0.4 * w, cy + 0.25, zd + h), (mx - 0.6 * w, cy + 0.25, zd + 0.55 * h)]
        quad3(K, 'sail', p)
        G['tube'](K['wood_dark'], p[3], p[2], 0.06, 0.05, 6)
        G['tube'](K['wood_dark'], p[0], p[1], 0.06, 0.05, 6)
    for (a, b) in (((cx + 1.2, cy, zd + 11.4), (cx + 10.8, cy, zd + 1.6)), ((cx + 1.2, cy, zd + 11.4), (cx - 8.0, cy, zd + 0.6)),
                   ((cx + 5.2, cy, zd + 7.9), (cx + 10.9, cy, zd + 1.6))):
        G['tube'](K['rope'], a, b, 0.02, 0.02, 4)
    K['red_lacq'].box(cx + 1.15, cy - 0.01, zd + 11.5, cx + 1.25, cy + 0.9, zd + 12.0)


def tongkang(K, cx=0.0, cy=0.0):
    """Tongkang/jung Tionghoa: lambung lebar, buritan tinggi, layar berbilah."""
    L, B, D = 14.0, 5.2, 2.2
    hull(K, 'hull_dark', L, B, D, cx, cy, -1.0, 1.1, 0.75, band='hull_red')
    zd = -1.0 + D - 0.2
    K['wood_dark'].box(cx - 7.0, cy - 2.2, zd, cx - 3.0, cy + 2.2, zd + 2.0)
    K['hull_red'].box(cx - 7.2, cy - 2.4, zd + 2.0, cx - 2.8, cy + 2.4, zd + 2.25)
    for sg in (-1, 1):
        K['white'].boxr(cx + 6.05, cy + sg * 1.0, zd - 0.2, 0.05, 0.5, zd + 0.15, 0.0)
        K['black_paint'].boxr(cx + 6.08, cy + sg * 1.0, zd - 0.1, 0.05, 0.22, zd + 0.06, 0.0)
    mast(K, cx + 0.8, cy, zd, 10.0, 0.17)
    mast(K, cx + 5.0, cy, zd, 6.0, 0.12)
    for (mx, h, w) in ((cx + 0.8, 9.6, 5.6), (cx + 5.0, 5.8, 3.6)):
        p = [(mx - 0.7 * w, cy + 0.25, zd + 1.3), (mx + 0.3 * w, cy + 0.25, zd + 1.3), (mx + 0.32 * w, cy + 0.25, zd + h), (mx - 0.55 * w, cy + 0.25, zd + h * 0.92)]
        quad3(K, 'sail_brown', p)
        for j in range(1, 7):
            q = j / 7
            a = (p[0][0] + (p[3][0] - p[0][0]) * q, cy + 0.27, p[0][2] + (p[3][2] - p[0][2]) * q)
            b = (p[1][0] + (p[2][0] - p[1][0]) * q, cy + 0.27, p[1][2] + (p[2][2] - p[1][2]) * q)
            G['tube'](K['wood_dark'], a, b, 0.035, 0.035, 4)


def kapal_api(K, cx=0.0, cy=0.0):
    """Kapal api (stoomboot) sungai kecil: lambung putih, cerobong hitam, kanopi."""
    L, B, D = 20.0, 4.0, 1.8
    hull(K, 'hull_white', L, B, D, cx, cy, -0.8, 0.45, 0.55, band='hull_black', deck='floor')
    zd = -0.8 + D - 0.2
    K['white'].box(cx - 7.5, cy - 1.5, zd, cx + 2.0, cy + 1.5, zd + 2.2)
    for k in range(8):
        x = cx - 7.0 + k * 1.2
        for sg in (-1, 1):
            K['glass'].box(x, cy + sg * 1.5 - 0.02, zd + 1.1, x + 0.7, cy + sg * 1.5 + 0.02, zd + 1.8)
    K['hull_white'].box(cx - 8.5, cy - 1.9, zd + 2.2, cx + 3.0, cy + 1.9, zd + 2.35)
    for x in (cx - 8.3, cx - 4.0, cx + 0.0, cx + 2.8):
        for sg in (-1, 1):
            K['white'].box(x - 0.05, cy + sg * 1.8 - 0.05, zd + 2.35, x + 0.05, cy + sg * 1.8 + 0.05, zd + 4.3)
    K['white'].box(cx - 8.6, cy - 2.0, zd + 4.3, cx + 3.1, cy + 2.0, zd + 4.42)
    K['white'].box(cx + 3.2, cy - 1.0, zd, cx + 5.5, cy + 1.0, zd + 2.3)
    K['glass'].box(cx + 5.48, cy - 0.8, zd + 1.3, cx + 5.52, cy + 0.8, zd + 2.0)
    K['white'].box(cx + 3.0, cy - 1.15, zd + 2.3, cx + 5.7, cy + 1.15, zd + 2.45)
    K['black_paint'].cyl(cx + 0.5, cy, zd + 2.35, zd + 6.4, 0.45, 0.42, 16)
    K['hull_red'].cyl(cx + 0.5, cy, zd + 5.6, zd + 6.0, 0.455, 0.455, 16)
    K['wood_dark'].cyl(cx - 9.2, cy, zd, zd + 4.5, 0.05, 0.04, 6)
    K['yellow_cloth'].box(cx - 9.15, cy - 0.01, zd + 3.6, cx - 7.95, cy + 0.01, zd + 4.4)


def sampan(K, cx, cy, rot=0.0):
    hull(K, 'hull_dark', 6.0, 1.2, 0.6, cx, cy, -0.3, 0.35, 0.0, n=16, m=4)


def build_kapal(coll):
    C, P = _root('Kapal_Dagang', coll)
    K = Kit('KD')
    perahu_layar(K, 0.0, 0.0)
    tongkang(K, -2.0, 12.0)
    kapal_api(K, 0.0, -12.0)
    sampan(K, 14.0, 6.0)
    sampan(K, 14.0, -5.0)
    K['water'].box(-30, -26, -0.02, 30, 26, 0.0)
    K.emit(C, P)
    return P


ALL_B = {
    'museum-daerah-kabupaten-langkat': build_museum,
    'taman-puisi-amir-hamzah': build_taman_puisi,
    'komplek-pertokoan': build_pertokoan,
    'komplek-pertokoan-lama': build_pertokoan_lama,
    'rumah-datuk-bendahara': build_datuk_bendahara,
    'pesanggrahan-kesultanan-siak': build_pesanggrahan,
    'kapal-dagang': build_kapal,
}
