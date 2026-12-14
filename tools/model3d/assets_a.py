# -*- coding: utf-8 -*-
"""Aset 3D bagian A: Masjid Azizi, Komplek Makam, Jam'iyah Mahmudiyah, Kolam Pemandian.
Koordinat lokal: muka bangunan menghadap -Y, pusat di (0,0), tanah z=0. Satuan meter."""
import math, random
import lib
from lib import G, Kit, PI, arch_panel2, arched_window, onion, finial, octagon_prism, drum_windows, balustrade_line, lattice_x

rect_faces = G['rect_faces']


def _root(name, coll):
    C = G['new_coll'](name, coll)
    P = G['new_root'](name + '_Root', C, (0, 0, 0), 0.0)
    return C, P


# ================================================================== MASJID AZIZI
def merlons(K, key, x0, y0, x1, y1, z, h=0.45, w=0.45, sp=1.0):
    for face, c, u0, u1 in rect_faces(x0, y0, x1, y1):
        n = max(1, int((u1 - u0) / sp))
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            K[key].fbox(face, c, u - w / 2, u + w / 2, z, z + h, -0.12, 0.12)
            K['gold'].fbox(face, c, u - 0.05, u + 0.05, z + h, z + h + 0.18, -0.05, 0.05) if (i % 4 == 0) else None


def kiosk(K, cx, cy, zb, r=1.1, h=1.9, dome_h=2.2):
    """Paviliun kecil berkubah di atap (chhatri)."""
    octagon_prism(K, 'plaster_yellow', cx, cy, zb, zb + h, r)
    drum_windows(K, 'glass', cx, cy, zb + 0.4, h - 0.9, r + 0.01, 8, r * 0.55)
    K['green_paint'].ring(cx, cy, zb + h - 0.22, zb + h, 0.01, r + 0.12, 8)
    onion(K, 'mosque_dome', cx, cy, zb + h, r * 1.02, dome_h, 24)
    finial(K, cx, cy, zb + h + dome_h - 0.05, 0.55)


