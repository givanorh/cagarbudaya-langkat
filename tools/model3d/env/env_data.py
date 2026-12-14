"""Perhitungan data kawasan (tanpa bpy): penempatan aset, sungai/kanal, medan, jalan,
jembatan, rumah kampung, vegetasi, kapal. Hasil: out/env_data.pkl"""
import sys, math, json, pickle, hashlib
import numpy as np
from scipy.spatial import cKDTree, Delaunay
sys.path.insert(0, '/home/claude/web3d/env')
from geo import *

OUT = '/home/claude/web3d/out'
MAN = json.load(open(OUT + '/manifest_raw.json'))
RNG = np.random.default_rng(1926)

# batas medan rinci dan medan jauh
BX0, BX1, BY0, BY1 = -720.0, 980.0, -740.0, 780.0
FAR = 3600.0


def theta(h):
    """heading (derajat, searah jarum jam dari utara) -> sudut rotasi lokal (rad, CCW)."""
    return math.radians(180.0 - h)


def h_of(x, y, nx, ny):
    return (math.degrees(math.atan2(nx, ny)) + 360) % 360


# ------------------------------------------------------------------ penempatan aset (x, y, heading)
PLACE = {
    'situs-istana-darussalam': (68.0, 268.0, 101.0),
    'situs-istana-darul-aman': (231.0, 204.0, 281.0),
    'rumah-datuk-bendahara': (142.0, 292.0, 101.0),
    'masjid-azizi': (-46.0, -107.5, 9.0),
    'komplek-makam-kesultanan-langkat': (-112.0, -92.0, 101.0),
    'taman-puisi-amir-hamzah': (-84.0, -40.0, 9.0),
    'sekolah-jam-iyah-mahmudiyah': (-44.0, -200.0, 283.0),
    'kolam-pemandian-kesultanan': (-67.0, -323.0, 192.0),
    'museum-daerah-kabupaten-langkat': (112.5, 28.9, 65.0),
    'pesanggrahan-kesultanan-siak': (179.0, 506.0, 99.0),
    'komplek-pertokoan-lama': (-284.3, 306.6, 249.0),
    'komplek-pertokoan': (138.3, 169.2, 100.0),
}


def to_world(slug, lx, ly):
    x, y, h = PLACE[slug]
    t = theta(h)
    c, s = math.cos(t), math.sin(t)
    return (x + lx * c - ly * s, y + lx * s + ly * c)


def to_local(slug, X, Y):
    x, y, h = PLACE[slug]
    t = theta(h)
    c, s = math.cos(t), math.sin(t)
    dx, dy = X - x, Y - y
    return (dx * c + dy * s, -dx * s + dy * c)


NOPLACE = {'komplek-pertokoan-lama'}  # di kawasan diganti deretan ruko 550 m di kiri-kanan jalan
FOOT = {  # jejak bangunan untuk kawasan (tanpa jalan dan air milik aset)
    'komplek-pertokoan': (-26.0, -2.6, 26.0, 12.4),
}


def site_rects(margin=0.0):
    out = []
    for slug in PLACE:
        if slug in NOPLACE:
            continue
        if slug in FOOT:
            x0, y0, x1, y1 = FOOT[slug]
        else:
            (x0, y0, _), (x1, y1, _) = MAN[slug]['min'], MAN[slug]['max']
        out.append((slug, x0 - margin, y0 - margin, x1 + margin, y1 + margin))
    return out


def in_rects(P, rects):
    """P: (N,2) -> bool mask di dalam salah satu persegi lokal-terputar."""
    m = np.zeros(len(P), bool)
    for slug, x0, y0, x1, y1 in rects:
        x, y, h = PLACE[slug]
        t = theta(h)
        c, s = math.cos(t), math.sin(t)
        dx, dy = P[:, 0] - x, P[:, 1] - y
        lx, ly = dx * c + dy * s, -dx * s + dy * c
        m |= (lx > x0) & (lx < x1) & (ly > y0) & (ly < y1)
    return m


# ------------------------------------------------------------------ polilinear
def catmull(ctrl, step=3.0):
    P = np.array(ctrl, float)
    P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        L = np.linalg.norm(p2 - p1)
        n = max(2, int(L / step))
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return np.array(out)


def resample(pts, step):
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] < 1e-6:
        return pts[:1]
    n = max(2, int(math.ceil(s[-1] / step)) + 1)
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])], 1)


