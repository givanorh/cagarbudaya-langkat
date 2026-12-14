"""Bangun lingkungan kawasan Tanjung Pura (sekitar 1920-an) dengan bpy dan ekspor glTF:
  out/raw/env-base.gltf  : medan, air, jalan, jembatan, kapal, bangunan tambahan
  out/raw/env-props.gltf : prototipe rumah kampung dan vegetasi (diinstans di peramban)
  out/env.json           : penempatan aset, instans, label"""
import sys, os, json, math, pickle
sys.path.insert(0, '/home/claude/web3d')
sys.path.insert(0, '/home/claude/web3d/env')
import numpy as np
import bpy
import lib
from lib import G, Kit, PI, balustrade_line, lattice_x, finial
import assets_b as B
import assets_c as CC

OUT = '/home/claude/web3d/out'
D = pickle.load(open(OUT + '/env_data.pkl', 'rb'))
WZ = D['WATER_Z']
rng = np.random.default_rng(7)

lib.WEBMAT.update({
    'ground': ('ground', 7.0, '#ffffff', 0.95, 0, False),
    'laterite': ('dirt', 3.0, '#d9a77c', 0.95, 0, True),
    'banana_leaf': (None, 1, '#6f9e2e', 0.6, 0, False),
    'bamboo': (None, 1, '#8f9a3e', 0.6, 0, False),
    'rubber_bark': ('bark', 1.0, '#a79c8a', 0.9, 0, True),
})
DOUBLE = {'frond', 'tree', 'tree2', 'bush', 'flower', 'sail', 'sail_brown', 'yellow_cloth', 'grass_blade', 'banana_leaf', 'bamboo'}


def make_ground_texture():
    p = os.path.join(lib.TEX, 'ground.jpg')
    if os.path.exists(p):
        return
    from PIL import Image
    n = 512
    r = np.random.default_rng(3)
    acc = np.zeros((n, n))
    for k, amp in ((8, 1.0), (16, 0.6), (32, 0.4), (64, 0.25), (128, 0.15)):
        f = np.fft.fft2(r.normal(size=(n, n)))
        fx = np.fft.fftfreq(n)[:, None] * n
        fy = np.fft.fftfreq(n)[None, :] * n
        rr = np.hypot(fx, fy)
        filt = np.exp(-((rr - k) / (k * 0.5)) ** 2)
        layer = np.real(np.fft.ifft2(f * filt))
        acc += amp * layer / (layer.std() + 1e-9)
    acc = (acc - acc.mean()) / acc.std()
    speck = (r.random((n, n)) < 0.02) * r.uniform(-0.6, 0.6, (n, n))
    img = np.clip(0.86 + 0.07 * acc + 0.1 * speck, 0, 1)
    Image.fromarray((img * 255).astype(np.uint8), 'L').convert('RGB').save(p, quality=86)


def export(path_noext, vcol=False):
    d = os.path.dirname(path_noext)
    os.makedirs(d, exist_ok=True)
    kw = dict(filepath=path_noext + '.gltf', export_format='GLTF_SEPARATE', export_texture_dir='tex',
              export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
              export_yup=True, use_visible=False, export_animations=False)
    tries = []
    if vcol:
        tries = [dict(export_vertex_color='ACTIVE'), dict(export_colors=True), {}]
    else:
        tries = [dict(export_vertex_color='NONE'), {}]
    for extra in tries:
        try:
            bpy.ops.export_scene.gltf(**kw, **extra)
            break
        except TypeError as e:
            print('retry export', e)
    gp = path_noext + '.gltf'
    j = json.load(open(gp, encoding='utf-8'))
    for m in j.get('materials', []):
        key = m.get('name', '')[2:]
        if key in lib.WEBMAT:
            tex, tile, hexc, rough, metal, nrm = lib.WEBMAT[key]
            pbr = m.setdefault('pbrMetallicRoughness', {})
            pbr['baseColorFactor'] = list(G['col'](hexc))
            pbr['roughnessFactor'] = rough
            pbr['metallicFactor'] = metal
            if key in DOUBLE:
                m['doubleSided'] = True
    json.dump(j, open(gp, 'w', encoding='utf-8'))
    return gp