def build_masjid_azizi(coll):
    C, P = _root('Masjid_Azizi', coll)
    K = Kit('MA')
    Z0 = 0.5
    # pelataran marmer, anak tangga depan
    K['marble'].box(-28, -36, 0, 28, 27, Z0)
    for i in range(3):
        K['marble'].box(-6 - i * 0.4, -36 - 0.4 * (i + 1), 0, 6 + i * 0.4, -36 - 0.4 * i, Z0 - 0.16 * (i + 1))
    # serambi: lantai, deret tiang, lengkung runcing, atap datar, parapet
    K['marble'].box(-17.3, -17.3, Z0, 17.3, 17.3, Z0 + 0.15)
    ZA, RISE, ZT = Z0 + 3.6, 1.7, Z0 + 6.0
    for face, c, u0, u1 in rect_faces(-17, -17, 17, 17):
        n = 10
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            K['column'].fbox(face, c, u - 0.38, u + 0.38, Z0, ZT, -0.7, 0.0)
            K['column'].fbox(face, c, u - 0.48, u + 0.48, Z0, Z0 + 0.45, -0.8, 0.08)
            K['green_paint'].fbox(face, c, u - 0.45, u + 0.45, ZA - 0.25, ZA, -0.75, 0.05)
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n + 0.38, u0 + (u1 - u0) * (i + 1) / n - 0.38
            arch_panel2(K['plaster_yellow'], face, c, a, b, ZA, RISE, ZT, -0.7, 0.0, 'pointed', 12)
            pts = lib.arch_outline(a, b, ZA, RISE, 'pointed', 12)[1:]
            K['green_paint'].ribbon(face, c, pts, 0.12, 0.0, 0.05)
        K['green_paint'].fbox(face, c, u0 - 0.3, u1 + 0.3, ZT, ZT + 0.25, -0.8, 0.12)
    K['plaster_white'].box(-17.4, -17.4, ZT + 0.25, 17.4, 17.4, ZT + 0.5)
    K['plaster_yellow'].box(-17.4, -17.4, ZT + 0.5, 17.4, -17.0, ZT + 1.2)
    K['plaster_yellow'].box(-17.4, 17.0, ZT + 0.5, 17.4, 17.4, ZT + 1.2)
    K['plaster_yellow'].box(-17.4, -17.4, ZT + 0.5, -17.0, 17.4, ZT + 1.2)
    K['plaster_yellow'].box(17.0, -17.4, ZT + 0.5, 17.4, 17.4, ZT + 1.2)
    merlons(K, 'cream_paint', -17.2, -17.2, 17.2, 17.2, ZT + 1.2, 0.4, 0.4, 1.1)
    # ruang salat utama
    ZH = Z0 + 9.6
    t = 0.45
    K['plaster_yellow'].box(-12.5, -12.5, Z0, 12.5, -12.5 + t, ZH)
    K['plaster_yellow'].box(-12.5, 12.5 - t, Z0, 12.5, 12.5, ZH)
    K['plaster_yellow'].box(-12.5, -12.5, Z0, -12.5 + t, 12.5, ZH)
    K['plaster_yellow'].box(12.5 - t, -12.5, Z0, 12.5, 12.5, ZH)
    K['marble'].box(-12.2, -12.2, Z0, 12.2, 12.2, Z0 + 0.2)
    for face, c, u0, u1 in rect_faces(-12.5, -12.5, 12.5, 12.5):
        K['green_paint'].fbox(face, c, u0, u1, Z0, Z0 + 0.9, 0, 0.05)
        K['green_paint'].fbox(face, c, u0, u1, ZH - 0.6, ZH - 0.35, 0, 0.08)
        for k in range(4):
            uc = u0 + (u1 - u0) * (k + 0.5) / 4
            if face == 'S' and abs(uc) < 4:
                continue
            arched_window(K, face, c, uc, Z0 + 1.6, 1.5, 3.6, 1.3, 'green_paint', 'glass', 0.0, 'pointed')
        for k in range(5):
            u = u0 + (u1 - u0) * k / 4
            K['cream_paint'].fbox(face, c, u - 0.3, u + 0.3, Z0, ZH, 0, 0.12)
    K['plaster_white'].box(-12.7, -12.7, ZH, 12.7, 12.7, ZH + 0.45)
    for (a, b, cc, d) in ((-12.7, -12.7, 12.7, -12.35), (-12.7, 12.35, 12.7, 12.7), (-12.7, -12.7, -12.35, 12.7), (12.35, -12.7, 12.7, 12.7)):
        K['plaster_yellow'].box(a, b, ZH + 0.45, cc, d, ZH + 1.25)
    merlons(K, 'cream_paint', -12.55, -12.55, 12.55, 12.55, ZH + 1.25, 0.4, 0.4, 1.05)
    # tambur segi delapan + kubah utama
    ZD = ZH + 0.45
    octagon_prism(K, 'plaster_yellow', 0, 0, ZD, ZD + 4.6, 6.6)
    for i in range(8):
        a = 2 * PI * (i + 0.5) / 8
        x, y = 6.45 * math.cos(a), 6.45 * math.sin(a)
        K['glass'].boxr(x, y, ZD + 1.0, 1.5, 0.3, ZD + 3.3, a + PI / 2)
        K['green_paint'].boxr(x * 1.005, y * 1.005, ZD + 3.3, 1.9, 0.32, ZD + 3.6, a + PI / 2)
        xa, ya = 6.75 * math.cos(2 * PI * i / 8), 6.75 * math.sin(2 * PI * i / 8)
        K['cream_paint'].boxr(xa, ya, ZD, 0.45, 0.45, ZD + 4.6, 2 * PI * i / 8)
    K['green_paint'].ring(0, 0, ZD + 4.35, ZD + 4.75, 0.01, 7.05, 8)
    onion(K, 'mosque_dome', 0, 0, ZD + 4.75, 6.7, 9.4, 40, neck=0.93, bulge=1.06)
    finial(K, 0, 0, ZD + 4.75 + 9.3, 1.7)
    # empat kubah sudut ruang utama
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 10.3, sy * 10.3
            octagon_prism(K, 'plaster_yellow', cx, cy, ZD, ZD + 2.6, 2.0)
            drum_windows(K, 'glass', cx, cy, ZD + 0.6, 1.4, 2.01, 8, 0.9)
            K['green_paint'].ring(cx, cy, ZD + 2.4, ZD + 2.7, 0.01, 2.2, 8)
            onion(K, 'mosque_dome', cx, cy, ZD + 2.7, 2.05, 3.6, 28)
            finial(K, cx, cy, ZD + 2.7 + 3.55, 0.8)
    # paviliun kubah di atap serambi: 4 sudut + 8 tengah sisi
    zk = ZT + 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            kiosk(K, sx * 15.9, sy * 15.9, zk, 1.15, 1.8, 2.2)
    for v in (-7.0, 7.0):
        kiosk(K, v, -15.9, zk, 0.95, 1.6, 1.9)
        kiosk(K, v, 15.9, zk, 0.95, 1.6, 1.9)
        kiosk(K, -15.9, v, zk, 0.95, 1.6, 1.9)
        kiosk(K, 15.9, v, zk, 0.95, 1.6, 1.9)
    # mihrab menonjol di belakang
    K['plaster_yellow'].box(-3.2, 12.5, Z0, 3.2, 17.8, Z0 + 7.5)
    K['green_paint'].box(-3.35, 12.5, Z0 + 7.2, 3.35, 17.95, Z0 + 7.6)
    octagon_prism(K, 'plaster_yellow', 0, 15.2, Z0 + 7.6, Z0 + 9.0, 1.7)
    onion(K, 'mosque_dome', 0, 15.2, Z0 + 9.0, 1.75, 3.0, 28)
    finial(K, 0, 15.2, Z0 + 11.95, 0.7)
    # gerbang depan (iwan) dengan dua menara kecil
    K['plaster_yellow'].box(-4.6, -19.6, Z0, 4.6, -15.4, Z0 + 12.2)
    K['green_paint'].box(-4.75, -19.75, Z0 + 11.4, 4.75, -15.25, Z0 + 11.8)
    merlons(K, 'cream_paint', -4.5, -19.5, 4.5, -15.5, Z0 + 12.2, 0.45, 0.4, 0.9)
    pts = [(-2.6, Z0)] + lib.arch_outline(-2.6, 2.6, Z0 + 6.6, 3.0, 'pointed', 18)[1:] + [(2.6, Z0)]
    K['green_dark'].panel('S', -19.6, pts, -0.6, -0.55)
    rim = [(-2.6, Z0)] + lib.arch_outline(-2.6, 2.6, Z0 + 6.6, 3.0, 'pointed', 18)[1:] + [(2.6, Z0)]
    K['green_paint'].ribbon('S', -19.6, rim, 0.45, -0.05, 0.12)
    K['cream_paint'].fbox('S', -19.6, -3.4, 3.4, Z0 + 10.0, Z0 + 10.6, 0, 0.1)
    for k in range(9):
        u = -3.0 + 0.75 * k
        K['gold'].fbox('S', -19.6, u - 0.18, u + 0.18, Z0 + 10.1, Z0 + 10.5, 0.1, 0.13)
    G['malay_door'](K, 'S', -16.0, 0.0, Z0 + 0.15, 2.4, 3.6, 0.0, body='green_dark', orn='carve', back='shadow', frame='green_paint', transom=False)
    for sx in (-1, 1):
        cx = sx * 5.0
        octagon_prism(K, 'plaster_yellow', cx, -19.0, Z0, Z0 + 13.6, 0.8)
        for zz in (Z0 + 4.0, Z0 + 8.0, Z0 + 12.0):
            K['green_paint'].ring(cx, -19.0, zz, zz + 0.25, 0.01, 0.92, 8)
        onion(K, 'mosque_dome', cx, -19.0, Z0 + 13.6, 0.9, 1.9, 20)
        finial(K, cx, -19.0, Z0 + 15.45, 0.5)
    # menara 60 m di halaman depan
    mx, my = 0.0, -29.0
    K['plaster_yellow'].box(mx - 2.2, my - 2.2, Z0, mx + 2.2, my + 2.2, Z0 + 9.0)
    for face, c, u0, u1 in rect_faces(mx - 2.2, my - 2.2, mx + 2.2, my + 2.2):
        K['green_paint'].fbox(face, c, u0, u0 + 0.3, Z0, Z0 + 9.0, 0, 0.06)
        K['green_paint'].fbox(face, c, u1 - 0.3, u1, Z0, Z0 + 9.0, 0, 0.06)
        arched_window(K, face, c, (u0 + u1) / 2, Z0 + 3.0, 0.9, 2.6, 0.8, 'green_paint', 'glass', 0.0, 'pointed')
    K['green_paint'].box(mx - 2.4, my - 2.4, Z0 + 9.0, mx + 2.4, my + 2.4, Z0 + 9.4)
    shafts = [(Z0 + 9.4, Z0 + 23.0, 1.85, 1.7, 2.7), (Z0 + 23.0, Z0 + 38.0, 1.55, 1.42, 2.35), (Z0 + 38.0, Z0 + 49.0, 1.3, 1.2, 2.0)]
    for (za, zb, r0, r1, rb) in shafts:
        octagon_prism(K, 'plaster_yellow', mx, my, za, zb, r0, r1)
        for zz in (za + (zb - za) * 0.33, za + (zb - za) * 0.66):
            drum_windows(K, 'glass', mx, my, zz, 1.0, r0 * 0.98, 8, 0.35)
        K['plaster_white'].lathe(mx, my, [(r1, zb - 0.7), (rb, zb), (rb, zb + 0.25), (r1 * 0.9, zb + 0.25)], 16)
        K['green_paint'].ring(mx, my, zb + 0.25, zb + 0.35, rb - 0.15, rb, 24)
        K['green_paint'].ring(mx, my, zb + 1.15, zb + 1.25, rb - 0.15, rb, 24)
        for i in range(28):
            a = 2 * PI * i / 28
            K['green_paint'].cyl(mx + (rb - 0.08) * math.cos(a), my + (rb - 0.08) * math.sin(a), zb + 0.25, zb + 1.2, 0.035, 0.035, 5)
    zl = Z0 + 49.25
    for i in range(8):
        a = 2 * PI * i / 8
        K['cream_paint'].cyl(mx + 0.95 * math.cos(a), my + 0.95 * math.sin(a), zl, zl + 2.8, 0.11, 0.1, 8)
    K['plaster_yellow'].lathe(mx, my, [(0.5, zl), (0.5, zl + 2.8)], 8)
    K['green_paint'].ring(mx, my, zl + 2.8, zl + 3.2, 0.01, 1.35, 16)
    onion(K, 'mosque_dome', mx, my, zl + 3.2, 1.2, 2.9, 24)
    finial(K, mx, my, zl + 6.05, 0.9)
    # pagar keliling
    for face, c, u0, u1 in rect_faces(-31, -40, 31, 30):
        segs = [(u0, -3.5), (3.5, u1)] if face == 'S' else [(u0, u1)]
        for (a, b) in segs:
            K['plaster_white'].fbox(face, c, a, b, 0, 0.8, -0.25, 0.0)
            n = max(1, int((b - a) / 3.5))
            for i in range(n + 1):
                u = a + (b - a) * i / n
                K['plaster_yellow'].fbox(face, c, u - 0.3, u + 0.3, 0, 1.5, -0.3, 0.05)
                K['green_paint'].fbox(face, c, u - 0.36, u + 0.36, 1.5, 1.65, -0.36, 0.11)
            for i in range(int((b - a) / 0.18)):
                u = a + 0.09 + i * 0.18
                K['black_paint'].fbox(face, c, u - 0.02, u + 0.02, 0.8, 1.35, -0.14, -0.1)
            K['black_paint'].fbox(face, c, a, b, 1.3, 1.36, -0.15, -0.09)
    for sx in (-1, 1):
        K['plaster_yellow'].box(sx * 3.5 - 0.45, -40.3, 0, sx * 3.5 + 0.45, -39.4, 2.6)
        onion(K, 'mosque_dome', sx * 3.5, -39.85, 2.6, 0.5, 0.9, 16)
    K.emit(C, P)
    return P


