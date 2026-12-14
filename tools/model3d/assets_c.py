# -*- coding: utf-8 -*-
"""Aset 3D bagian C (revisi 14 Des 2026):
- Komplek Masjid Azizi: halaman marmer 60 x 70 m, gedung utama bersilang lebih tinggi, menara di sudut
  timur laut, serambi barat beratap hitam melengkung, Balai Pustaka Tengku Amir Hamzah di timur, lapangan
  hijau di depan (utara).
- Gedung Kerapatan (Museum Daerah) sesuai bentuk sekarang: blok tengah dua lantai berveranda, tambur dan
  kubah biru tua, sayap beratap perisai, paviliun Melayu terbuka di pintu utama.
- Komplek Pertokoan Lama: dua deret ruko berhadapan di kiri-kanan jalan, Tepekong Tua, dermaga.
Muka bangunan menghadap -Y (lokal)."""
import math, random
import lib
from lib import G, Kit, PI, arch_panel2, arched_window, onion, finial, octagon_prism, drum_windows, balustrade_line, lattice_x
from assets_a import _root, merlons, kiosk
import assets_b as B

rect_faces = G['rect_faces']

lib.WEBMAT.update({
    'orange_trim': (None, 1, '#d4772c', 0.6, 0, False),
    'roof_black': ('rooftile', 2.0, '#3a3d42', 0.55, 0.1, True),
    'navy_dome': (None, 1, '#2b3650', 0.35, 0.2, False),
    'red_door': ('planks', 1.2, '#7a1f22', 0.7, 0, True),
    'tile_blue': (None, 1, '#2f8a8e', 0.4, 0, False),
    'sack': (None, 1, '#cbb68c', 0.95, 0, False),
    'basket': ('planks', 0.6, '#a57d45', 0.9, 0, True),
    'crate': ('planks', 0.8, '#9b7a4e', 0.9, 0, True),
    'laterite': ('dirt', 3.0, '#d9a77c', 0.95, 0, True),
})
lib.SMOOTH_KEYS.add('navy_dome')


def bell_hip(K, key, x0, y0, x1, y1, z0, h, over=0.6, n=7, power=1.7):
    """Atap perisai melengkung cekung (landai di tritisan, curam di bubungan)."""
    x0 -= over; y0 -= over; x1 += over; y1 += over
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hd = (x1 - x0) / 2, (y1 - y0) / 2
    m = min(hw, hd)
    rings = []
    for k in range(n + 1):
        t = k / n
        ins = m * t
        z = z0 + h * (t ** power)
        rings.append([(cx - hw + ins, cy - hd + ins, z), (cx + hw - ins, cy - hd + ins, z),
                      (cx + hw - ins, cy + hd - ins, z), (cx - hw + ins, cy + hd - ins, z)])
    v, f = [], []
    for r in rings:
        v += r
    for k in range(n):
        a, b = 4 * k, 4 * (k + 1)
        for i in range(4):
            j = (i + 1) % 4
            f.append((a + i, a + j, b + j, b + i))
    f.append((0, 3, 2, 1))
    K[key].add(v, f)


def pyramid_dome(K, key, cx, cy, zb, r, h, n=8):
    """Atap kubah kecil berbentuk lonceng segi delapan (seperti di atas serambi)."""
    prof = [(r * 1.08, zb), (r * 1.0, zb + h * 0.12), (r * 0.78, zb + h * 0.42), (r * 0.42, zb + h * 0.72), (r * 0.12, zb + h * 0.92), (0.02, zb + h)]
    K[key].lathe(cx, cy, prof, n)