def normals(pts):
    d = np.gradient(pts, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    return np.stack([-d[:, 1], d[:, 0]], 1), d


# ------------------------------------------------------------------ perairan
osm = load_osm()
WR = osm['water_roads']['elements']
bs = None
for e in WR:
    if e['type'] == 'way' and e.get('tags', {}).get('name') == 'Sei Batang Serangan':
        bs = np.array([loc(p['lat'], p['lon']) for p in e['geometry']])
keep = (bs[:, 0] > -1400) & (bs[:, 0] < 600) & (bs[:, 1] > -1300) & (bs[:, 1] < 1400)
idx = np.where(keep)[0]
bs = bs[idx.min():idx.max() + 1]
mati = np.array([esri_px(*p) for p in MATI_PX])
mati = np.vstack([mati[0] + (mati[0] - mati[1]) * 0.35, mati, mati[-1] + (mati[-1] - mati[-2]) * 1.0])

# kanal di belakang Istana Darussalam: garis tengah pada lokal y = +37,5 (tepi di lokal y = 25,5)
ds_line = [to_world('situs-istana-darussalam', lx, 37.5) for lx in (-75, -40, 0, 40, 72)]
# ujung barat bermuara ke Sungai Batang Serangan di selatan deretan ruko Pecinan
CANAL_CTRL = [(-410, 72), (-360, 80), (-300, 92), (-240, 104), (-175, 124), (-105, 150), (-45, 172), (-8, 186)] + ds_line + \
             [(68, 374), (110, 386), (160, 386), (210, 377), (258, 360), (300, 337), (334, 310), (347, 285)]
canal = catmull(CANAL_CTRL, 3.0)
kol_in = to_world('kolam-pemandian-kesultanan', 46.0, 0.0)
kol_out = to_world('kolam-pemandian-kesultanan', 60.0, -2.0)
SAL_CTRL = [kol_in, kol_out, (12, -356), (34, -377), (56, -398)]
saluran = catmull(SAL_CTRL, 2.0)

RIVERS = [
    dict(name='Sungai Batang Serangan', pts=resample(catmull(bs, 6.0), 2.0), half=26.0, kind='sungai'),
    dict(name='Sungai Mati (alur lama)', pts=resample(catmull(mati, 4.0), 2.0), half=15.0, kind='sungai'),
    dict(name='Terusan Istana (perkiraan)', pts=resample(canal, 1.5), half=12.0, kind='kanal'),
    dict(name='Saluran Kolam (perkiraan)', pts=resample(saluran, 1.0), half=3.6, kind='saluran'),
]
for r in RIVERS:
    r['tree'] = cKDTree(r['pts'])


def river_d(P):
    """Jarak bertanda terhadap tepi (d - half) minimum dan indeks sungai."""
    best = np.full(len(P), 1e9)
    bi = np.full(len(P), -1)
    braw = np.full(len(P), 1e9)
    for i, r in enumerate(RIVERS):
        d, _ = r['tree'].query(P, distance_upper_bound=400)
        dn = d - r['half']
        m = dn < best
        best[m] = dn[m]
        bi[m] = i
        braw[m] = d[m]
    return best, bi, braw


WATER_Z = -1.1


def river_profile(dn, half):
    """Tinggi dasar/tebing sebagai fungsi jarak ke tepi (dn) dan setengah lebar."""
    z = np.full(dn.shape, np.inf)
    d = dn + half
    a = dn <= 0
    q = np.clip(d[a] / half, 0, 1)
    z[a] = WATER_Z - (1.9 if half > 6 else 0.9) * (1 - q ** 2)
    b = (dn > 0) & (dn <= 4)
    z[b] = WATER_Z + (-0.15 - WATER_Z) * (dn[b] / 4)
    c = (dn > 4) & (dn <= 9)
    t = (dn[c] - 4) / 5
    z[c] = -0.15 * (1 - t * t * (3 - 2 * t))
    return z


# ------------------------------------------------------------------ medan dasar
PH = RNG.uniform(0, 2 * np.pi, (8,))
FR = [(1 / 310, 1 / 270), (1 / 170, -1 / 210), (-1 / 120, 1 / 95), (1 / 90, 1 / 105), (1 / 75, -1 / 80), (-1 / 140, 1 / 160), (1 / 640, 1 / 540), (1 / 260, 1 / 190)]


def noise(P):
    n = np.zeros(len(P))
    for k, ((fx, fy), ph) in enumerate(zip(FR, PH)):
        n += np.sin(2 * np.pi * (fx * P[:, 0] + fy * P[:, 1]) + ph) / (1 + 0.6 * k)
    return n / 2.6


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def base_z(P):
    r = np.hypot((P[:, 0] - 60) / 700.0, (P[:, 1] - 80) / 680.0)
    amp = smooth(1.0, 1.6, r) * 1.6
    return noise(P) * amp


SITE_R0 = site_rects(0.5)
SITE_R6 = site_rects(6.0)


def terrain_z(P):
    z = base_z(P)
    z[in_rects(P, SITE_R0)] = -0.03
    dn, bi, _ = river_d(P)
    for i, r in enumerate(RIVERS):
        m = bi == i
        if m.any():
            zp = river_profile(dn[m], r['half'])
            z[m] = np.minimum(z[m], zp + np.where(np.isfinite(zp), np.minimum(z[m], 0) * 0, 0))
    return z


# ------------------------------------------------------------------ jalan
RW = {'trunk': 4.2, 'primary': 3.8, 'secondary': 3.4, 'tertiary': 3.0, 'unclassified': 2.6, 'residential': 2.4, 'service': 1.8, 'track': 1.6}
ROADS = []
for e in WR:
    t = e.get('tags', {})
    hw = t.get('highway')
    if e['type'] != 'way' or hw not in RW or not e.get('geometry'):
        continue
    pts = np.array([loc(p['lat'], p['lon']) for p in e['geometry']])
    if (pts[:, 0].max() < BX0 or pts[:, 0].min() > BX1 or pts[:, 1].max() < BY0 or pts[:, 1].min() > BY1):
        continue
    ROADS.append(dict(hw=hw, name=t.get('name'), pts=resample(pts, 2.5), half=RW[hw], id=e['id']))
rs_all = np.vstack([r['pts'] for r in ROADS])
rs_half = np.concatenate([np.full(len(r['pts']), r['half']) for r in ROADS])
rs_main = np.concatenate([np.full(len(r['pts']), r['hw'] in ('trunk', 'primary', 'secondary')) for r in ROADS])
RTREE = cKDTree(rs_all)


def road_clear(P, extra):
    d, i = RTREE.query(P)
    return d - rs_half[i] - extra


ROAD_RUNS, BRIDGES = [], []
for r in ROADS:
    P = r['pts']
    inb = (P[:, 0] > BX0) & (P[:, 0] < BX1) & (P[:, 1] > BY0) & (P[:, 1] < BY1)
    cut = in_rects(P, site_rects(-1.0)) | ~inb
    dn, bi, _ = river_d(P)
    br = dn < 4.0
    state = np.where(cut, 0, np.where(br, 2, 1))
    # kelompokkan
    i = 0
    while i < len(P):
        j = i
        while j + 1 < len(P) and state[j + 1] == state[i]:
            j += 1
        if state[i] == 1 and j > i:
            seg = P[max(0, i - 1) if state[max(0, i - 1)] == 2 else i: (j + 2 if j + 1 < len(P) and state[j + 1] == 2 else j + 1)]
            ROAD_RUNS.append(dict(pts=seg, half=r['half'], hw=r['hw']))
        elif state[i] == 2:
            rv = RIVERS[int(bi[i])]
            cidx = i + int(np.argmin(dn[i:j + 1]))
            K = int((rv['half'] + 4) / 2.5 * 1.4) + 1
            a, b = max(0, i - 1, cidx - K), min(len(P) - 1, j + 1, cidx + K)
            _, k0 = rv['tree'].query(P[a]); _, k1 = rv['tree'].query(P[b])
            nrm, _ = normals(rv['pts'])
            s0 = np.dot(P[a] - rv['pts'][k0], nrm[k0]); s1 = np.dot(P[b] - rv['pts'][k1], nrm[k1])
            crossing = s0 * s1 < 0 and dn[i:j + 1].min() < 0
            if crossing and b - a >= 2 and not cut[a:b + 1].any() and r['hw'] not in ('service', 'track'):
                BRIDGES.append(dict(pts=P[a:b + 1], half=r['half'] + 0.4, hw=r['hw'], river=rv['name'], mid=P[(a + b) // 2]))
            elif not crossing:
                keepm = dn[i:j + 1] > 1.0
                seg = P[i:j + 1][keepm]
                if len(seg) >= 2:
                    ROAD_RUNS.append(dict(pts=seg, half=r['half'], hw=r['hw']))
        i = j + 1

RANK = {'trunk': 0, 'primary': 1, 'secondary': 2, 'tertiary': 3, 'unclassified': 4, 'residential': 5}
BRIDGES.sort(key=lambda b: (RANK.get(b['hw'], 9), -len(b['pts'])))
_kept = []
for b in BRIDGES:
    if any(k['river'] == b['river'] and np.linalg.norm(k['mid'] - b['mid']) < 70 for k in _kept):
        continue
    _kept.append(b)
BRIDGES = _kept

def hkey(i, salt=''):
    return int(hashlib.md5((str(i) + salt).encode()).hexdigest()[:8], 16) / 0xffffffff


# ------------------------------------------------------------------ deretan ruko Pecinan (550 m, kiri-kanan jalan)
_pl = []
for r in ROADS:
    if r['name'] == 'Jalan Raya Lintas Sumatera':
        P = r['pts']
        m = (P[:, 0] < -150) & (P[:, 1] >= 128) & (P[:, 1] <= 612)
        _pl += [tuple(q) for q in P[m]]
_pl = sorted(set(_pl), key=lambda q: -q[1])
PL_LINE = resample(np.array(_pl), 1.0)
_PLS = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(PL_LINE, axis=0), axis=1))])
PL_TREE = cKDTree(PL_LINE)
_other = np.vstack([r['pts'] for r in ROADS if r['name'] != 'Jalan Raya Lintas Sumatera'])
_OTREE = cKDTree(_other)
RUKO = []
_nrm, _dir = normals(PL_LINE)
for side in (1, -1):
    sacc = 2.0
    while sacc < _PLS[-1] - 19.0:
        sc = sacc + 9.2
        i = int(np.searchsorted(_PLS, sc))
        i = min(i, len(PL_LINE) - 1)
        c = PL_LINE[i]
        n = _nrm[i] * side
        o = c + n * 4.9
        d_other, _ = _OTREE.query(o + n * 8)
        dn_w, _, _ = river_d(np.array([o + n * 9]))
        if d_other < 13 or dn_w[0] < 8:
            sacc += 7.0
            continue
        fx, fy = -n[0], -n[1]
        RUKO.append(dict(x=float(o[0]), y=float(o[1]), h=h_of(0, 0, fx, fy), front=(float(fx), float(fy)),
                         along=(float(_dir[i][0]), float(_dir[i][1])), proto='ruko_' + 'abc'[min(2, int(hkey(len(RUKO), 'r') * 3))]))
        sacc += 19.0