# ================================================================== KOMPLEK MAKAM
def nisan(K, x, y, z, s=1.0, key='marble'):
    prof = [(0.16, 0.0), (0.16, 0.1), (0.12, 0.14), (0.105, 0.52), (0.14, 0.58), (0.135, 0.66),
            (0.09, 0.74), (0.105, 0.82), (0.07, 0.94), (0.035, 1.02), (0.01, 1.06)]
    K[key].lathe(x, y, [(r * s, z + h * s) for r, h in prof], 8)


def grave(K, x, y, z=0.0, L=2.1, W=0.9, s=1.0, royal=False):
    if royal:
        K['marble'].box(x - W / 2 - 0.3, y - L / 2 - 0.3, z, x + W / 2 + 0.3, y + L / 2 + 0.3, z + 0.25)
        K['marble'].box(x - W / 2 - 0.15, y - L / 2 - 0.15, z + 0.25, x + W / 2 + 0.15, y + L / 2 + 0.15, z + 0.45)
        z += 0.45
    K['marble'].box(x - W / 2, y - L / 2, z, x + W / 2, y + L / 2, z + 0.32 * s)
    K['stone_grey'].box(x - W / 2 + 0.08, y - L / 2 + 0.08, z + 0.32 * s, x + W / 2 - 0.08, y + L / 2 - 0.08, z + 0.36 * s)
    nisan(K, x, y - L / 2 + 0.22, z + 0.32 * s, s)
    nisan(K, x, y + L / 2 - 0.22, z + 0.32 * s, s * 0.9)