# =========================================================================== MASJID AZIZI (komplek)
def build_masjid_azizi(coll):
    C, P = _root('Masjid_Azizi', coll)
    K = Kit('MA')
    Z0 = 0.6
    # sumbu lokal: -y = utara (muka), +x = barat, -x = timur
    CX = 5.0  # pusat gedung utama, sedikit ke barat dari pusat halaman
    # ---------------- halaman dan pagar
    K['marble'].box(-30, -35, 0, 30, 35, 0.12)
    for face, c, u0, u1 in rect_faces(-30.5, -35.5, 30.5, 35.5):
        gaps = {'S': [(-4.0 + CX, 4.0 + CX)], 'W': [(-3.5, 3.5)]}.get(face, [])
        segs, a = [], u0
        for g0, g1 in sorted(gaps):
            segs.append((a, g0)); a = g1
        segs.append((a, u1))
        for (a, b) in segs:
            K['plaster_yellow'].fbox(face, c, a, b, 0, 0.75, -0.22, 0.0)
            n = max(1, int((b - a) / 3.2))
            for i in range(n + 1):
                u = a + (b - a) * i / n
                K['plaster_yellow'].fbox(face, c, u - 0.28, u + 0.28, 0, 1.55, -0.28, 0.06)
                K['green_paint'].fbox(face, c, u - 0.34, u + 0.34, 1.55, 1.68, -0.34, 0.12)
                K['plaster_yellow'].fbox(face, c, u - 0.12, u + 0.12, 1.68, 2.05, -0.16, -0.0)
            for i in range(int((b - a) / 0.2)):
                u = a + 0.1 + i * 0.2
                K['green_paint'].fbox(face, c, u - 0.022, u + 0.022, 0.75, 1.3, -0.13, -0.09)
            K['green_paint'].fbox(face, c, a, b, 1.28, 1.34, -0.14, -0.08)
    for sx in (-1, 1):  # tiang gerbang utara
        x = CX + sx * 4.3
        K['plaster_yellow'].box(x - 0.55, -36.1, 0, x + 0.55, -35.0, 3.2)
        K['green_paint'].box(x - 0.65, -36.2, 3.2, x + 0.65, -34.9, 3.4)
        onion(K, 'mosque_dome', x, -35.55, 3.4, 0.55, 1.1, 16)
        finial(K, x, -35.55, 4.45, 0.45)
    # ---------------- gedung utama: ruang salat 25 x 25 m dengan empat lengan
    HX0, HX1, HY0, HY1 = CX - 12.5, CX + 12.5, -12.5, 12.5
    ZW = Z0 + 13.0     # puncak dinding ruang salat
    K['marble'].box(CX - 19, -20, 0.12, CX + 19, 20, Z0)
    t = 0.5
    for (a, b, c2, d) in ((HX0, HY0, HX1, HY0 + t), (HX0, HY1 - t, HX1, HY1), (HX0, HY0, HX0 + t, HY1), (HX1 - t, HY0, HX1, HY1)):
        K['plaster_yellow'].box(a, b, Z0, c2, d, ZW)
    for face, c, u0, u1 in rect_faces(HX0, HY0, HX1, HY1):
        K['green_paint'].fbox(face, c, u0, u1, Z0, Z0 + 1.0, 0, 0.05)
        for zz in (Z0 + 7.4, ZW - 0.7):
            K['green_paint'].fbox(face, c, u0, u1, zz, zz + 0.3, 0, 0.1)
        K['tile_blue'].fbox(face, c, u0 + 6, u1 - 6, ZW - 1.9, ZW - 1.0, 0, 0.04)
        for k in range(3):
            uc = (u0 + 6.5) + (u1 - u0 - 13) * k / 2
            arched_window(K, face, c, uc, Z0 + 8.2, 1.4, 3.0, 1.1, 'green_paint', 'glass', 0.0, 'pointed')
    K['plaster_white'].box(HX0 - 0.3, HY0 - 0.3, ZW, HX1 + 0.3, HY1 + 0.3, ZW + 0.4)
    merlons(K, 'plaster_yellow', HX0, HY0, HX1, HY1, ZW + 0.4, 0.7, 0.45, 1.2)
    # ---------------- lengan utara (serambi depan) dengan deret lengkung dan lima kubah kecil
    def arcade_arm(ax0, ay0, ax1, ay1, face_out, nb):
        K['marble'].box(ax0, ay0, Z0, ax1, ay1, Z0 + 0.12)
        ZA, RISE, ZT = Z0 + 4.2, 1.9, Z0 + 7.0
        for face, c, u0, u1 in rect_faces(ax0, ay0, ax1, ay1):
            if face not in face_out:
                continue
            n = nb if face == face_out[0] else max(2, round((u1 - u0) / 2.6))
            for i in range(n + 1):
                u = u0 + (u1 - u0) * i / n
                K['green_paint'].fbox(face, c, u - 0.22, u + 0.22, Z0, ZT, -0.5, -0.06)
                K['plaster_yellow'].fbox(face, c, u - 0.36, u + 0.36, Z0, Z0 + 0.6, -0.6, 0.04)
            for i in range(n):
                a, b = u0 + (u1 - u0) * i / n + 0.22, u0 + (u1 - u0) * (i + 1) / n - 0.22
                arch_panel2(K['plaster_yellow'], face, c, a, b, ZA, RISE, ZT, -0.6, 0.0, 'pointed', 12)
                K['green_paint'].ribbon(face, c, lib.arch_outline(a, b, ZA, RISE, 'pointed', 12)[1:], 0.14, 0.0, 0.05)
                for kk in range(int((b - a) / 0.16)):
                    uu = a + 0.08 + kk * 0.16
                    K['white'].fbox(face, c, uu - 0.02, uu + 0.02, Z0 + 0.15, Z0 + 1.0, -0.35, -0.3)
                K['white'].fbox(face, c, a, b, Z0 + 0.95, Z0 + 1.05, -0.38, -0.27)
            K['green_paint'].fbox(face, c, u0 - 0.3, u1 + 0.3, ZT, ZT + 0.3, -0.7, 0.1)
            K['plaster_yellow'].fbox(face, c, u0 - 0.2, u1 + 0.2, ZT + 0.3, ZT + 1.2, -0.3, 0.0)
            for i in range(int((u1 - u0) / 1.4) + 1):
                u = u0 + i * 1.4
                K['gold'].fbox(face, c, u - 0.06, u + 0.06, ZT + 1.2, ZT + 1.55, -0.18, -0.06)
        K['plaster_white'].box(ax0, ay0, ZT, ax1, ay1, ZT + 0.3)
        return ZT
    ZT = arcade_arm(CX - 7.0, -20.0, CX + 7.0, HY0, ['S', 'W', 'E'], 5)
    for k in range(5):
        pyramid_dome(K, 'mosque_dome', CX - 5.6 + 2.8 * k, -18.6, ZT + 0.3, 1.0, 2.0)
        finial(K, CX - 5.6 + 2.8 * k, -18.6, ZT + 2.25, 0.35)
    arcade_arm(CX - 7.0, HY1, CX + 7.0, 20.0, ['N', 'W', 'E'], 5)
    arcade_arm(CX - 19.0, -6.5, HX0, 6.5, ['W', 'S', 'N'], 5)
    for k in range(3):
        pyramid_dome(K, 'mosque_dome', CX - 17.5, -4.5 + 4.5 * k, ZT + 0.3, 0.9, 1.8)
    # pintu utama dan panel kaligrafi pada lengan utara
    G['malay_door'](K, 'S', HY0, CX, Z0 + 0.12, 2.6, 3.8, 0.0, body='green_dark', orn='carve', back='shadow', frame='green_paint', transom=False)
    # ---------------- empat menara sudut dengan kubah bawang besar
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = CX + sx * 11.0, sy * 11.0
            K['plaster_yellow'].box(tx - 3.2, ty - 3.2, Z0, tx + 3.2, ty + 3.2, ZW + 2.6)
            for face, c, u0, u1 in rect_faces(tx - 3.2, ty - 3.2, tx + 3.2, ty + 3.2):
                um = (u0 + u1) / 2
                pts = [(um - 1.5, Z0 + 1.0)] + lib.arch_outline(um - 1.5, um + 1.5, Z0 + 7.0, 1.8, 'pointed', 14)[1:] + [(um + 1.5, Z0 + 1.0)]
                K['green_dark'].panel(face, c, pts, -0.25, -0.2)
                K['green_paint'].ribbon(face, c, pts, 0.3, -0.02, 0.08)
                K['tile_blue'].fbox(face, c, um - 1.6, um + 1.6, Z0 + 9.6, Z0 + 11.2, 0, 0.05)
                K['green_paint'].fbox(face, c, u0, u1, ZW + 1.6, ZW + 1.9, 0, 0.1)
                arched_window(K, face, c, um, ZW - 1.8, 1.0, 2.2, 0.8, 'green_paint', 'glass', 0.0, 'pointed')
            merlons(K, 'plaster_yellow', tx - 3.1, ty - 3.1, tx + 3.1, ty + 3.1, ZW + 2.6, 0.6, 0.4, 1.0)
            zb = ZW + 2.6
            octagon_prism(K, 'plaster_yellow', tx, ty, zb, zb + 3.0, 2.3)
            drum_windows(K, 'glass', tx, ty, zb + 0.7, 1.6, 2.31, 8, 0.9)
            K['green_paint'].ring(tx, ty, zb + 2.8, zb + 3.15, 0.01, 2.5, 8)
            onion(K, 'mosque_dome', tx, ty, zb + 3.15, 2.45, 5.0, 28, neck=0.9, bulge=1.1)
            finial(K, tx, ty, zb + 3.15 + 4.95, 1.0)
    # ---------------- tambur tinggi dan kubah utama (puncak ~39 m)
    ZD = ZW + 0.4
    octagon_prism(K, 'plaster_yellow', CX, 0, ZD, ZD + 4.4, 7.4)
    K['green_paint'].ring(CX, 0, ZD + 4.4, ZD + 4.8, 0.01, 7.7, 8)
    K['tile_blue'].ring(CX, 0, ZD + 4.8, ZD + 5.4, 0.01, 7.45, 8)
    octagon_prism(K, 'plaster_yellow', CX, 0, ZD + 5.4, ZD + 9.8, 7.0)
    for i in range(8):
        a = 2 * PI * (i + 0.5) / 8
        x, y = CX + 6.85 * math.cos(a), 6.85 * math.sin(a)
        K['glass'].boxr(x, y, ZD + 6.3, 1.6, 0.3, ZD + 8.9, a + PI / 2)
        K['green_paint'].boxr(x, y, ZD + 8.9, 2.0, 0.34, ZD + 9.2, a + PI / 2)
        xa, ya = CX + 7.15 * math.cos(2 * PI * i / 8), 7.15 * math.sin(2 * PI * i / 8)
        K['cream_paint'].boxr(xa, ya, ZD + 5.4, 0.5, 0.5, ZD + 9.8, 2 * PI * i / 8)
        K['gold'].cyl(CX + 7.6 * math.cos(2 * PI * i / 8), 7.6 * math.sin(2 * PI * i / 8), ZD + 4.8, ZD + 5.6, 0.08, 0.04, 6)
    K['green_paint'].ring(CX, 0, ZD + 9.7, ZD + 10.15, 0.01, 7.5, 8)
    onion(K, 'mosque_dome', CX, 0, ZD + 10.15, 7.3, 11.5, 44, neck=0.92, bulge=1.05)
    finial(K, CX, 0, ZD + 10.15 + 11.4, 2.6)
    # ---------------- serambi barat: balai terbuka beratap hitam melengkung
    SX0, SX1, SY0, SY1 = CX + 19.0, CX + 34.0, -15.5, 15.5
    K['marble'].box(SX0, SY0, 0.12, SX1, SY1, Z0 + 0.3)
    for i in range(7):
        for x in (SX0 + 0.5, (SX0 + SX1) / 2, SX1 - 0.5):
            y = SY0 + 0.5 + (SY1 - SY0 - 1.0) * i / 6
            K['green_paint'].cyl(x, y, Z0 + 0.3, Z0 + 5.2, 0.2, 0.18, 10)
            K['plaster_yellow'].box(x - 0.3, y - 0.3, Z0 + 0.3, x + 0.3, y + 0.3, Z0 + 0.8)
    for face, c, u0, u1 in rect_faces(SX0, SY0, SX1, SY1):
        if face == 'W':
            continue
        lattice_x(K, 'green_paint', face, c, u0 + 0.6, u1 - 0.6, Z0 + 0.4, Z0 + 1.2, 0.0, 0.3, 0.035)
        K['plaster_yellow'].fbox(face, c, u0 - 0.2, u1 + 0.2, Z0 + 4.6, Z0 + 5.6, 0.0, 0.12)
        lattice_x(K, 'white', face, c, u0, u1, Z0 + 4.75, Z0 + 5.45, 0.12, 0.25, 0.03)
    bell_hip(K, 'roof_black', SX0, SY0, SX1, SY1, Z0 + 5.6, 5.2, 1.2, 8, 1.6)
    for k in range(3):
        y = -9 + 9 * k
        K['plaster_yellow'].box((SX0 + SX1) / 2 - 0.6, y - 0.6, Z0 + 9.6, (SX0 + SX1) / 2 + 0.6, y + 0.6, Z0 + 10.9)
        onion(K, 'mosque_dome', (SX0 + SX1) / 2, y, Z0 + 10.9, 0.7, 1.4, 16)
    # ---------------- menara di sudut timur laut halaman (puncak ~44 m)
    mx, my = -26.5, -30.0
    K['plaster_yellow'].box(mx - 2.6, my - 2.6, 0.12, mx + 2.6, my + 2.6, 10.0)
    for face, c, u0, u1 in rect_faces(mx - 2.6, my - 2.6, mx + 2.6, my + 2.6):
        K['green_paint'].fbox(face, c, u0, u0 + 0.35, 0.12, 10.0, 0, 0.06)
        K['green_paint'].fbox(face, c, u1 - 0.35, u1, 0.12, 10.0, 0, 0.06)
        arched_window(K, face, c, (u0 + u1) / 2, 1.2, 1.2, 2.8, 0.9, 'green_paint', 'green_dark', 0.0, 'pointed')
        arched_window(K, face, c, (u0 + u1) / 2, 6.0, 1.0, 2.2, 0.8, 'green_paint', 'glass', 0.0, 'pointed')
    K['green_paint'].box(mx - 2.85, my - 2.85, 10.0, mx + 2.85, my + 2.85, 10.4)
    tiers = [(10.4, 18.6, 2.15, 2.05, 3.0), (18.6, 26.2, 1.95, 1.85, 2.75), (26.2, 32.8, 1.75, 1.65, 2.5), (32.8, 37.4, 1.55, 1.45, 2.2)]
    for (za, zb, r0, r1, rb) in tiers:
        octagon_prism(K, 'plaster_yellow', mx, my, za, zb, r0, r1)
        K['green_paint'].ring(mx, my, za + (zb - za) * 0.5, za + (zb - za) * 0.5 + 0.25, 0.01, r0 + 0.06, 8)
        drum_windows(K, 'glass', mx, my, za + (zb - za) * 0.15, 1.1, r0 * 0.99, 8, 0.4)
        K['plaster_white'].lathe(mx, my, [(r1, zb - 0.8), (rb, zb), (rb, zb + 0.25), (r1 * 0.9, zb + 0.25)], 16)
        K['green_paint'].ring(mx, my, zb + 0.25, zb + 0.35, rb - 0.15, rb, 24)
        K['green_paint'].ring(mx, my, zb + 1.15, zb + 1.25, rb - 0.15, rb, 24)
        for i in range(24):
            a = 2 * PI * i / 24
            K['green_paint'].cyl(mx + (rb - 0.08) * math.cos(a), my + (rb - 0.08) * math.sin(a), zb + 0.25, zb + 1.2, 0.035, 0.035, 5)
    zl = 37.65
    for i in range(8):
        a = 2 * PI * i / 8
        K['cream_paint'].cyl(mx + 1.0 * math.cos(a), my + 1.0 * math.sin(a), zl, zl + 2.4, 0.11, 0.1, 8)
    K['red_lacq'].cyl(mx, my, zl + 0.5, zl + 1.6, 0.42, 0.42, 12)  # bedug di puncak menara
    K['green_paint'].ring(mx, my, zl + 2.4, zl + 2.75, 0.01, 1.4, 16)
    onion(K, 'mosque_dome', mx, my, zl + 2.75, 1.3, 2.8, 24)
    finial(K, mx, my, zl + 5.5, 0.9)
    # ---------------- Balai Pustaka Tengku Amir Hamzah (timur halaman)
    BX0, BX1, BY0, BY1 = -48.0, -38.0, -13.5, 5.5
    K['mas'].box(BX0 - 0.3, BY0 - 0.3, 0, BX1 + 0.3, BY1 + 0.3, 0.5)
    K['plaster_yellow'].box(BX0 + 0.3, BY0 + 0.3, 0.5, BX1 - 0.3, BY1 - 0.3, 4.6)
    for face, c, u0, u1 in rect_faces(BX0 + 0.3, BY0 + 0.3, BX1 - 0.3, BY1 - 0.3):
        K['green_paint'].fbox(face, c, u0, u1, 0.5, 0.9, 0, 0.05)
        n = max(1, round((u1 - u0) / 2.8))
        for k in range(n):
            uc = u0 + (u1 - u0) * (k + 0.5) / n
            arched_window(K, face, c, uc, 1.2, 1.1, 2.0, 0.8, 'green_paint', 'red_door' if face == 'E' and k == n // 2 else 'glass', 0.0, 'pointed')
        K['green_paint'].fbox(face, c, u0, u1, 4.3, 4.6, 0, 0.08)
    # beranda berlengkung menghadap halaman (sisi barat = +x)
    for i in range(8):
        y = BY0 + 0.4 + (BY1 - BY0 - 0.8) * i / 7
        K['plaster_yellow'].box(BX1 + 1.8, y - 0.25, 0.5, BX1 + 2.3, y + 0.25, 4.4)
    for i in range(7):
        a = BY0 + 0.4 + (BY1 - BY0 - 0.8) * i / 7 + 0.25
        b = BY0 + 0.4 + (BY1 - BY0 - 0.8) * (i + 1) / 7 - 0.25
        arch_panel2(K['plaster_yellow'], 'E', BX1 + 2.3, a, b, 3.0, 1.0, 4.4, -0.5, 0.0, 'pointed', 10)
        K['green_paint'].ribbon('E', BX1 + 2.3, lib.arch_outline(a, b, 3.0, 1.0, 'pointed', 10)[1:], 0.12, 0.0, 0.04)
    K['marble'].box(BX1 - 0.3, BY0, 0.5, BX1 + 2.3, BY1, 0.6)
    K['roof_black'].hip(BX0, BY0, BX1 + 2.3, BY1, 4.6, 2.6, 0.7)
    K['green_paint'].box(BX0 - 0.7, BY0 - 0.7, 4.45, BX1 + 3.0, BY0 - 0.55, 4.65)
    K['plaster_white'].box(BX1 + 3.0, -6.0, 0, BX1 + 3.6, -3.4, 1.4)
    # ---------------- lapangan hijau di depan (utara) dengan jalan setapak
    K['grass'].box(-45, -78, 0, 15, -38, 0.06)
    K['paving'].box(CX - 1.8, -78, 0.06, CX + 1.8, -36, 0.1)
    K['paving'].box(-45, -59.5, 0.06, 15, -56.5, 0.1)
    for (x, y) in ((-40, -74), (-40, -42), (10, -74), (10, -42), (-17, -74), (-17, -42)):
        K['lamp_post'].cyl(x, y, 0.06, 3.4, 0.07, 0.05, 8)
        K['lamp_glass'].sphere(x, y, 3.55, 0.2, 10)
    for (x, y) in ((-30, -66), (-12, -50), (2, -68), (-36, -48), (8, -48), (-22, -70)):
        K['wood_dark'].boxr(x, y, 0.4, 1.8, 0.45, 0.48, 0.3)
        for dx in (-0.7, 0.7):
            K['lamp_post'].boxr(x + dx * math.cos(0.3), y + dx * math.sin(0.3), 0.06, 0.08, 0.4, 0.42, 0.3)
    K.emit(C, P)
    V = G['new_coll']('Masjid_Pohon', C)
    palms = G['palm_meshes']()
    trees = G['tree_meshes']()
    random.seed(9)
    for (x, y) in ((-44, -40), (14, -40), (-44, -77), (14, -77), (-28, -40), (-2, -77)):
        G['place'](palms[random.randint(0, 2)], V, x, y, random.uniform(0, 6.28), 0.95)
    for (x, y) in ((-52, 14), (-52, -22), (-25, -50)):
        G['place'](trees[1], V, x, y, random.uniform(0, 6.28), 0.9, 'Tree')
    return P


# =========================================================================== GEDUNG KERAPATAN (MUSEUM)
def malay_gable_roof(K, key, trim, x0, x1, y0, y1, z0, h, over=0.8, up=1.4, nu=8, nv=12, thick=0.12):
    """Atap pelana Melayu dengan ujung bubungan dan tritisan yang melentik ke atas di kedua ujung pelana."""
    X0, X1 = x0 - over, x1 + over
    Y0, Y1 = y0 - 0.9, y1 + 0.9
    cx = (X0 + X1) / 2
    hw = (X1 - X0) / 2

    def z_at(u, v):
        e = max(0.0, (abs(v - 0.5) * 2 - 0.55) / 0.45)
        return z0 + h * (1 - abs(u)) + up * e ** 2.2 * (0.55 + 0.45 * (1 - abs(u)))

    for sgn in (-1, 1):
        v_, f_ = [], []
        for j in range(nv + 1):
            vv = j / nv
            y = Y0 + (Y1 - Y0) * vv
            for i in range(nu + 1):
                u = i / nu * sgn
                x = cx + u * hw
                v_.append((x, y, z_at(u, vv)))
        for j in range(nv + 1):
            vv = j / nv
            y = Y0 + (Y1 - Y0) * vv
            for i in range(nu + 1):
                u = i / nu * sgn
                v_.append((cx + u * hw, y, z_at(u, vv) - thick))
        W = nu + 1
        off = (nv + 1) * W
        for j in range(nv):
            for i in range(nu):
                a = j * W + i
                q = (a, a + 1, a + W + 1, a + W) if sgn > 0 else (a, a + W, a + W + 1, a + 1)
                f_.append(q)
                f_.append(tuple(off + k for k in reversed(q)))
        K[key].add(v_, f_)
        # lis oranye di tepi tritisan dan tepi pelana
        edge = [(cx + sgn * hw, Y0 + (Y1 - Y0) * j / nv, z_at(sgn * 1.0, j / nv)) for j in range(nv + 1)]
        for a, b in zip(edge, edge[1:]):
            G['tube'](K[trim], a, b, 0.11, 0.11, 4)
        for vv, yy in ((0.0, Y0), (1.0, Y1)):
            gab = [(cx + sgn * hw * i / nu, yy, z_at(sgn * i / nu, vv)) for i in range(nu + 1)]
            for a, b in zip(gab, gab[1:]):
                G['tube'](K[trim], a, b, 0.13, 0.13, 4)
    return z_at


def build_museum(coll):
    C, P = _root('Museum_Kerapatan', coll)
    K = Kit('MU')
    PL = 0.7
    # blok tengah 12 x 12 m dua lantai, beranda keliling 3 m
    X0, X1, Y0, Y1 = -6.0, 6.0, -6.0, 6.0
    VX0, VX1, VY0, VY1 = -9.0, 9.0, -9.0, 9.0
    K['mas'].box(VX0 - 0.2, VY0 - 0.2, 0, VX1 + 0.2, VY1 + 0.2, PL)
    K['plaster_white'].box(X0, Y0, PL, X1, Y1, 8.6)
    for face, c, u0, u1 in rect_faces(X0, Y0, X1, Y1):
        for k in range(3):
            uc = u0 + (u1 - u0) * (k + 0.5) / 3
            K['red_door'].fbox(face, c, uc - 0.8, uc + 0.8, PL, PL + 2.8, 0, 0.05)
            K['plaster_white'].fbox(face, c, uc - 0.95, uc + 0.95, PL + 2.8, PL + 3.05, 0, 0.08)
        for k in range(6):
            uc = u0 + (u1 - u0) * (k + 0.5) / 6
            K['glass'].fbox(face, c, uc - 0.35, uc + 0.35, 6.0, 7.1, 0, 0.03)
            K['plaster_white'].fbox(face, c, uc - 0.45, uc + 0.45, 5.9, 6.0, 0, 0.1)
        K['plaster_white'].fbox(face, c, u0 - 0.2, u1 + 0.2, 8.0, 8.35, 0, 0.25)
        for u in (u0, u1):
            K['plaster_white'].fbox(face, c, u - 0.5, u + 0.5, 4.6, 9.6, 0, 0.3)
            K['plaster_white'].fbox(face, c, u - 0.65, u + 0.65, 9.6, 9.85, 0, 0.42)
    K['plaster_white'].box(X0 + 0.3, Y0 + 0.3, 8.6, X1 - 0.3, Y1 - 0.3, 9.2)
    # beranda: tiang, pagar, atap sandar hijau
    for face, c, u0, u1 in rect_faces(VX0, VY0, VX1, VY1):
        n = 7
        for k in range(n + 1):
            u = u0 + (u1 - u0) * k / n
            K['column'].fbox(face, c, u - 0.2, u + 0.2, PL, 4.3, -0.4, 0.0)
        if face != 'S':
            balustrade_line(K, 'white', *((u0, c, u1, c) if face in 'SN' else (c, u0, c, u1)), PL, 0.8, 0.2, 'white', 0.05)
        else:
            balustrade_line(K, 'white', u0, c, -2.4, c, PL, 0.8, 0.2, 'white', 0.05)
            balustrade_line(K, 'white', 2.4, c, u1, c, PL, 0.8, 0.2, 'white', 0.05)
        K['orange_trim'].fbox(face, c, u0 - 0.5, u1 + 0.5, 4.05, 4.35, 0.0, 0.5)
    for (a0, b0, a1, b1) in ((VX0 - 0.5, VY0 - 0.5, VX1 + 0.5, Y0), (VX0 - 0.5, Y1, VX1 + 0.5, VY1 + 0.5)):
        ya, yb = (b0, b1)
        lo, hi = (ya, yb) if ya < Y0 else (yb, ya)
        if ya < Y0:
            K['green_paint'].add([(a0, ya, 4.3), (a1, ya, 4.3), (a1, yb, 5.3), (a0, yb, 5.3)], [(0, 1, 2, 3)])
        else:
            K['green_paint'].add([(a0, yb, 4.3), (a1, yb, 4.3), (a1, ya, 5.3), (a0, ya, 5.3)], [(3, 2, 1, 0)])
    K['green_paint'].add([(VX0 - 0.5, VY0 - 0.5, 4.3), (X0, VY0 - 0.5, 5.3), (X0, VY1 + 0.5, 5.3), (VX0 - 0.5, VY1 + 0.5, 4.3)], [(0, 1, 2, 3)])
    K['green_paint'].add([(VX1 + 0.5, VY0 - 0.5, 4.3), (X1, VY0 - 0.5, 5.3), (X1, VY1 + 0.5, 5.3), (VX1 + 0.5, VY1 + 0.5, 4.3)], [(3, 2, 1, 0)])
    # tambur dan kubah biru tua
    zd = 9.2
    K['plaster_white'].lathe(0, 0, [(4.7, zd), (4.7, zd + 2.6)], 40)
    for i in range(10):
        a = 2 * PI * (i + 0.5) / 10
        K['glass'].boxr(4.7 * math.cos(a), 4.7 * math.sin(a), zd + 0.8, 0.6, 0.12, zd + 1.8, a + PI / 2)
    K['plaster_white'].ring(0, 0, zd + 2.6, zd + 3.0, 0.01, 5.05, 40)
    prof = [(4.95 * math.cos(PI / 2 * k / 14) ** 0.9, zd + 3.0 + 5.3 * math.sin(PI / 2 * k / 14)) for k in range(15)]
    prof[-1] = (0.02, prof[-1][1])
    K['navy_dome'].lathe(0, 0, prof, 44)
    K['plaster_white'].lathe(0, 0, [(0.35, zd + 8.25), (0.35, zd + 8.7), (0.5, zd + 8.8), (0.01, zd + 9.3)], 12)
    # sayap kiri dan kanan beratap perisai cokelat
    for sx in (-1, 1):
        wx0, wx1 = (VX1 + 0.3, VX1 + 12.3) if sx > 0 else (VX0 - 12.3, VX0 - 0.3)
        K['mas'].box(wx0, -6.5, 0, wx1, 6.5, PL)
        K['plaster_white'].box(wx0 + 0.2, -3.5, PL, wx1 - 0.2, 6.3, 4.2)
        for face, c, u0, u1 in rect_faces(wx0 + 0.2, -3.5, wx1 - 0.2, 6.3):
            n = max(1, round((u1 - u0) / 2.4))
            for k in range(n):
                uc = u0 + (u1 - u0) * (k + 0.5) / n
                K['red_door' if face == 'S' else 'glass'].fbox(face, c, uc - 0.55, uc + 0.55, PL + 0.4 if face == 'S' else PL + 1.2, PL + 2.7, 0, 0.04)
        for k in range(6):
            x = wx0 + 0.4 + (wx1 - wx0 - 0.8) * k / 5
            K['column'].box(x - 0.18, -6.3, PL, x + 0.18, -5.94, 3.9)
        K['marble'].box(wx0, -6.5, PL, wx1, -3.5, PL + 0.05)
        K['rooftile'].hip(wx0, -6.5, wx1, 6.5, 4.0, 2.4, 0.6)
    # paviliun Melayu terbuka di pintu utama
    PX0, PX1, PY0, PY1 = -4.6, 4.6, -19.5, -9.0
    K['mas'].box(PX0 - 0.4, PY0 - 0.4, 0, PX1 + 0.4, PY1, 0.9)
    for i in range(4):
        K['marble'].box(-2.0, PY0 - 0.4 - 0.32 * (i + 1), 0, 2.0, PY0 - 0.4 - 0.32 * i, 0.9 - 0.22 * (i + 1))
    for x in (PX0 + 0.3, -1.5, 1.5, PX1 - 0.3):
        for y in (PY0 + 0.3, (PY0 + PY1) / 2, PY1 - 0.3):
            if abs(x) < 2 and y > PY0 + 1:
                continue
            K['plaster_white'].box(x - 0.28, y - 0.28, 0.9, x + 0.28, y + 0.28, 5.0)
            K['plaster_white'].box(x - 0.36, y - 0.36, 0.9, x + 0.36, y + 0.36, 1.3)
    K['plaster_white'].box(PX0 - 0.1, PY0 - 0.1, 4.9, PX1 + 0.1, PY1, 5.35)
    z_at = malay_gable_roof(K, 'green_paint', 'orange_trim', PX0, PX1, PY0, PY1, 5.3, 4.0, 0.9, 1.6)
    # dinding segitiga pelana depan dengan motif matahari
    gab = [(PX0 + 0.2, 5.35), (PX1 - 0.2, 5.35), (0.0, 9.1)]
    K['plaster_white'].panel('S', PY0 - 0.6, gab, 0.0, 0.08)
    K['gold'].fbox('S', PY0 - 0.6, -0.4, 0.4, 6.4, 7.2, 0.08, 0.12)
    K['orange_trim'].fbox('S', PY0 - 0.6, -0.15, 0.15, 7.2, 8.6, 0.08, 0.12)
    # atap kedua (lebih rendah) menyambung ke blok tengah
    malay_gable_roof(K, 'green_paint', 'orange_trim', -3.6, 3.6, PY1 - 0.5, VY0 - 0.5, 4.6, 3.0, 0.7, 0.9, 6, 8)
    # papan nama
    K['plaster_white'].box(-2.2, -25.5, 0, 2.2, -25.1, 1.4)
    K['black_paint'].box(-2.0, -25.56, 0.45, 2.0, -25.48, 1.25)
    K['yel'].box(-2.25, -25.6, 0.0, 2.25, -25.0, 0.4)
    K.emit(C, P)
    lib.text_mesh('MUSEUM DAERAH', 0.26, (0, -25.6, 0.95), 0.0, C, 'gold', 0.015)
    lib.text_mesh('KABUPATEN LANGKAT', 0.2, (0, -25.6, 0.6), 0.0, C, 'gold', 0.015)
    V = G['new_coll']('Museum_Pohon', C)
    palms = G['palm_meshes']()
    bushes = G['bush_meshes']()
    for (x, y) in ((-13, -20), (13, -20), (-24, 3), (24, 3)):
        G['place'](palms[1], V, x, y, random.uniform(0, 6.28), 0.9)
    for (x, y) in ((-7, -14), (7, -14), (-5, -23), (5, -23)):
        G['place'](bushes[0], V, x, y, random.uniform(0, 6.28), 0.6)
    return P


# =========================================================================== KOMPLEK PERTOKOAN LAMA (dua sisi jalan)
def mirror_y(Kit_src):
    for key, mb in Kit_src.d.items():
        mb.v = [(x, -y, z) for (x, y, z) in mb.v]
        mb.f = [tuple(reversed(f)) for f in mb.f]


def ruko_row(K, x0, n, w=4.6, i0=0, y0=6.7, depth=16.0):
    for i in range(n):
        B.shophouse(K, x0 + i * w, x0 + (i + 1) * w, y0, depth, i0 + i)
    G2 = 7.4
    x1 = x0 + n * w
    K['rooftile'].add([(x0 - 0.3, y0 - 2.6, G2), (x1 + 0.3, y0 - 2.6, G2), (x1 + 0.3, y0 + 7.0, G2 + 3.4), (x0 - 0.3, y0 + 7.0, G2 + 3.4)], [(0, 1, 2, 3)])
    K['rooftile'].add([(x0 - 0.3, y0 + depth + 0.4, G2), (x1 + 0.3, y0 + depth + 0.4, G2), (x1 + 0.3, y0 + 7.0, G2 + 3.4), (x0 - 0.3, y0 + 7.0, G2 + 3.4)], [(3, 2, 1, 0)])
    K['stone_grey'].box(x0 - 0.3, y0 + 6.8, G2 + 3.3, x1 + 0.3, y0 + 7.2, G2 + 3.55)
    for i in range(n + 1):
        x = x0 + i * w
        K['plaster_white'].add([(x - 0.15, y0 - 2.2, G2 + 0.3), (x + 0.15, y0 - 2.2, G2 + 0.3), (x + 0.15, y0 + 7.0, G2 + 3.8), (x - 0.15, y0 + 7.0, G2 + 3.8)], [(0, 1, 2, 3)])


def shop_props(K, x0, x1, y_front, side=1, seed=0):
    """Barang dagangan di selasar: karung, keranjang, peti, gerobak dorong."""
    r = random.Random(seed)
    x = x0 + 1.0
    while x < x1 - 1.0:
        k = r.random()
        y = y_front + side * r.uniform(0.6, 1.6)
        if k < 0.35:
            for j in range(r.randint(2, 4)):
                K['sack'].sphere(x + j * 0.5, y, 0.3, 0.32, 8)
        elif k < 0.6:
            K['basket'].cyl(x, y, 0.0, 0.45, 0.35, 0.42, 10)
            K['basket'].cyl(x + 0.8, y, 0.0, 0.4, 0.3, 0.36, 10)
        elif k < 0.8:
            K['crate'].box(x - 0.4, y - 0.3, 0, x + 0.4, y + 0.3, 0.55)
            K['crate'].box(x - 0.3, y - 0.25, 0.55, x + 0.3, y + 0.25, 1.0)
        x += r.uniform(3.0, 6.0)


def build_pertokoan_lama(coll):
    C, P = _root('Komplek_Pertokoan_Lama', coll)
    K = Kit('PL')
    n, w = 14, 4.6
    x0 = -n * w / 2 - 8
    ruko_row(K, x0, n, w, 0)
    shop_props(K, x0, x0 + n * w, 4.5, 1, 1)
    KB = Kit('PLB')
    ruko_row(KB, x0 + 2.3, n - 1, w, 5)
    shop_props(KB, x0 + 2.3, x0 + 2.3 + (n - 1) * w, 4.5, 1, 2)
    mirror_y(KB)
    # jalan tanah merah dengan parit di kedua sisi
    K['laterite'].box(x0 - 6, -4.5, -0.02, x0 + n * w + 24, 4.5, 0.03)
    for s in (-1, 1):
        K['stone_grey'].box(x0 - 6, s * 4.5 - 0.3, -0.35, x0 + n * w + 18, s * 4.5 + 0.3, 0.0)
    B.tepekong(K, x0 + n * w + 10.0, 6.0)
    # tepian sungai dan dermaga di ujung jalan
    jx = x0 + n * w + 20
    K['mud'].box(jx - 2, -26, -1.2, jx + 2, 26, 0.0)
    K['water'].box(jx, -26, -0.9, jx + 28, 26, -0.88)
    K['wood_dark'].box(jx, -3.5, 0.0, jx + 14, 3.5, 0.25)
    for xx in range(int(jx), int(jx + 15), 2):
        for yy in (-3.3, 0.0, 3.3):
            K['wood_dark'].box(xx - 0.12, yy - 0.12, -2.5, xx + 0.12, yy + 0.12, 0.2)
    for (xx, yy) in ((jx + 13.6, -3.2), (jx + 13.6, 3.2), (jx + 7, -3.2), (jx + 7, 3.2)):
        K['black_paint'].cyl(xx, yy, 0.25, 0.75, 0.12, 0.1, 8)
    for j in range(6):
        K['sack'].sphere(jx + 2 + (j % 3) * 0.6, -1.5 + (j // 3) * 0.6, 0.55, 0.32, 8)
    K.emit(C, P)
    KB.emit(C, P)
    return P


ALL_C = {
    'masjid-azizi': build_masjid_azizi,
    'museum-daerah-kabupaten-langkat': build_museum,
    'komplek-pertokoan-lama': build_pertokoan_lama,
}