def mesh_obj(name, verts, faces, matkey, coll, uv=None, colors=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    me.validate()
    if uv is not None:
        ul = me.uv_layers.new(name='UVMap')
        li = np.zeros(len(me.loops), dtype=np.int32)
        me.loops.foreach_get('vertex_index', li)
        ul.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    if colors is not None:
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
        rgba = np.concatenate([np.asarray(colors, np.float32), np.ones((len(colors), 1), np.float32)], 1)
        ca.data.foreach_set('color', rgba.ravel())
        me.color_attributes.active_color = ca
    me.materials.append(G['MAT'][matkey])
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def zat(P):
    import env_data as E
    return E.zat(P)


# =========================================================================== BASIS
def build_base():
    root = lib.fresh()
    C = G['new_coll']('Kawasan', root)
    # ---- medan
    TP, TZ, F = D['TP'], D['TZ'], D['TF']
    V = np.column_stack([TP, TZ])
    col_lin = np.power(D['TCOL'], 2.2)
    mesh_obj('Medan', V, F, 'ground', C, uv=TP / 7.0, colors=col_lin, smooth=True)
    # ---- air
    WV, WF = [], []
    for r in D['RIVERS']:
        P = np.asarray(r['pts'])
        d = np.gradient(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1)
        w = r['half'] + 2.2
        base = len(WV)
        for p, n in zip(P, nrm):
            WV.append((p[0] + n[0] * w, p[1] + n[1] * w, WZ))
            WV.append((p[0] - n[0] * w, p[1] - n[1] * w, WZ))
        for i in range(len(P) - 1):
            a = base + 2 * i
            WF.append((a, a + 1, a + 3, a + 2))
    WV = np.array(WV)
    mesh_obj('Air', WV, WF, 'water', C, uv=WV[:, :2] / 12.0, smooth=False)
    # ---- jalan
    K = Kit('Jalan')
    for rr in D['ROAD_RUNS']:
        P = np.asarray(rr['pts'], float)
        if len(P) < 2:
            continue
        d = np.gradient(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        nrm = np.stack([-d[:, 1], d[:, 0]], 1)
        L = P + nrm * rr['half']
        R = P - nrm * rr['half']
        zl, zr = zat(L) + 0.07, zat(R) + 0.07
        v, f = [], []
        for i in range(len(P)):
            v += [(L[i][0], L[i][1], zl[i]), (R[i][0], R[i][1], zr[i])]
        for i in range(len(P) - 1):
            a = 2 * i
            f.append((a, a + 1, a + 3, a + 2))
        K['laterite'].add(v, f)
    # ---- jembatan
    for b in D['BRIDGES']:
        P = np.asarray(b['pts'], float)
        n = len(P)
        d = np.gradient(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        nrm = np.stack([-d[:, 1], d[:, 0]], 1)
        hw = b['half']
        z0 = max(float(zat(P[:1])[0]), -0.2) + 0.08
        z1 = max(float(zat(P[-1:])[0]), -0.2) + 0.08
        t = np.linspace(0, 1, n)
        zc = z0 + (z1 - z0) * t + 0.6 * np.sin(np.pi * t)
        v, f = [], []
        for i in range(n):
            for sg in (1, -1):
                q = P[i] + nrm[i] * hw * sg
                v.append((q[0], q[1], zc[i]))
            for sg in (1, -1):
                q = P[i] + nrm[i] * hw * sg
                v.append((q[0], q[1], zc[i] - 0.3))
        for i in range(n - 1):
            a, c = 4 * i, 4 * (i + 1)
            f += [(a, a + 1, c + 1, c), (a + 2, c + 2, c + 3, a + 3), (a, c, c + 2, a + 2), (a + 1, a + 3, c + 3, c + 1)]
        K['floor'].add(v, f)
        # tiang sandaran dan pegangan
        for sg in (1, -1):
            rail = []
            for i in range(n):
                q = P[i] + nrm[i] * (hw - 0.1) * sg
                rail.append((q[0], q[1], zc[i] + 1.0))
                if i % 2 == 0:
                    K['wood_dark'].box(q[0] - 0.08, q[1] - 0.08, zc[i] - 0.05, q[0] + 0.08, q[1] + 0.08, zc[i] + 1.05)
            for i in range(n - 1):
                G['tube'](K['wood_dark'], rail[i], rail[i + 1], 0.06, 0.06, 4)
        # tiang pancang di air
        for i in range(1, n - 1, 3):
            zt = float(zat(P[i:i + 1])[0])
            if zt > -0.4:
                continue
            for sg in (1, -1):
                q = P[i] + nrm[i] * (hw - 0.3) * sg
                K['wood_dark'].cyl(q[0], q[1], -3.2, zc[i] - 0.3, 0.16, 0.14, 6)
            qa, qb = P[i] + nrm[i] * hw, P[i] - nrm[i] * hw
            K['wood_dark'].add([(qa[0], qa[1], zc[i] - 0.6), (qb[0], qb[1], zc[i] - 0.6), (qb[0], qb[1], zc[i] - 0.3), (qa[0], qa[1], zc[i] - 0.3)], [(0, 1, 2, 3)])
    K.emit(C)
    # ---- kapal
    builders = {'perahu': B.perahu_layar, 'tongkang': B.tongkang, 'kapal_api': B.kapal_api,
                'sampan': lambda K, cx, cy: B.sampan(K, cx, cy)}
    for i, s in enumerate(D['SHIPS']):
        P0 = G['new_root']('Kapal_%02d' % i, C, (s['x'], s['y'], WZ), s['rot'])
        KK = Kit('Kapal_%02d' % i)
        builders[s['kind']](KK, 0.0, 0.0)
        KK.emit(C, P0)
    # ---- bangunan tambahan
    import env_data as E
    for e in D['EXTRAS']:
        P0 = G['new_root']('X_' + e['kind'], C, (e['x'], e['y'], float(max(zat([[e['x'], e['y']]])[0], 0.0))), E.theta(e['h']))
        KK = Kit('X_' + e['kind'])
        {'gapura': gapura, 'keamanan': keamanan, 'rumah_darus': rumah_darus, 'tepekong': tepekong_x,
         'dermaga': lambda K: dermaga(K, 15.0, 5.0, True), 'dermaga_kecil': lambda K: dermaga(K, 8.0, 3.0, False)}[e['kind']](KK)
        KK.emit(C, P0)
    return root


# =========================================================================== BANGUNAN TAMBAHAN
def gapura(K):
    for sx in (-1, 1):
        x = sx * 2.6
        K['plaster_white'].box(x - 0.55, -0.55, 0, x + 0.55, 0.55, 0.5)
        K['plaster_white'].box(x - 0.42, -0.42, 0.5, x + 0.42, 0.42, 3.8)
        K['yel'].box(x - 0.5, -0.5, 3.6, x + 0.5, 0.5, 3.85)
        K['green_dark'].frustum(x, 0, 3.85, 1.0, 1.0, 4.4, 0.2, 0.2)
        finial(K, x, 0, 4.4, 0.35, crescent=False)
        # pagar rendah ke samping
        for k in range(6):
            a = sx * (3.2 + k * 2.0)
            K['plaster_white'].box(a - 0.18, -0.18, 0, a + 0.18, 0.18, 1.3)
        K['plaster_white'].box(min(sx * 3.1, sx * 13.4), -0.12, 0, max(sx * 3.1, sx * 13.4), 0.12, 0.55)
        for k in range(40):
            a = sx * (3.3 + k * 0.25)
            K['green_dark'].box(a - 0.025, -0.025, 0.55, a + 0.025, 0.025, 1.15)
    K['yel'].box(-3.0, -0.45, 3.85, 3.0, 0.45, 4.1)
    K['green_dark'].add([(-3.4, -1.0, 4.1), (3.4, -1.0, 4.1), (3.4, 1.0, 4.1), (-3.4, 1.0, 4.1), (-2.6, 0, 5.4), (2.6, 0, 5.4)],
                        [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)])
    G['tebar_layar'](K, 'S', -1.0, 0.0, 4.15, 2.0, 1.1, 0.0, 'yel', 'green_dark')
    K['yel'].ribbon('S', -1.02, [(-2.7, 4.1), (0, 5.45), (2.7, 4.1)], 0.12, 0, 0.05)


def keamanan(K):
    X0, X1, Y0, Y1 = -13.0, 13.0, -4.0, 4.5
    K['mas'].box(X0 - 0.3, Y0 - 2.8, 0, X1 + 0.3, Y1 + 0.3, 0.45)
    K['plaster_cream'].box(X0, Y0, 0.45, X1, Y1, 4.2)
    for face, c, u0, u1 in G['rect_faces'](X0, Y0, X1, Y1):
        K['stone_grey'].fbox(face, c, u0, u1, 0.45, 1.0, 0, 0.04)
        n = max(1, round((u1 - u0) / 2.6))
        for i in range(n):
            uc = u0 + (u1 - u0) * (i + 0.5) / n
            K['green_dark'].fbox(face, c, uc - 0.55, uc + 0.55, 1.2, 3.3, 0, 0.06)
            K['white'].fbox(face, c, uc - 0.65, uc + 0.65, 3.3, 3.45, 0, 0.08)
    for x in np.linspace(X0 + 0.2, X1 - 0.2, 10):
        K['column'].cyl(x, Y0 - 2.5, 0.45, 3.9, 0.16, 0.15, 8)
    K['plaster_cream'].box(X0 - 0.2, Y0 - 2.8, 3.9, X1 + 0.2, Y0, 4.2)
    K['zinc'].hip(X0 - 0.2, Y0 - 2.8, X1 + 0.2, Y1, 4.2, 2.6, 0.8)
    K['green_paint'].box(-0.15, Y0 - 9.0, 0, 0.15, Y0 - 8.7, 8.0)
    K['red_lacq'].box(0.15, Y0 - 8.9, 6.8, 1.6, Y0 - 8.8, 7.8)


def tepekong_x(K):
    B.tepekong(K, 0.0, 2.4)
    for k in range(4):
        K['red_lacq'].cyl(-4.5 + 3 * k, -1.2, 3.0, 3.6, 0.28, 0.28, 10)  # lampion


def dermaga(K, L, W, cargo):
    K['floor'].box(-W / 2, -L, 0.05, W / 2, 1.5, 0.3)
    for y in range(0, int(L) + 1, 2):
        for x in (-W / 2 + 0.2, W / 2 - 0.2):
            K['wood_dark'].cyl(x, -y, -3.0, 0.25, 0.14, 0.13, 6)
    for (x, y) in ((-W / 2 + 0.3, -L + 0.3), (W / 2 - 0.3, -L + 0.3), (-W / 2 + 0.3, -L / 2), (W / 2 - 0.3, -L / 2)):
        K['black_paint'].cyl(x, y, 0.3, 0.8, 0.13, 0.11, 8)
    if cargo:
        for j in range(8):
            K['sack'].sphere(-1.2 + (j % 4) * 0.62, -2.0 - (j // 4) * 0.62, 0.62, 0.32, 8)
        K['crate'].box(1.0, -4.5, 0.3, 2.0, -3.5, 1.2)
        K['crate'].box(1.1, -4.4, 1.2, 1.9, -3.6, 1.9)
        K['zinc'].add([(-W / 2 - 0.5, 1.5, 3.2), (W / 2 + 0.5, 1.5, 3.2), (W / 2 + 0.5, -4.0, 2.6), (-W / 2 - 0.5, -4.0, 2.6)], [(0, 1, 2, 3)])
        for (x, y) in ((-W / 2, 1.2), (W / 2, 1.2), (-W / 2, -3.8), (W / 2, -3.8)):
            K['wood_dark'].box(x - 0.1, y - 0.1, 0.3, x + 0.1, y + 0.1, 3.1)


def rumah_darus(K):
    house_panggung(K, L=13.0, W=8.5, post_h=1.9, wall_h=2.9, roof='zinc', wall='wood_cream', trim='yel', serambi=True)


# =========================================================================== PROTOTIPE RUMAH
def house_panggung(K, L=9.0, W=6.0, post_h=1.6, wall_h=2.6, roof='thatch', wall='wood_nat', trim=None, serambi=True, steep=None, hip=False):
    y0, y1 = -L / 2, L / 2
    x0, x1 = -W / 2, W / 2
    nx, ny = 3, max(3, int(L / 3) + 1)
    for i in range(nx):
        for j in range(ny):
            x = x0 + 0.15 + (W - 0.3) * i / (nx - 1)
            y = y0 + 0.15 + (L - 0.3) * j / (ny - 1)
            K['mas'].box(x - 0.22, y - 0.22, -0.3, x + 0.22, y + 0.22, 0.25)
            K['wood_dark'].box(x - 0.1, y - 0.1, 0.25, x + 0.1, y + 0.1, post_h)
    K['floor'].box(x0 - 0.1, y0 - 0.1, post_h - 0.15, x1 + 0.1, y1 + 0.1, post_h)
    zt = post_h + wall_h
    K[wall].box(x0, y0, post_h, x1, y1, zt)
    # jendela berdaun dan pintu
    for face, c, u0, u1 in G['rect_faces'](x0, y0, x1, y1):
        n = max(1, int((u1 - u0) / 2.6))
        for k in range(n):
            uc = u0 + (u1 - u0) * (k + 0.5) / n
            if face == 'S' and abs(uc) < 0.8:
                K['wood_dark'].fbox(face, c, uc - 0.5, uc + 0.5, post_h, post_h + 2.1, 0, 0.04)
                continue
            K['shadow'].fbox(face, c, uc - 0.45, uc + 0.45, post_h + 0.7, post_h + 1.9, 0, 0.02)
            K['wood_dark'].fbox(face, c, uc - 0.95, uc - 0.47, post_h + 0.7, post_h + 1.9, 0, 0.05)
            K['wood_dark'].fbox(face, c, uc + 0.47, uc + 0.95, post_h + 0.7, post_h + 1.9, 0, 0.05)
        if trim:
            K[trim].fbox(face, c, u0, u1, zt - 0.2, zt, 0, 0.04)
    ov = 0.8
    if hip:
        K[roof].hip(x0, y0, x1, y1, zt, W * 0.45, ov)
    else:
        h = W * (steep if steep else (0.6 if roof == 'thatch' else 0.45))
        K[roof].gable_y(x0 - ov, y0 - 0.7, x1 + ov, y1 + 0.7, zt, h)
        for (face, c) in (('S', y0), ('N', y1)):
            K[wall].panel(face, c, [(x0, zt), (x1, zt), (0, zt + h * W / (W + 2 * ov))], 0.0, 0.03)
            if trim:
                K[trim].ribbon(face, c - (0.7 if face == 'S' else -0.7), [(x0 - ov, zt - 0.05), (0, zt + h), (x1 + ov, zt - 0.05)], 0.16, -0.02, 0.06)
    if serambi:
        sp = post_h - 0.35
        sy0 = y0 - 2.6
        for x in (x0 + 0.5, x1 - 0.5):
            K['wood_dark'].box(x - 0.09, sy0 - 0.09, 0, x + 0.09, sy0 + 0.09, sp + 2.3)
            K['mas'].box(x - 0.2, sy0 - 0.2, -0.3, x + 0.2, sy0 + 0.2, 0.2)
        K['floor'].box(x0 + 0.3, sy0 - 0.1, sp - 0.12, x1 - 0.3, y0, sp)
        if trim:
            lattice_x(K, trim, 'S', sy0, x0 + 0.5, -0.7, sp + 0.05, sp + 0.75, 0.0, 0.35, 0.03)
            lattice_x(K, trim, 'S', sy0, 0.7, x1 - 0.5, sp + 0.05, sp + 0.75, 0.0, 0.35, 0.03)
        rz = sp + 2.3
        K[roof].add([(x0 + 0.1, sy0 - 0.6, rz), (x1 - 0.1, sy0 - 0.6, rz), (x1 - 0.1, y0, zt - 0.1), (x0 + 0.1, y0, zt - 0.1)], [(0, 1, 2, 3)])
        K[roof].add([(x0 + 0.1, sy0 - 0.6, rz - 0.04), (x1 - 0.1, sy0 - 0.6, rz - 0.04), (x1 - 0.1, y0, zt - 0.14), (x0 + 0.1, y0, zt - 0.14)], [(3, 2, 1, 0)])
        # tangga
        n = max(3, int(sp / 0.3))
        for k in range(n):
            z = sp - (k + 1) * sp / (n + 1)
            yy = sy0 - 0.3 - k * 0.28
            K['wood_dark'].box(-0.55, yy - 0.14, z - 0.05, 0.55, yy + 0.14, z)
        for sx in (-0.6, 0.6):
            G['tube'](K['wood_dark'], (sx, sy0, sp), (sx, sy0 - 0.3 - n * 0.28, 0.0), 0.06, 0.06, 4)


def house_pondok(K):
    house_panggung(K, L=5.5, W=4.2, post_h=0.9, wall_h=2.2, roof='thatch', wall='wood_grey', serambi=False, steep=0.7)


def house_limas(K):
    house_panggung(K, L=7.0, W=6.0, post_h=1.3, wall_h=2.5, roof='thatch', wall='wood_nat', serambi=True, hip=True)


def kedai(K, roof='thatch', wall='wood_nat'):
    B.shop_unit(K, -2.8, 2.8, -5.0, 10.0, two=False, wall=wall, roof=roof, seed=hash(roof) % 7)


PROTO_HOUSES = {
    'panggung_atap': lambda K: house_panggung(K, 9.0, 6.0, 1.7, 2.6, 'thatch', 'wood_nat', None, True),
    'panggung_atap_b': lambda K: house_panggung(K, 9.5, 6.4, 1.8, 2.7, 'thatch', 'wood_grey', 'yel', True),
    'panggung_seng': lambda K: house_panggung(K, 9.5, 6.2, 1.6, 2.7, 'zinc', 'wood_cream', 'green_dark', True),
    'panggung_seng_b': lambda K: house_panggung(K, 10.0, 6.5, 1.8, 2.8, 'zinc', 'wood_green', 'white', True),
    'panggung_besar': lambda K: house_panggung(K, 13.0, 7.6, 2.0, 2.9, 'thatch', 'wood_nat', 'yel', True),
    'limas_kecil': house_limas,
    'pondok': house_pondok,
    'kedai_atap': lambda K: kedai(K, 'thatch', 'wood_nat'),
    'kedai_seng': lambda K: kedai(K, 'zinc', 'wood_cream'),
}
def ruko_block(K, i0):
    CC.ruko_row(K, -9.2, 4, 4.6, i0, 2.2, 16.0)


PROTO_HOUSES.update({'ruko_a': lambda K: ruko_block(K, 0), 'ruko_b': lambda K: ruko_block(K, 3), 'ruko_c': lambda K: ruko_block(K, 6)})
PROTO_LEN = {'panggung_atap': 9.0, 'panggung_atap_b': 9.5, 'panggung_seng': 9.5, 'panggung_seng_b': 10.0, 'panggung_besar': 13.0,
             'limas_kecil': 7.0, 'pondok': 5.5, 'kedai_atap': 12.0, 'kedai_seng': 12.0}


# =========================================================================== PROTOTIPE VEGETASI
def frond(K, key, base, ang, length, droop, width, rise=0.35, seg=7):
    bx, by, bz = base
    ca, sa = math.cos(ang), math.sin(ang)
    v, f = [], []
    for i in range(seg + 1):
        t = i / seg
        r = length * t
        z = bz + length * rise * t - droop * t * t * length
        w = width * math.sin(math.pi * min(1.0, t * 1.15)) * (1 - 0.3 * t)
        cx, cy = bx + ca * r, by + sa * r
        px, py = -sa, ca
        v += [(cx + px * w, cy + py * w, z - w * 0.35), (cx, cy, z), (cx - px * w, cy - py * w, z - w * 0.35)]
    for i in range(seg):
        a = 3 * i
        f += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    K[key].add(v, f)


def palm(K, H=11.0, lean=0.9, n=13, flen=4.6):
    pts = []
    for i in range(7):
        t = i / 6
        pts.append((lean * t * t, 0.15 * math.sin(t * 3), H * t))
    for a, b in zip(pts, pts[1:]):
        r0 = 0.24 - 0.1 * (a[2] / H)
        r1 = 0.24 - 0.1 * (b[2] / H)
        G['tube'](K['trunk'], a, b, r0, r1, 6)
    top = pts[-1]
    for k in range(n):
        ang = 2 * PI * k / n + 0.3 * math.sin(k * 2.1)
        frond(K, 'frond', top, ang, flen * (0.85 + 0.25 * ((k * 7) % 5) / 5), 0.75 + 0.15 * ((k * 3) % 4) / 4, 0.55, 0.32)
    for k in range(4):
        a = 2 * PI * k / 4
        K['hull_dark'].sphere(top[0] + 0.35 * math.cos(a), top[1] + 0.35 * math.sin(a), top[2] - 0.45, 0.2, 5)


def blob_tree(K, leaf, trunk_h, crown_r, crown_h, n_blobs=5, flat=1.0, bark='bark', seed=0):
    r = np.random.default_rng(seed)
    G['tube'](K[bark], (0, 0, 0), (0.1, 0.05, trunk_h), 0.35, 0.22, 6)
    for k in range(3):
        a = 2 * PI * k / 3 + 0.4
        G['tube'](K[bark], (0.1, 0.05, trunk_h * 0.85), (crown_r * 0.5 * math.cos(a), crown_r * 0.5 * math.sin(a), trunk_h + crown_h * 0.35), 0.18, 0.1, 5)
    for k in range(n_blobs):
        a = 2 * PI * k / n_blobs + r.uniform(-0.3, 0.3)
        rr = crown_r * (0.45 if k else 0.0) * r.uniform(0.8, 1.1)
        cz = trunk_h + crown_h * (0.45 + 0.25 * r.random())
        s = crown_r * (0.62 if k else 0.75) * r.uniform(0.85, 1.1)
        cx, cy = rr * math.cos(a), rr * math.sin(a)
        n0 = len(K[leaf].v)
        K[leaf].sphere(cx, cy, cz, s, 7)
        vv = K[leaf].v
        for i in range(n0, len(vv)):
            x, y, z = vv[i]
            vv[i] = (x, y, cz + (z - cz) * flat * 0.75)


def banana(K):
    G['tube'](K['banana_leaf'], (0, 0, 0), (0, 0, 2.2), 0.14, 0.1, 5)
    for k in range(7):
        ang = 2 * PI * k / 7
        frond(K, 'banana_leaf', (0, 0, 2.1 + 0.08 * k), ang, 2.0, 0.55, 0.32, 0.55, 5)


def nipah(K):
    for k in range(11):
        ang = 2 * PI * k / 11 + 0.2 * math.sin(k)
        frond(K, 'frond', (0.15 * math.cos(ang), 0.15 * math.sin(ang), 0.0), ang, 4.6 + 0.4 * (k % 3), 0.4, 0.42, 1.15, 7)


def bamboo(K):
    r = np.random.default_rng(5)
    for k in range(11):
        a = r.uniform(0, 2 * PI)
        rr = r.uniform(0.1, 0.8)
        b = (rr * math.cos(a), rr * math.sin(a), 0)
        tip = (b[0] + math.cos(a) * r.uniform(1.5, 3.2), b[1] + math.sin(a) * r.uniform(1.5, 3.2), r.uniform(8, 11))
        G['tube'](K['bamboo'], b, tip, 0.07, 0.03, 4)
        K['tree2'].sphere(tip[0] * 0.92, tip[1] * 0.92, tip[2] - 1.4, 1.3, 6)


PROTO_VEG = {
    'palm': lambda K: palm(K, 11.5, 0.9, 13, 4.8),
    'palm_b': lambda K: palm(K, 8.0, 1.6, 12, 4.2),
    'tree_a': lambda K: blob_tree(K, 'tree', 3.2, 4.6, 5.0, 6, 1.0, seed=1),
    'tree_b': lambda K: blob_tree(K, 'tree2', 3.8, 6.0, 3.2, 7, 0.65, seed=2),
    'tree_c': lambda K: blob_tree(K, 'tree', 7.5, 3.2, 6.5, 5, 1.2, seed=3),
    'banana': banana,
    'nipah': nipah,
    'rubber': lambda K: blob_tree(K, 'tree', 4.5, 2.4, 4.0, 4, 1.1, bark='rubber_bark', seed=4),
    'bamboo': bamboo,
}


def build_props():
    root = lib.fresh()
    C = G['new_coll']('Prototipe', root)
    stats = {}
    for name, fn in list(PROTO_HOUSES.items()) + list(PROTO_VEG.items()):
        P0 = G['new_root']('proto_' + name, C, (0, 0, 0), 0.0)
        K = Kit('p_' + name)
        fn(K)
        obs = K.emit(C, P0)
        stats[name] = sum(len(o.data.vertices) for o in obs)
    print('PROTO verts', stats)
    return root


def write_json():
    import env_data as E
    inst = {}
    for k, L in D['INST'].items():
        inst[k] = [round(v, 2) for q in L for v in (q[0], q[1], q[2], q[3], q[4])]
    for hh in D['HOUSES']:
        s = float(np.clip(hh['L'] / PROTO_LEN[hh['proto']], 0.8, 1.25))
        inst.setdefault(hh['proto'], [])
        inst[hh['proto']] += [round(hh['x'], 2), round(hh['y'], 2), round(hh['z'], 2), round(E.theta(hh['h']), 3), round(s, 2)]
    for rk in D['RUKO']:
        z = float(max(zat([[rk['x'], rk['y']]])[0], -0.03))
        inst.setdefault(rk['proto'], [])
        inst[rk['proto']] += [round(rk['x'], 2), round(rk['y'], 2), round(z, 2), round(E.theta(rk['h']), 3), 1.0]
    sites = {}
    for slug, (x, y, h) in E.PLACE.items():
        z = float(max(zat([[x, y]])[0], -0.03))
        sites[slug] = dict(x=x, y=y, z=round(z, 2), rot=round(E.theta(h), 4), heading=h)
        if slug in E.NOPLACE:
            mx, my = D['PL_MID']
            sites[slug].update(noplace=True, x=round(float(mx), 1), y=round(float(my), 1), z=0.0)
    labels = []
    for r in D['RIVERS']:
        P = np.asarray(r['pts'])
        p = P[int(len(P) * (0.42 if 'Batang' in r['name'] else 0.5))]
        if 'Saluran' in r['name']:
            p = P[len(P) // 2]
        labels.append(dict(text=r['name'], x=round(float(p[0]), 1), y=round(float(p[1]), 1), z=1.5, kind='air'))
    for e in D['EXTRAS']:
        if e.get('name'):
            labels.append(dict(text=e['name'], x=round(e['x'], 1), y=round(e['y'], 1), z=7.0, kind='bangunan'))
    labels.append(dict(text='Lapas Kelas II Tanjung Pura (lokasi kini)', x=287, y=-62, z=3.0, kind='rujukan'))
    mini = dict(rivers=[], roads=[])
    for r in D['RIVERS']:
        P = np.asarray(r['pts'])[::6]
        mini['rivers'].append(dict(w=round(r['half'] * 2), p=[round(float(v)) for q in P for v in q]))
    for rr in D['ROAD_RUNS']:
        if rr['hw'] in ('trunk', 'primary', 'secondary', 'tertiary') and len(rr['pts']) > 3:
            P = np.asarray(rr['pts'])[::4]
            mini['roads'].append([round(float(v)) for q in P for v in q])
    def flat(P):
        return [round(float(v), 1) for q in P for v in q]
    routes = []
    for k, rr in enumerate(D['ROUTES']):
        ship = [i for i, s_ in enumerate(D['SHIPS']) if s_.get('route') == k][0]
        routes.append(dict(node='Kapal_%02d' % ship, kind=rr['kind'], speed=rr['speed'], label=rr['label'], pts=flat(rr['pts']),
                           stops=rr['stops']))
    def zpts(P):
        P = np.asarray(P, float)
        z = zat(P)
        return [round(float(v), 2) for q, zz in zip(P, z) for v in (q[0], q[1], max(float(zz), -0.03))]
    life = dict(walk=[zpts(w) for w in D['WALK']], lawn=flat(D['LAWN']),
                market=[[round(float(m[0]), 1), round(float(m[1]), 1), round(float(m[2]), 3)] for m in D['MARKET']],
                sultan=zpts(D['SULTAN']), carts=[zpts(c) for c in D['CARTS']])
    J = dict(version=2, mini=mini, routes=routes, life=life, origin=dict(lat=3.8925, lon=98.4245, note='x timur, y utara (meter)'), water_z=WZ,
             bounds=D['BOUNDS'], sites=sites, instances=inst, labels=labels,
             hide_in_kawasan={'komplek-pertokoan-lama': ['M_water', 'M_asphalt'], 'komplek-pertokoan': ['M_asphalt'],
                              'situs-istana-darussalam': []})
    json.dump(J, open(OUT + '/env.json', 'w'), separators=(',', ':'))
    print('JSON instances', {k: len(v) // 5 for k, v in inst.items()})


if __name__ == '__main__':
    make_ground_texture()
    what = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['base', 'props', 'json']
    if 'base' in what:
        build_base()
        export(OUT + '/raw/env-base', vcol=True)
        print('BASE ok')
    if 'props' in what:
        build_props()
        export(OUT + '/raw/env-props')
        print('PROPS ok')
    if 'json' in what:
        write_json()