def build_makam(coll):
    C, P = _root('Komplek_Makam', coll)
    K = Kit('MK')
    X0, Y0, X1, Y1 = -18, -14, 18, 14
    K['paving'].box(-1.5, Y0, 0, 1.5, 0, 0.04)
    K['paving'].box(-14, -1.5, 0, 14, 1.0, 0.04)
    for face, c, u0, u1 in rect_faces(X0, Y0, X1, Y1):
        segs = [(u0, -1.6), (1.6, u1)] if face == 'S' else [(u0, u1)]
        for (a, b) in segs:
            K['plaster_white'].fbox(face, c, a, b, 0, 1.0, -0.3, 0.0)
            K['green_paint'].fbox(face, c, a, b, 1.0, 1.08, -0.34, 0.04)
            n = max(1, int((b - a) / 4.0))
            for i in range(n + 1):
                u = a + (b - a) * i / n
                K['plaster_yellow'].fbox(face, c, u - 0.25, u + 0.25, 0, 1.5, -0.32, 0.03)
                K['green_paint'].fbox(face, c, u - 0.3, u + 0.3, 1.5, 1.6, -0.36, 0.06)
    for sx in (-1, 1):
        K['plaster_yellow'].box(sx * 1.6 - 0.35, Y0 - 0.35, 0, sx * 1.6 + 0.35, Y0 + 0.35, 2.4)
        lib.onion(K, 'mosque_dome', sx * 1.6, Y0, 2.4, 0.36, 0.7, 16)
    # cungkup makam sultan
    K['marble'].box(-7.2, 2.0, 0, 7.2, 11.0, 0.55)
    for i in range(3):
        K['marble'].box(-1.5, 2.0 - 0.35 * (i + 1), 0, 1.5, 2.0 - 0.35 * i, 0.55 - 0.18 * (i + 1))
    posts = [(-6.6, 2.6), (-2.2, 2.6), (2.2, 2.6), (6.6, 2.6), (-6.6, 10.4), (-2.2, 10.4), (2.2, 10.4), (6.6, 10.4), (-6.6, 6.5), (6.6, 6.5)]
    for (x, y) in posts:
        K['green_paint'].box(x - 0.14, y - 0.14, 0.55, x + 0.14, y + 0.14, 3.9)
        K['yel'].box(x - 0.2, y - 0.2, 0.55, x + 0.2, y + 0.2, 0.85)
    K['green_paint'].box(-6.8, 2.4, 3.75, 6.8, 10.6, 3.95)
    K['ds_roof'].hip(-6.6, 2.6, 6.6, 10.4, 3.9, 1.7, 0.8)
    G['eave_dress'](K, -6.6, 2.6, 6.6, 10.4, 3.9, 0.8)
    K['green_paint'].frustum(0, 6.5, 5.15, 6.2, 3.6, 5.6, 6.2, 3.6)
    K['ds_roof'].hip(-2.9, 4.9, 2.9, 8.1, 5.6, 1.4, 0.35)
    finial(K, 0, 6.5, 7.0, 0.7)
    for (u, sgn) in ((2.4, -1),):
        K['yellow_cloth'].box(-6.4, 2.75, 3.3, 6.4, 2.8, 3.75)
        K['yellow_cloth'].box(-6.4, 10.2, 3.3, 6.4, 10.25, 3.75)
    for i, x in enumerate((-4.0, 0.0, 4.0)):
        grave(K, x, 6.5, 0.55, 2.5, 1.15, 1.25, royal=True)
    # makam kerabat
    random.seed(5)
    for row, y in enumerate((-11.5, -8.5, -5.5, -2.6)):
        for x in [v for v in (-15.5, -13.0, -10.5, -8.0, -5.5, -3.0, 3.0, 5.5, 8.0, 10.5, 13.0, 15.5)]:
            if row == 3 and abs(x) < 4:
                continue
            if random.random() < 0.15:
                continue
            grave(K, x, y, 0.0, random.uniform(1.8, 2.2), random.uniform(0.75, 0.95), random.uniform(0.8, 1.05))
    for y in (4.0, 8.0, 12.0):
        for x in (-15.5, -12.5, -9.8, 9.8, 12.5, 15.5):
            grave(K, x, y, 0.0, 2.0, 0.85, 0.95)
    K.emit(C, P)
    V = G['new_coll']('Makam_Pohon', C)
    trees = G['bush_meshes']()
    for (x, y) in ((-16.5, -6.8), (16.5, -6.8), (-16.5, 1.0), (16.5, 1.0), (-9.0, 12.8), (9.0, 12.8)):
        G['place'](trees[0], V, x, y, random.uniform(0, 6.28), 1.6, 'Kamboja')
    return P