PL_MID = PL_LINE[len(PL_LINE) // 2]
# Tepekong Tua dan dermaga di tepi timur Sungai Batang Serangan
_bs = RIVERS[0]
_, _bi = _bs['tree'].query([-470.0, 430.0])
_bn, _bd = normals(_bs['pts'])
_ne = _bn[_bi] if _bn[_bi][0] > 0 else -_bn[_bi]
BANK_PC = _bs['pts'][_bi] + _ne * _bs['half']
TEPEKONG = BANK_PC + _ne * 9.0 + _bd[_bi] * 14.0
DERMAGA_PC = BANK_PC + _ne * 1.0
H_RIVER_PC = h_of(0, 0, -_ne[0], -_ne[1])
# dermaga kecil di Sungai Mati dekat Lapas
_sm = RIVERS[1]
_, _si = _sm['tree'].query([329.0, -56.0])
_sn, _sd = normals(_sm['pts'])
_nw = _sn[_si] if _sn[_si][0] < 0 else -_sn[_si]
BANK_LP = _sm['pts'][_si] + _nw * _sm['half']
DERMAGA_LP = BANK_LP + _nw * 1.0
H_RIVER_LP = h_of(0, 0, -_nw[0], -_nw[1])

# ------------------------------------------------------------------ rumah kampung
def obb(pts):
    best = None
    for i in range(len(pts) - 1):
        a = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
        ca, sa = math.cos(a), math.sin(a)
        us = pts[:, 0] * ca + pts[:, 1] * sa
        vs = -pts[:, 0] * sa + pts[:, 1] * ca
        A = (us.max() - us.min()) * (vs.max() - vs.min())
        if best is None or A < best[0]:
            best = (A, a, us.max() - us.min(), vs.max() - vs.min())
    A, a, L, W = best
    if W > L:
        a += math.pi / 2
        L, W = W, L
    return a, L, W


KEEP_OUT = [  # persegi dunia (x0,y0,x1,y1) halaman terbuka masa itu
    (74, 205, 158, 335),    # alun-alun depan Istana Darussalam
    (160, 170, 222, 240),   # halaman Istana Darul Aman
    (-140, -160, -10, -20),  # halaman masjid dan makam
    (-125, -395, -5, -250),  # tanah pemandian
]


def in_keepout(P):
    m = np.zeros(len(P), bool)
    for x0, y0, x1, y1 in KEEP_OUT:
        m |= (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1)
    return m


poly_relig = []
for e in osm['buildings']['elements']:
    t = e.get('tags', {})
    if t.get('landuse') in ('religious', 'cemetery') and e.get('geometry'):
        poly_relig.append(np.array([loc(p['lat'], p['lon']) for p in e['geometry']]))

HOUSES = []
cand = []
for e in osm['buildings']['elements']:
    t = e.get('tags', {})
    g = e.get('geometry')
    if not g or 'building' not in t or t.get('amenity'):
        continue
    pts = np.array([loc(p['lat'], p['lon']) for p in g])
    c = pts.mean(0)
    if not (BX0 + 20 < c[0] < BX1 - 20 and BY0 + 20 < c[1] < BY1 - 20):
        continue
    a, L, W = obb(pts - c)
    if L < 4 or L > 32 or W < 3:
        continue
    r = math.hypot((c[0] - 40) / 600, (c[1] - 120) / 620)
    p = 0.42 if r < 1.0 else 0.22
    if hkey(e['id']) > p:
        continue
    cand.append((e['id'], c, a, L, W))
C = np.array([q[1] for q in cand])
ok = ~in_rects(C, site_rects(9.0)) & ~in_keepout(C)
ok &= PL_TREE.query(C)[0] > 30
ok &= np.hypot(C[:, 0] - TEPEKONG[0], C[:, 1] - TEPEKONG[1]) > 26
ok &= np.hypot(C[:, 0] - DERMAGA_LP[0], C[:, 1] - DERMAGA_LP[1]) > 14
ok &= road_clear(C, 5.5) > 0
dn, _, _ = river_d(C)
ok &= dn > 11
HP = []
for (eid, c, a, L, W), good in zip(cand, ok):
    if not good:
        continue
    if HP and min(math.hypot(c[0] - q[0], c[1] - q[1]) for q in HP[-60:]) < 9:
        continue
    # arah muka: menghadap titik jalan terdekat, dipilih dari dua arah sumbu panjang
    d, i = RTREE.query(c)
    rp = rs_all[i]
    vx, vy = rp[0] - c[0], rp[1] - c[1]
    ax, ay = math.cos(a), math.sin(a)
    if vx * ax + vy * ay < 0:
        ax, ay = -ax, -ay
    perp = (-ay, ax)
    # rumah Melayu: ujung pelana menghadap jalan bila sumbu panjang tegak lurus jalan
    if abs(vx * ax + vy * ay) >= abs(vx * perp[0] + vy * perp[1]) * 0.7:
        fx, fy = ax, ay
    else:
        s = 1 if vx * perp[0] + vy * perp[1] > 0 else -1
        fx, fy = perp[0] * s, perp[1] * s
    hd = h_of(0, 0, fx, fy)
    near_main = rs_main[i] and d < 26
    u = hkey(eid, 'p')
    if near_main and u < 0.55 and d - rs_half[i] > 9.5:
        proto = 'kedai_atap' if u < 0.3 else 'kedai_seng'
    elif L < 7.5:
        proto = 'pondok' if u < 0.45 else 'limas_kecil'
    elif L < 13:
        proto = ['panggung_atap', 'panggung_seng', 'panggung_atap_b', 'panggung_seng_b'][int(u * 4)]
    else:
        proto = 'panggung_besar' if u < 0.6 else 'panggung_seng'
    HP.append(c)
    HOUSES.append(dict(proto=proto, x=float(c[0]), y=float(c[1]), h=hd, L=L, W=W))

HP = np.array([[q['x'], q['y']] for q in HOUSES])
HTREE = cKDTree(HP)

# ------------------------------------------------------------------ titik medan (Delaunay)
g = 12.0
xs = np.arange(BX0, BX1 + 0.1, g)
ys = np.arange(BY0, BY1 + 0.1, g)
GX, GY = np.meshgrid(xs, ys)
grid = np.stack([GX.ravel(), GY.ravel()], 1)
jit = RNG.uniform(-2.5, 2.5, grid.shape)
edge = (grid[:, 0] <= BX0) | (grid[:, 0] >= BX1 - 0.1) | (grid[:, 1] <= BY0) | (grid[:, 1] >= BY1 - 0.1)
grid = np.where(edge[:, None], grid, grid + jit)
dn, _, _ = river_d(grid)
grid = grid[(dn > 10.5) | edge]
pts_list = [grid]
for r in RIVERS:
    P = resample(r['pts'], 4.0 if r['half'] > 6 else 2.0)
    nrm, _ = normals(P)
    hf = r['half']
    offs = [0.0, 0.5 * hf, hf, hf + 2.0, hf + 4.0, hf + 6.5, hf + 9.0]
    for o in offs:
        for sgn in ((1,) if o == 0 else (1, -1)):
            pts_list.append(P + nrm * o * sgn)
# lubang kolam: titik pada tepi bujur sangkar lokal +-25,6
kq = []
for k in np.linspace(-25.6, 25.6, 36):
    for (lx, ly) in ((k, -25.6), (k, 25.6), (-25.6, k), (25.6, k)):
        kq.append(to_world('kolam-pemandian-kesultanan', lx, ly))
pts_list.append(np.array(kq))
# tepi persegi situs (agar batas -0,03 rapi)
for slug, x0, y0, x1, y1 in SITE_R0:
    per = []
    for k in np.linspace(0, 1, 12):
        for (lx, ly) in ((x0 + (x1 - x0) * k, y0), (x0 + (x1 - x0) * k, y1), (x0, y0 + (y1 - y0) * k), (x1, y0 + (y1 - y0) * k)):
            per.append(to_world(slug, lx, ly))
    pts_list.append(np.array(per))
inner = np.vstack(pts_list)
inb = (inner[:, 0] >= BX0) & (inner[:, 0] <= BX1) & (inner[:, 1] >= BY0) & (inner[:, 1] <= BY1)
inner = inner[inb]
# hapus titik yang terlalu rapat
t = cKDTree(inner)
pairs = t.query_pairs(0.9)
drop = set(j for i, j in pairs)
inner = inner[[i for i in range(len(inner)) if i not in drop]]
# medan jauh
fx = np.arange(-FAR, FAR + 1, 150.0)
FX, FY = np.meshgrid(fx, fx)
far = np.stack([FX.ravel(), FY.ravel()], 1)
far = far[(far[:, 0] < BX0 - 60) | (far[:, 0] > BX1 + 60) | (far[:, 1] < BY0 - 60) | (far[:, 1] > BY1 + 60)]
TP = np.vstack([inner, far])
tri = Delaunay(TP)
F = tri.simplices
cen = TP[F].mean(1)
lk = np.array([to_local('kolam-pemandian-kesultanan', x, y) for x, y in cen])
F = F[~((np.abs(lk[:, 0]) < 25.55) & (np.abs(lk[:, 1]) < 25.55))]
_a, _b, _c = TP[F[:, 0]], TP[F[:, 1]], TP[F[:, 2]]
_cr = (_b[:, 0] - _a[:, 0]) * (_c[:, 1] - _a[:, 1]) - (_b[:, 1] - _a[:, 1]) * (_c[:, 0] - _a[:, 0])
F = np.where((_cr < 0)[:, None], F[:, [0, 2, 1]], F)
TZ = terrain_z(TP)
farm = (TP[:, 0] < BX0 - 1) | (TP[:, 0] > BX1 + 1) | (TP[:, 1] < BY0 - 1) | (TP[:, 1] > BY1 + 1)
TZ[farm] = noise(TP[farm]) * 2.5 + 0.5

# warna simpul (dikalikan tekstur detail abu-abu)
dn, bi, _ = river_d(TP)
nz = noise(TP * 3.1)
col = np.zeros((len(TP), 3))
grass_a = np.array([0.40, 0.55, 0.22])
grass_b = np.array([0.52, 0.60, 0.28])
nz2 = noise(TP * 0.45 + 37.0)
col[:] = grass_a + (grass_b - grass_a) * ((nz[:, None] + 1) / 2)
col *= (1 + 0.16 * nz2[:, None])
dry = smooth(0.2, 0.9, noise(TP * 1.7 + 11.0))[:, None]
col = col * (1 - 0.35 * dry) + np.array([0.62, 0.60, 0.36]) * 0.35 * dry
hd, _ = HTREE.query(TP)
yard = smooth(16, 6, hd)[:, None]
col = col * (1 - 0.55 * yard) + np.array([0.58, 0.50, 0.36]) * 0.55 * yard
mud = smooth(6.0, 1.5, dn)[:, None]
col = col * (1 - mud) + np.array([0.42, 0.36, 0.27]) * mud
bed = (dn < 0)[:, None]
col = np.where(bed, np.array([0.30, 0.27, 0.21]), col)
lawn = in_keepout(TP)[:, None]
col = np.where(lawn & ~bed & (mud < 0.5), np.array([0.50, 0.64, 0.30]), col)
r = np.hypot((TP[:, 0] - 60) / 700.0, (TP[:, 1] - 80) / 680.0)
fr = smooth(1.1, 1.9, r)[:, None]
col = col * (1 - fr) + np.array([0.20, 0.34, 0.15]) * fr
TCOL = np.clip(col, 0, 1)

# ------------------------------------------------------------------ vegetasi
def free_mask(P, road_m=2.5, water_m=4.0, house_m=6.5, site_m=3.0):
    ok = road_clear(P, road_m) > 0
    dn, _, _ = river_d(P)
    ok &= dn > water_m
    if len(HP):
        d, _ = HTREE.query(P)
        ok &= d > house_m
    ok &= ~in_rects(P, site_rects(site_m))
    ok &= PL_TREE.query(P)[0] > 26
    ok &= np.hypot(P[:, 0] - TEPEKONG[0], P[:, 1] - TEPEKONG[1]) > 18
    ok &= (P[:, 0] > BX0 + 5) & (P[:, 0] < BX1 - 5) & (P[:, 1] > BY0 + 5) & (P[:, 1] < BY1 - 5)
    return ok


INST = {k: [] for k in ('palm', 'palm_b', 'tree_a', 'tree_b', 'tree_c', 'banana', 'nipah', 'rubber', 'bamboo')}


def add(kind, P, scale=(0.85, 1.2)):
    for (x, y) in P:
        INST[kind].append((float(x), float(y), float(RNG.uniform(0, 2 * np.pi)), float(RNG.uniform(*scale))))


# kelapa dan pisang di pekarangan rumah
for hh in HOUSES:
    for k in range(RNG.integers(1, 5)):
        a = RNG.uniform(0, 2 * np.pi)
        rr = RNG.uniform(7, 13)
        cand_p = np.array([[hh['x'] + rr * math.cos(a), hh['y'] + rr * math.sin(a)]])
        if free_mask(cand_p)[0]:
            add('palm' if RNG.random() < 0.6 else 'palm_b', cand_p, (0.85, 1.25))
    if RNG.random() < 0.55:
        a = RNG.uniform(0, 2 * np.pi)
        cand_p = np.array([[hh['x'] + 6.5 * math.cos(a), hh['y'] + 6.5 * math.sin(a)]])
        if free_mask(cand_p, house_m=5.0)[0]:
            add('banana', cand_p, (0.8, 1.15))
# pohon peneduh dan belukar tersebar
cell = 22.0
gx = np.arange(BX0, BX1, cell)
gy = np.arange(BY0, BY1, cell)
GX, GY = np.meshgrid(gx, gy)
P = np.stack([GX.ravel(), GY.ravel()], 1) + RNG.uniform(0, cell, (GX.size, 2))
r = np.hypot((P[:, 0] - 60) / 600.0, (P[:, 1] - 100) / 600.0)
prob = 0.2 + 0.5 * smooth(0.7, 1.4, r)
P = P[RNG.random(len(P)) < prob]
P = P[free_mask(P, road_m=3.5, water_m=6, house_m=8, site_m=4)]
for p in P:
    u = RNG.random()
    add('tree_a' if u < 0.4 else ('tree_b' if u < 0.72 else ('tree_c' if u < 0.88 else 'bamboo')), [p], (0.8, 1.3))
# pohon di halaman masjid dan istana (jarang)
for (x0, y0, x1, y1), n in ((KEEP_OUT[0], 6), (KEEP_OUT[1], 4), (KEEP_OUT[2], 8), (KEEP_OUT[3], 10)):
    P = np.stack([RNG.uniform(x0, x1, n * 4), RNG.uniform(y0, y1, n * 4)], 1)
    P = P[free_mask(P, road_m=3, water_m=5, house_m=6, site_m=5)][:n]
    for p in P:
        add('palm' if RNG.random() < 0.5 else 'tree_b', [p], (0.9, 1.2))
# nipah di tepi sungai
NOSHIP = []
for r in RIVERS:
    if r['half'] < 6:
        continue
    P = resample(r['pts'], 5.0)
    nrm, _ = normals(P)
    for sgn in (1, -1):
        Q = P + nrm * sgn * (r['half'] + RNG.uniform(-2.5, 1.0, (len(P), 1)))
        Q = Q[RNG.random(len(Q)) < 0.45]
        okm = ~in_rects(Q, site_rects(6.0)) & (road_clear(Q, 4.0) > 0)
        okm &= (Q[:, 0] > BX0 + 5) & (Q[:, 0] < BX1 - 5) & (Q[:, 1] > BY0 + 5) & (Q[:, 1] < BY1 - 5)
        add('nipah', Q[okm], (0.8, 1.3))
# kebun karet (onderneming) di timur laut
ex = np.arange(500, 870, 10.0)
ey = np.arange(470, 740, 7.0)
EX, EY = np.meshgrid(ex, ey)
P = np.stack([EX.ravel(), EY.ravel()], 1) + RNG.uniform(-0.6, 0.6, (EX.size, 2))
P = P[free_mask(P, road_m=4, water_m=8, house_m=10, site_m=4)]
add('rubber', P, (0.9, 1.1))

# ------------------------------------------------------------------ kapal (x, y, rotasi rad, jenis)
def along(name, s_frac, off=0.0):
    r = [q for q in RIVERS if q['name'] == name][0]
    P = r['pts']
    i = int(s_frac * (len(P) - 1))
    nrm, d = normals(P)
    p = P[i] + nrm[i] * off
    return float(p[0]), float(p[1]), float(math.atan2(d[i][1], d[i][0]))


def nearest_on(name, x, y, off=0.0):
    r = [q for q in RIVERS if q['name'] == name][0]
    _, i = r['tree'].query([x, y])
    return along(name, i / (len(r['pts']) - 1), off)


def river_named(name):
    return [q for q in RIVERS if q['name'] == name][0]


def arclen(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def bridge_s(name):
    r = river_named(name)
    S = arclen(r['pts'])
    out = []
    for b_ in BRIDGES:
        if b_['river'] == name:
            _, i = r['tree'].query(b_['mid'])
            out.append(S[i])
    return sorted(out)


def make_route(name, near_xy, lane, kind, stop_xy=None, dock=None, stack=None, wait=45, speed=2.2, span=None, porters=3, label=None, free=False):
    """Lintasan kapal di sela dua jembatan (atau seluruh alur bila free=True)."""
    r = river_named(name)
    P = r['pts']
    S = arclen(P)
    _, i0 = r['tree'].query(near_xy)
    s0 = S[i0]
    bs_ = bridge_s(name)
    lo, hi = 25.0, S[-1] - 25.0
    if not free:
        for b_ in bs_:
            if b_ < s0:
                lo = max(lo, b_ + 28.0)
            elif b_ > s0:
                hi = min(hi, b_ - 28.0)
    if span:
        lo, hi = max(lo, s0 - span), min(hi, s0 + span)
    inb = (P[:, 0] > BX0 + 40) & (P[:, 0] < BX1 - 40) & (P[:, 1] > BY0 + 40) & (P[:, 1] < BY1 - 40)
    j = i0
    while j > 0 and inb[j - 1]:
        j -= 1
    lo = max(lo, S[j])
    j = i0
    while j < len(P) - 1 and inb[j + 1]:
        j += 1
    hi = min(hi, S[j])
    m = (S >= lo) & (S <= hi)
    nrm, _ = normals(P)
    Q = resample(P[m] + nrm[m] * lane, 3.0)
    QS = arclen(Q)
    stops = []
    if stop_xy is not None:
        k = int(np.argmin(np.hypot(Q[:, 0] - stop_xy[0], Q[:, 1] - stop_xy[1])))
        stops.append(dict(s=round(float(QS[k]), 1), wait=wait, dock=[round(float(v), 2) for v in dock], stack=[round(float(v), 2) for v in stack], porters=porters))
    return dict(kind=kind, river=name, pts=Q, stops=stops, speed=speed, label=label)


DS = 'situs-istana-darussalam'
jx, jy = to_world(DS, 8.0, 37.0)
_c = np.array(to_world(DS, 8.0, 37.5))
_r = river_named('Terusan Istana (perkiraan)')
_, _ci = _r['tree'].query(_c)
_cn, _ = normals(_r['pts'])
_side = 1.0 if np.dot(_cn[_ci], np.array([PLACE[DS][0], PLACE[DS][1]]) - _r['pts'][_ci]) > 0 else -1.0
ROUTES = [
    make_route('Terusan Istana (perkiraan)', (jx, jy), _side * 3.2, 'perahu', stop_xy=(jx, jy),
               dock=to_world(DS, 8.0, 31.5), stack=to_world(DS, 15.0, 21.0), wait=50, speed=1.8, label='Perahu dagang Melayu'),
    make_route('Sungai Batang Serangan', DERMAGA_PC, 0.0, 'tongkang', stop_xy=DERMAGA_PC, dock=DERMAGA_PC - _ne * 13.0,
               stack=BANK_PC + _ne * 5.0 - _bd[_bi] * 7.0, wait=55, speed=1.6, label='Tongkang Tionghoa'),
    make_route('Sungai Batang Serangan', DERMAGA_PC, 0.0, 'kapal_api', speed=3.2, label='Kapal api sungai'),
    make_route('Sungai Mati (alur lama)', DERMAGA_LP, 0.0, 'perahu', stop_xy=DERMAGA_LP, dock=DERMAGA_LP - _nw * 7.0,
               stack=BANK_LP + _nw * 6.0, wait=40, speed=1.7, label='Perahu di alur dekat Lapas'),
    make_route('Terusan Istana (perkiraan)', (120, 384), -4.0, 'sampan', speed=1.1, free=True),
    make_route('Sungai Mati (alur lama)', (330, 100), -6.0, 'sampan', speed=1.0, free=True),
    make_route('Sungai Batang Serangan', (-500, 0), -14.0, 'sampan', speed=1.2, free=True),
]
# jalur lajur kanan/kiri untuk kapal yang berpapasan di Batang Serangan
_bsn, _ = normals(ROUTES[1]['pts'])
ROUTES[1]['pts'] = ROUTES[1]['pts'] + _bsn * 0.0
_east = 1.0 if np.dot(normals(river_named('Sungai Batang Serangan')['pts'])[0][_bi], _ne) > 0 else -1.0
for k, lane in ((1, _east * 10.0), (2, -_east * 9.0)):
    rr = ROUTES[k]
    base = river_named('Sungai Batang Serangan')
    Q = rr['pts']
    nq, _ = normals(Q)
    rr['pts'] = Q + nq * lane
for k, lane in ((3, (1.0 if np.dot(normals(river_named('Sungai Mati (alur lama)')['pts'])[0][_si], _nw) > 0 else -1.0) * 6.0),):
    Q = ROUTES[k]['pts']
    nq, _ = normals(Q)
    ROUTES[k]['pts'] = Q + nq * lane
for rr in ROUTES:  # titik henti dihitung ulang setelah pergeseran lajur
    QS = arclen(rr['pts'])
    for st_ in rr['stops']:
        k = int(np.argmin(np.hypot(rr['pts'][:, 0] - st_['dock'][0], rr['pts'][:, 1] - st_['dock'][1])))
        st_['s'] = round(float(QS[k]), 1)

SHIPS = []  # kapal tambat (diam)
for (nm, xy, off, kind, drot) in (
        ('Terusan Istana (perkiraan)', to_world(DS, 52.0, 37.0), -_side * 4.0, 'tongkang', math.pi),
        ('Terusan Istana (perkiraan)', to_world(DS, -32.0, 37.0), _side * 5.0, 'sampan', 0.2),
        ('Sungai Batang Serangan', (-560, -150), 8.0, 'perahu', 0.0),
        ('Sungai Mati (alur lama)', (600, 400), 0.0, 'tongkang', 0.0),
        ('Sungai Mati (alur lama)', (60, -392), 4.0, 'sampan', 0.4)):
    x, y, a = nearest_on(nm, xy[0], xy[1], off)
    SHIPS.append(dict(kind=kind, x=x, y=y, rot=a + drot, label=None))
for k, rr in enumerate(ROUTES):
    Q = rr['pts']
    a = math.atan2(Q[1][1] - Q[0][1], Q[1][0] - Q[0][0])
    SHIPS.append(dict(kind=rr['kind'], x=float(Q[0][0]), y=float(Q[0][1]), rot=a, label=None, route=k))
# singkirkan nipah di sekitar kapal, lintasan, dan dermaga
SP = np.vstack([np.array([[s_['x'], s_['y']] for s_ in SHIPS] + [[jx, jy], list(DERMAGA_PC), list(DERMAGA_LP)])] +
               [rr['pts'] for rr in ROUTES if rr['kind'] != 'sampan'])
st = cKDTree(SP)
d, _ = st.query(np.array([[q[0], q[1]] for q in INST['nipah']]))
INST['nipah'] = [q for q, dd in zip(INST['nipah'], d) if dd > 14]

# ------------------------------------------------------------------ bangunan tambahan (tanpa halaman sendiri)
EXTRAS = [
    dict(kind='gapura', x=152.0, y=258.0, h=101.0, name='Gapura Timur Istana'),
    dict(kind='keamanan', x=250.0, y=262.0, h=12.0, name='Gedung Keamanan Kesultanan'),
    dict(kind='rumah_darus', x=180.0, y=45.0, h=245.0, name='Rumah Keluarga Darus'),
    dict(kind='tepekong', x=float(TEPEKONG[0]), y=float(TEPEKONG[1]), h=H_RIVER_PC, name='Tepekong Tua'),
    dict(kind='dermaga', x=float(DERMAGA_PC[0]), y=float(DERMAGA_PC[1]), h=H_RIVER_PC, name='Dermaga Pecinan'),
    dict(kind='dermaga_kecil', x=float(DERMAGA_LP[0]), y=float(DERMAGA_LP[1]), h=H_RIVER_LP, name=None),
]

# ------------------------------------------------------------------ data kehidupan (untuk animasi di peramban)
_core = [rr for rr in ROAD_RUNS if len(rr['pts']) >= 6 and np.hypot(*(np.mean(rr['pts'], 0) - np.array([0.0, 150.0]))) < 620]
_core.sort(key=lambda rr: -len(rr['pts']))
WALK = [rr['pts'][::3] for rr in _core[:140]]
LAWN = [to_world('masjid-azizi', lx, ly) for (lx, ly) in ((-43, -76), (13, -76), (13, -40), (-43, -40))]
MARKET = []
for ri, rk in enumerate(RUKO):
    for t in (-5.0, 5.0):
        if hkey(ri, 'm%d' % t) < 0.6:
            x = rk['x'] + rk['along'][0] * t + rk['front'][0] * 2.2
            y = rk['y'] + rk['along'][1] * t + rk['front'][1] * 2.2
            MARKET.append((x, y, math.atan2(-rk['front'][1], -rk['front'][0])))
for t in (-20, -12, -4, 4, 12, 20):
    x, y = to_world('komplek-pertokoan', t, -4.0)
    MARKET.append((x, y, theta(PLACE['komplek-pertokoan'][2]) + math.pi / 2))
SULTAN = [to_world(DS, lx, ly) for (lx, ly) in ((-6, -27), (-6, -62), (6, -62), (6, -27))]
CARTS = []
for r in ROADS:
    if r['name'] == 'Jalan Raya Lintas Sumatera' and len(r['pts']) > 40:
        P = r['pts']
        m = (P[:, 0] > BX0 + 40) & (P[:, 0] < BX1 - 40) & (P[:, 1] > BY0 + 40) & (P[:, 1] < BY1 - 40)
        if m.sum() > 40:
            CARTS.append(P[m][::2])

# ------------------------------------------------------------------ simpan
from scipy.interpolate import LinearNDInterpolator
_TI = LinearNDInterpolator(TP, TZ, fill_value=0.0)


def zat(P):
    P = np.asarray(P, float).reshape(-1, 2)
    return _TI(P)


for k, L in INST.items():
    if L:
        z = zat([[q[0], q[1]] for q in L])
        INST[k] = [(q[0], q[1], float(zz), q[2], q[3]) for q, zz in zip(L, z)]
hz = zat(HP) if len(HP) else []
for hh, zz in zip(HOUSES, hz):
    hh['z'] = float(max(zz, -0.05))

DATA = dict(PLACE=PLACE, RIVERS=[dict(name=r['name'], pts=r['pts'], half=r['half'], kind=r['kind']) for r in RIVERS],
            TP=TP, TZ=TZ, TF=F, TCOL=TCOL, ROAD_RUNS=ROAD_RUNS, BRIDGES=BRIDGES, HOUSES=HOUSES, INST=INST,
            SHIPS=SHIPS, EXTRAS=EXTRAS, BOUNDS=(BX0, BX1, BY0, BY1), WATER_Z=WATER_Z,
            RUKO=RUKO, ROUTES=ROUTES, WALK=WALK, LAWN=LAWN, MARKET=MARKET, SULTAN=SULTAN, CARTS=CARTS, PL_MID=PL_MID)
if __name__ == '__main__':
    pickle.dump(DATA, open(OUT + '/env_data.pkl', 'wb'))
    print('terrain verts', len(TP), 'tris', len(F))
    print('roads runs', len(ROAD_RUNS), 'bridges', len(BRIDGES), [(b['river'], len(b['pts'])) for b in BRIDGES])
    print('houses', len(HOUSES), {p: sum(1 for q in HOUSES if q['proto'] == p) for p in set(q['proto'] for q in HOUSES)})
    print('inst', {k: len(v) for k, v in INST.items()})
    print('ships', len(SHIPS))