# ================================================================== SEKOLAH JAM'IYAH MAHMUDIYAH
def build_jamiyah(coll):
    C, P = _root('Jamiyah_Mahmudiyah', coll)
    K = Kit('JM')
    X0, X1 = -28.0, 28.0
    YF, YB = 0.0, 9.5            # badan utama
    YV = -2.8                    # tepi serambi
    PL, F1, F2 = 0.6, 4.2, 7.6
    K['mas'].box(X0 - 0.3, YV - 0.3, 0, X1 + 0.3, YB + 0.3, PL)
    K['plaster_cream'].box(X0, YF, PL, X1, YF + 0.3, F1)
    K['plaster_cream'].box(X0, YB - 0.3, PL, X1, YB, F1)
    K['plaster_cream'].box(X0, YF, PL, X0 + 0.3, YB, F1)
    K['plaster_cream'].box(X1 - 0.3, YF, PL, X1, YB, F1)
    K['floor'].box(X0 - 0.2, YV - 0.2, F1, X1 + 0.2, YB + 0.2, F1 + 0.25)
    K['wood_cream'].box(X0, YF, F1 + 0.25, X1, YF + 0.2, F2)
    K['wood_cream'].box(X0, YB - 0.2, F1 + 0.25, X1, YB, F2)
    K['wood_cream'].box(X0, YF, F1 + 0.25, X0 + 0.2, YB, F2)
    K['wood_cream'].box(X1 - 0.2, YF, F1 + 0.25, X1, YB, F2)
    K['floor'].box(X0, YV, PL, X1, YF, PL + 0.08)
    bays = 16
    st = (X1 - X0) / bays
    for i in range(bays + 1):
        x = X0 + st * i
        K['cream_paint'].box(x - 0.13, YV + 0.05, PL, x + 0.13, YV + 0.31, F1)
        K['cream_paint'].box(x - 0.11, YV + 0.07, F1 + 0.25, x + 0.11, YV + 0.29, F2)
        K['teal'].box(x - 0.16, YV + 0.02, F1 - 0.35, x + 0.16, YV + 0.34, F1 - 0.2)
    for i in range(bays):
        a, b = X0 + st * i + 0.13, X0 + st * (i + 1) - 0.13
        uc = (a + b) / 2
        lattice_x(K, 'cream_paint', 'S', YV + 0.18, a, b, F1 + 0.3, F1 + 1.2, 0.0, 0.42, 0.045)
        lattice_x(K, 'cream_paint', 'S', YV + 0.18, a, b, F2 - 0.65, F2 - 0.12, 0.0, 0.3, 0.035)
        lattice_x(K, 'cream_paint', 'S', YV + 0.18, a, b, F1 - 0.9, F1 - 0.4, 0.0, 0.3, 0.035)
        if i % 2 == 0:
            lattice_x(K, 'cream_paint', 'S', YV + 0.18, a, b, PL + 0.1, PL + 0.95, 0.0, 0.42, 0.04)
        # jendela/pintu di dinding dalam
        for (z0, h) in ((PL + 0.4, 2.7), (F1 + 0.65, 2.4)):
            K['teal'].fbox('S', YF, uc - 0.75, uc + 0.75, z0 - 0.1, z0 + h + 0.1, 0, 0.06)
            K['glass'].fbox('S', YF, uc - 0.62, uc + 0.62, z0, z0 + h, 0.06, 0.08)
            K['cream_paint'].fbox('S', YF, uc - 0.03, uc + 0.03, z0, z0 + h, 0.08, 0.11)
            K['cream_paint'].fbox('S', YF, uc - 0.62, uc + 0.62, z0 + h * 0.7, z0 + h * 0.7 + 0.05, 0.08, 0.11)
        for (z0, h) in ((PL + 0.9, 2.0), (F1 + 0.9, 2.0)):
            K['teal'].fbox('N', YB, uc - 0.6, uc + 0.6, z0, z0 + h, 0, 0.06)
    for face, c in (('W', X0), ('E', X1)):
        for yc in (2.5, 7.0):
            for (z0, h) in ((PL + 0.9, 2.0), (F1 + 0.9, 2.0)):
                K['teal'].fbox(face, c, yc - 0.6, yc + 0.6, z0, z0 + h, 0, 0.06)
    # atap utama + lis toska
    K['da_roof'].hip(X0, YV, X1, YB, F2, 3.2, 0.9)
    for face, cc, u0, u1 in rect_faces(X0 - 0.9, YV - 0.9, X1 + 0.9, YB + 0.9):
        K['teal'].fbox(face, cc, u0, u1, F2 - 0.3, F2 + 0.02, -0.05, 0.04)
    # lima gevel hias di lereng depan
    for xg in (-20.0, -10.0, 10.0, 20.0):
        K['da_roof'].gable_y(xg - 2.0, YV - 1.0, xg + 2.0, YF + 3.0, F2 - 0.1, 2.4)
        K['cream_paint'].panel('S', YV - 1.0, [(xg - 1.85, F2 - 0.05), (xg + 1.85, F2 - 0.05), (xg, F2 + 2.2)], 0.0, 0.06)
        K['teal'].ribbon('S', YV - 1.0, [(xg - 2.1, F2 - 0.15), (xg, F2 + 2.45), (xg + 2.1, F2 - 0.15)], 0.22, -0.02, 0.12)
        lattice_x(K, 'teal', 'S', YV - 1.0, xg - 1.2, xg + 1.2, F2 + 0.15, F2 + 0.75, 0.06, 0.3, 0.03)
    # bagian tengah menonjol dengan gevel besar
    K['wood_cream'].box(-4.5, YV - 2.6, F1 + 0.25, 4.5, YV, F2 + 0.3)
    K['plaster_cream'].box(-4.5, YV - 2.6, PL, 4.5, YV - 2.3, F1)
    for x in (-4.3, -1.5, 1.5, 4.3):
        K['cream_paint'].box(x - 0.18, YV - 2.6, PL, x + 0.18, YV - 2.25, F1)
    K['floor'].box(-4.6, YV - 2.7, F1, 4.6, YV, F1 + 0.25)
    K['plaster_cream'].box(-4.6, YV - 2.7, PL, -4.3, YV, F1)
    K['plaster_cream'].box(4.3, YV - 2.7, PL, 4.6, YV, F1)
    K['da_roof'].gable_y(-5.4, YV - 3.6, 5.4, YF + 4.0, F2 + 0.2, 3.6)
    K['cream_paint'].panel('S', YV - 3.6, [(-5.2, F2 + 0.25), (5.2, F2 + 0.25), (0, F2 + 3.6)], 0.0, 0.06)
    K['teal'].ribbon('S', YV - 3.6, [(-5.6, F2 + 0.1), (0, F2 + 3.95), (5.6, F2 + 0.1)], 0.3, -0.03, 0.14)
    lattice_x(K, 'teal', 'S', YV - 3.6, -3.0, 3.0, F2 + 0.5, F2 + 1.4, 0.06, 0.35, 0.035)
    for k in (-2.2, 0.0, 2.2):
        arched_window(K, 'S', YV - 2.6, k, F1 + 0.8, 1.2, 1.9, 0.55, 'teal', 'glass', 0.0, 'round', 'cream_paint')
    G['malay_door'](K, 'S', YV - 2.3, 0.0, PL, 1.8, 2.5, 0.0, body='teal', orn='cream_paint', back='shadow', frame='cream_paint', transom=True)
    G['stair_y'](K, -1.6, 1.6, YV - 2.7, PL, -1, 0.15, 0.3, 'mas')
    # papan nama + tiang bendera
    K['wood_dark'].box(-2.5, YV - 9.0, 0, -2.35, YV - 8.85, 2.2)
    K['wood_dark'].box(2.35, YV - 9.0, 0, 2.5, YV - 8.85, 2.2)
    K['green_dark'].box(-2.6, YV - 9.05, 1.5, 2.6, YV - 8.8, 2.4)
    K['lamp_post'].cyl(-8, YV - 8, 0, 9.0, 0.06, 0.04, 8)
    K['red_lacq'].box(-7.95, YV - 8.02, 7.6, -6.6, YV - 7.98, 8.5)
    K['white'].box(-7.95, YV - 8.02, 7.15, -6.6, YV - 7.98, 7.6)
    K.emit(C, P)
    lib.text_mesh("JAM'IYAH MAHMUDIYAH", 0.32, (0, YV - 9.1, 1.78), 0.0, C, 'carve', 0.02)
    return P


# ================================================================== KOLAM PEMANDIAN
def frame_ring(K, key, h_out, h_in, z0, z1, cx=0.0, cy=0.0):
    K[key].box(cx - h_out, cy - h_out, z0, cx + h_out, cy - h_in, z1)
    K[key].box(cx - h_out, cy + h_in, z0, cx + h_out, cy + h_out, z1)
    K[key].box(cx - h_out, cy - h_in, z0, cx - h_in, cy + h_in, z1)
    K[key].box(cx + h_in, cy - h_in, z0, cx + h_out, cy + h_in, z1)


def build_kolam(coll):
    C, P = _root('Kolam_Pemandian', coll)
    K = Kit('KP')
    # tanah sekitar (bingkai) dan bibir kolam
    frame_ring(K, 'grass', 46.0, 25.5, -2.4, 0.0)
    frame_ring(K, 'stone_grey', 25.5, 24.5, -2.4, 0.35)
    steps = [(24.5, 23.7, 0.0), (23.7, 22.9, -0.4), (22.9, 22.1, -0.8), (22.1, 21.3, -1.2)]
    for (ho, hi, zt) in steps:
        frame_ring(K, 'stone_grey', ho, hi, -2.4, zt)
    K['stone_grey'].box(-21.3, -21.3, -2.45, 21.3, 21.3, -2.2)
    K['water'].box(-24.45, -24.45, -1.0, 24.45, 24.45, -0.98)
    # pulau dan gubuk berpagar di tengah
    K['stone_grey'].box(-3.6, -3.6, -2.2, 3.6, 3.6, 0.15)
    K['floor'].box(-2.4, -2.4, 0.15, 2.4, 2.4, 0.35)
    for x in (-2.1, 2.1):
        for y in (-2.1, 2.1):
            K['green_paint'].box(x - 0.12, y - 0.12, 0.35, x + 0.12, y + 0.12, 2.9)
    K['ds_roof'].hip(-2.2, -2.2, 2.2, 2.2, 2.85, 1.7, 0.6)
    G['eave_dress'](K, -2.2, -2.2, 2.2, 2.2, 2.85, 0.6)
    finial(K, 0, 0, 4.5, 0.5, crescent=False)
    for (a, b, cc, d) in ((-3.4, -3.4, 3.4, -3.4), (-3.4, 3.4, 3.4, 3.4), (-3.4, -3.4, -3.4, 3.4), (3.4, -3.4, 3.4, 3.4)):
        if b == 3.4 and d == 3.4:
            balustrade_line(K, 'yel', -3.4, 3.4, -0.8, 3.4, 0.15, 0.8, 0.2, 'green_paint', 0.05)
            balustrade_line(K, 'yel', 0.8, 3.4, 3.4, 3.4, 0.15, 0.8, 0.2, 'green_paint', 0.05)
            continue
        balustrade_line(K, 'yel', a, b, cc, d, 0.15, 0.8, 0.2, 'green_paint', 0.05)
    # titian kayu ke pulau
    K['wood_dark'].box(-0.75, 3.6, -0.55, 0.75, 21.3, -0.4)
    for y in range(5, 22, 3):
        for x in (-0.7, 0.7):
            K['wood_dark'].box(x - 0.08, y - 0.08, -2.2, x + 0.08, y + 0.08, -0.4)
    balustrade_line(K, 'wood_dark', -0.75, 3.6, -0.75, 21.3, -0.4, 0.85, 1.5, 'wood_dark', 0.07)
    balustrade_line(K, 'wood_dark', 0.75, 3.6, 0.75, 21.3, -0.4, 0.85, 1.5, 'wood_dark', 0.07)
    # saluran masuk + pipa tembaga di sisi timur
    K['stone_grey'].box(24.5, -1.2, -1.0, 46.0, -0.8, 0.2)
    K['stone_grey'].box(24.5, 0.8, -1.0, 46.0, 1.2, 0.2)
    K['stone_grey'].box(24.5, -0.8, -1.05, 46.0, 0.8, -0.85)
    K['water'].box(25.0, -0.8, -0.6, 46.0, 0.8, -0.58)
    from mathutils import Vector
    pipe = G['tube']
    pipe(K['copper'], (25.5, 0, -0.45), (23.2, 0, -0.45), 0.18, 0.18, 12)
    pipe(K['copper'], (23.2, 0, -0.45), (22.6, 0, -0.75), 0.16, 0.12, 12)
    # balai mandi di sisi utara
    by0 = 29.0
    K['mas'].box(-7.5, by0, 0, 7.5, by0 + 7.0, 0.6)
    K['ds_wall'].box(-7.0, by0 + 0.5, 0.6, 7.0, by0 + 6.5, 3.6)
    for face, c, u0, u1 in rect_faces(-7.0, by0 + 0.5, 7.0, by0 + 6.5):
        K['yel'].fbox(face, c, u0, u1, 3.2, 3.5, 0, 0.04)
        G['kerawang_strip'](K, face, c, u0 + 0.1, u1 - 0.1, 3.35, 0.22, 0.04)
    for uc in (-4.5, -1.5, 1.5, 4.5):
        G['window_ds'](K, 'S', by0 + 0.5, uc, 1.2, 1.2, 1.7)
    K['ds_roof'].hip(-7.0, by0 + 0.5, 7.0, by0 + 6.5, 3.5, 2.6, 0.8)
    G['eave_dress'](K, -7.0, by0 + 0.5, 7.0, by0 + 6.5, 3.5, 0.8)
    # pagar keliling dan gerbang
    for face, c, u0, u1 in rect_faces(-44, -44, 44, 44):
        segs = [(u0, -2.5), (2.5, u1)] if face == 'N' else [(u0, u1)]
        for (a, b) in segs:
            K['plaster_white'].fbox(face, c, a, b, 0, 1.2, -0.25, 0.0)
            n = max(1, int((b - a) / 5))
            for i in range(n + 1):
                u = a + (b - a) * i / n
                K['plaster_yellow'].fbox(face, c, u - 0.28, u + 0.28, 0, 1.6, -0.3, 0.05)
    for sx in (-1, 1):
        K['plaster_yellow'].box(sx * 2.5 - 0.5, 43.6, 0, sx * 2.5 + 0.5, 44.6, 2.8)
        K['green_paint'].box(sx * 2.5 - 0.6, 43.5, 2.8, sx * 2.5 + 0.6, 44.7, 3.0)
    K.emit(C, P)
    V = G['new_coll']('Kolam_Pohon', C)
    palms = G['palm_meshes']()
    random.seed(9)
    for i in range(16):
        a = 2 * PI * (i + 0.5) / 16
        r = 34.0
        G['place'](palms[i % 3], V, r * math.cos(a), r * math.sin(a), random.uniform(0, 6.28), random.uniform(0.85, 1.05))
    return P
