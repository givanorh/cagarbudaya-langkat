# -*- coding: utf-8 -*-
"""Pustaka bersama: geometri dari build_istana.py + material bertekstur glTF + UV proyeksi."""
import bpy, bmesh, math, os, json, random

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'tex')
NS = {'__name__': 'istana_lib'}
exec(compile(open('/home/claude/istana/build_istana.py', encoding='utf-8').read(), 'build_istana.py', 'exec'), NS)
G = NS  # ruang nama geometri bersama
MB, Kit, PI = G['MB'], G['Kit'], math.pi
col, lin = G['col'], G['lin']

# kunci: (tekstur, ubin m, warna hex, kekasaran, metalik, normal?)
WEBMAT = {
    # Istana Darussalam
    'ds_wall': ('siding', 1.52, '#7cbf3c', 0.75, 0, True),
    'ds_wall2': ('plaster', 2.0, '#4e9d2c', 0.7, 0, False),
    'ds_trim': (None, 1, '#1f6e2c', 0.55, 0, False),
    'yel': (None, 1, '#f4d81c', 0.5, 0, False),
    'yel2': (None, 1, '#c9a514', 0.55, 0, False),
    'ds_roof': ('shingle', 1.84, '#8c6c4e', 0.85, 0, True),
    'mas': ('plaster', 2.2, '#e4dbc0', 0.9, 0, True),
    'shadow': (None, 1, '#2c2a26', 0.95, 0, False),
    'floor': ('planks', 1.2, '#9a6a3f', 0.6, 0, True),
    'door': ('siding', 0.8, '#21722e', 0.5, 0, True),
    'carve': (None, 1, '#efc92a', 0.35, 0.25, False),
    # Istana Darul Aman
    'da_wall': ('plaster', 2.4, '#f2de22', 0.75, 0, True),
    'da_green': (None, 1, '#2f9a3c', 0.45, 0, False),
    'da_win': ('siding', 0.6, '#1d6a2b', 0.45, 0, True),
    'da_roof': ('shingle', 1.92, '#5a5f66', 0.8, 0, True),
    'dome': (None, 1, '#151515', 0.25, 0.6, False),
    'gold': (None, 1, '#d8b23a', 0.25, 0.9, False),
    'rail_brown': (None, 1, '#7b3b26', 0.6, 0, False),
    'column': ('plaster', 2.0, '#efe8d2', 0.8, 0, True),
    # lanskap & umum
    'grass': ('grass', 6.0, '#ffffff', 0.95, 0, False),
    'asphalt': ('dirt', 5.0, '#ffffff', 0.95, 0, True),
    'water': (None, 1, '#1d4a5c', 0.05, 0, False),
    'bank': ('dirt', 4.0, '#9a8a70', 0.95, 0, True),
    'concrete': ('plaster', 2.0, '#b7b3a8', 0.9, 0, True),
    'trunk': ('bark', 1.0, '#8a7d68', 0.9, 0, True),
    'bark': ('bark', 1.0, '#6b5a48', 0.9, 0, True),
    'frond': (None, 1, '#3f7f22', 0.6, 0, False),
    'tree': (None, 1, '#2f6a1d', 0.65, 0, False),
    'tree2': (None, 1, '#4a8a2a', 0.65, 0, False),
    'tree_core': (None, 1, '#1d3d12', 0.9, 0, False),
    'bush': (None, 1, '#36752a', 0.65, 0, False),
    'flower': (None, 1, '#d8307a', 0.5, 0, False),
    'grass_blade': (None, 1, '#4e7d22', 0.6, 0, False),
    'lamp_post': (None, 1, '#1e1f22', 0.35, 0.7, False),
    'lamp_glass': (None, 1, '#fff3cf', 0.2, 0, False),
    'white': (None, 1, '#eeeeea', 0.55, 0, False),
    # bahan tambahan aset baru
    'plaster_white': ('plaster', 2.2, '#f1efe6', 0.85, 0, True),
    'plaster_cream': ('plaster', 2.2, '#e9dcae', 0.85, 0, True),
    'plaster_yellow': ('plaster', 2.4, '#f0d63a', 0.8, 0, True),
    'marble': ('marble', 1.6, '#ffffff', 0.25, 0, False),
    'brick': ('brick', 0.92, '#ffffff', 0.9, 0, True),
    'rooftile': ('rooftile', 2.1, '#ffffff', 0.75, 0, True),
    'thatch': ('thatch', 2.0, '#ffffff', 0.95, 0, True),
    'zinc': ('zinc', 1.6, '#b9b9b4', 0.45, 0.5, True),
    'wood_nat': ('siding', 1.52, '#8d7457', 0.85, 0, True),
    'wood_grey': ('siding', 1.52, '#8a8478', 0.9, 0, True),
    'wood_dark': ('planks', 1.2, '#5a3a22', 0.7, 0, True),
    'paving': ('paving', 2.4, '#c9c4b8', 0.85, 0, True),
    'granite_text': ('granite_text', 1.0, '#ffffff', 0.35, 0, False),
    'glass': (None, 1, '#1d2a30', 0.08, 0.2, False),
    'mosque_dome': (None, 1, '#1b1d22', 0.3, 0.55, False),
    'museum_dome': (None, 1, '#2b4a78', 0.35, 0.4, False),
    'green_paint': (None, 1, '#2e8b3a', 0.45, 0, False),
    'green_dark': (None, 1, '#1b5a28', 0.5, 0, False),
    'teal': (None, 1, '#2a8a86', 0.5, 0, False),
    'red_lacq': (None, 1, '#a3201b', 0.4, 0, False),
    'yellow_cloth': (None, 1, '#f2c418', 0.8, 0, False),
    'sail': (None, 1, '#d9cdb0', 0.9, 0, False),
    'sail_brown': (None, 1, '#8a5a36', 0.9, 0, False),
    'hull_dark': ('planks', 1.4, '#4b3a2a', 0.7, 0, True),
    'hull_black': (None, 1, '#1a1a1a', 0.5, 0, False),
    'hull_white': (None, 1, '#eeeeea', 0.5, 0, False),
    'hull_red': (None, 1, '#8e2a1e', 0.55, 0, False),
    'rope': (None, 1, '#b8a27a', 0.9, 0, False),
    'blue_paint': (None, 1, '#3f6ea8', 0.5, 0, False),
    'cream_paint': (None, 1, '#efe3bf', 0.55, 0, False),
    'earth': ('dirt', 3.0, '#a08e72', 0.95, 0, True),
    'mud': ('dirt', 4.0, '#7a6a52', 0.9, 0, True),
    'stone_grey': ('plaster', 1.6, '#9d9a92', 0.9, 0, True),
    'rail_steel': (None, 1, '#4a4a4a', 0.4, 0.8, False),
    'ballast': ('dirt', 2.0, '#7d776c', 0.95, 0, True),
    'wood_cream': ('siding', 1.52, '#efe4c4', 0.75, 0, True),
    'wood_green': ('siding', 1.52, '#8fbf6a', 0.75, 0, True),
    'wood_blue': ('siding', 1.52, '#8fb0c4', 0.75, 0, True),
    'zinc_green': ('zinc', 1.6, '#4f8a55', 0.5, 0.3, True),
    'copper': (None, 1, '#b87333', 0.35, 0.85, False),
    'black_paint': (None, 1, '#202020', 0.5, 0, False),
    'shop_green': ('plaster', 2.0, '#7fae7a', 0.8, 0, True),
    'shop_yellow': ('plaster', 2.0, '#e8cf7a', 0.8, 0, True),
    'shop_blue': ('plaster', 2.0, '#8fb2c6', 0.8, 0, True),
    'shop_white': ('plaster', 2.0, '#e8e4d8', 0.8, 0, True),
    'shop_pink': ('plaster', 2.0, '#d9a99a', 0.8, 0, True),
}
SMOOTH_KEYS = {'dome', 'gold', 'mosque_dome', 'museum_dome', 'trunk', 'frond', 'tree_core', 'lamp_glass'}
_IMG = {}


def _image(name):
    if name not in _IMG or _IMG[name].name not in bpy.data.images:
        p = os.path.join(TEX, name + '.jpg')
        im = bpy.data.images.load(p, check_existing=True)
        _IMG[name] = im
    return _IMG[name]


def build_web_materials():
    G['MAT'].clear()
    for key, (tex, tile, hexc, rough, metal, nrm) in WEBMAT.items():
        m = bpy.data.materials.new('M_' + key)
        nt, b = G['principled'](m)
        b.inputs['Base Color'].default_value = col(hexc)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if key == 'lamp_glass':
            try:
                b.inputs['Emission Color'].default_value = col(hexc)
                b.inputs['Emission Strength'].default_value = 1.5
            except Exception:
                pass
        if tex:
            it = nt.nodes.new('ShaderNodeTexImage')
            it.image = _image(tex)
            nt.links.new(it.outputs['Color'], b.inputs['Base Color'])
            if nrm and os.path.exists(os.path.join(TEX, tex + '_n.jpg')):
                ni = nt.nodes.new('ShaderNodeTexImage')
                ni.image = _image(tex + '_n')
                ni.image.colorspace_settings.name = 'Non-Color'
                nm = nt.nodes.new('ShaderNodeNormalMap')
                nm.inputs['Strength'].default_value = 1.0
                nt.links.new(ni.outputs['Color'], nm.inputs['Color'])
                nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
        m.diffuse_color = col(hexc)
        G['MAT'][key] = m
    return G['MAT']


def _uv_for_face(face, uvl, tile):
    n = face.normal
    nz = n.z
    if abs(nz) > 0.96:
        for lp in face.loops:
            c = lp.vert.co
            lp[uvl].uv = (c.x / tile, c.y / tile)
        return
    hx, hy = n.x, n.y
    hl = math.hypot(hx, hy) or 1.0
    dx, dy = hx / hl, hy / hl            # arah horizontal keluar bidang
    tx, ty = -dy, dx                     # tangen horizontal
    if abs(nz) < 0.3:                    # dinding
        for lp in face.loops:
            c = lp.vert.co
            lp[uvl].uv = ((c.x * tx + c.y * ty) / tile, c.z / tile)
    else:                                # bidang miring (atap): baris tetap horizontal
        cz = max(abs(nz), 0.2)
        sgn = 1.0 if nz > 0 else -1.0
        for lp in face.loops:
            c = lp.vert.co
            s = (c.x * dx + c.y * dy) / cz
            lp[uvl].uv = ((c.x * tx + c.y * ty) / tile, -sgn * s / tile)


def emit_mesh_web(mb, name, matkey, collection, parent=None, smooth=False):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata(mb.v, [], mb.f)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tex, tile = WEBMAT.get(matkey, (None, 1))[:2]
    uvl = bm.loops.layers.uv.new('UVMap')
    if tex:
        for f in bm.faces:
            _uv_for_face(f, uvl, tile)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(G['MAT'][matkey])
    if smooth or matkey in SMOOTH_KEYS:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


G['emit_mesh'] = emit_mesh_web


def mesh_from_web(mb, name, matkey, smooth=True, uv_height=None):
    """Pengganti mesh_from untuk vegetasi: material web + UV proyeksi."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(mb.v, [], mb.f)
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.new('UVMap')
    tex, tile = WEBMAT.get(matkey, (None, 1))[:2]
    if tex:
        for f in bm.faces:
            _uv_for_face(f, uvl, tile)
    bm.to_mesh(me); bm.free()
    me.materials.append(G['MAT'][matkey])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return me


G['mesh_from'] = mesh_from_web


def fresh():
    G['reset_scene']()
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)
    _IMG.clear()
    for ng in list(bpy.data.node_groups):
        if ng.users == 0:
            bpy.data.node_groups.remove(ng)
    build_web_materials()
    root = G['new_coll']('Aset')
    return root


def export_gltf(path_noext):
    """Ekspor adegan aktif ke glTF terpisah dengan tekstur bersama di ./tex."""
    d = os.path.dirname(path_noext)
    os.makedirs(d, exist_ok=True)
    kw = dict(filepath=path_noext + '.gltf', export_format='GLTF_SEPARATE', export_texture_dir='tex',
              export_apply=True, export_cameras=False, export_lights=False, export_extras=False,
              export_yup=True, use_visible=False, export_animations=False)
    try:
        bpy.ops.export_scene.gltf(**kw, export_image_format='AUTO')
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    # isi baseColorFactor dari tabel (tekstur detail netral dikalikan warna)
    gp = path_noext + '.gltf'
    j = json.load(open(gp, encoding='utf-8'))
    for m in j.get('materials', []):
        key = m.get('name', '')[2:]
        if key in WEBMAT:
            tex, tile, hexc, rough, metal, nrm = WEBMAT[key]
            pbr = m.setdefault('pbrMetallicRoughness', {})
            c = list(col(hexc))
            if tex:
                pbr['baseColorFactor'] = c
            else:
                pbr['baseColorFactor'] = c
            pbr['roughnessFactor'] = rough
            pbr['metallicFactor'] = metal
            if key in ('frond', 'tree', 'tree2', 'bush', 'flower', 'sail', 'sail_brown', 'yellow_cloth', 'grass_blade'):
                m['doubleSided'] = True
    json.dump(j, open(gp, 'w', encoding='utf-8'))
    return gp


# ------------------------------------------------------------------ geometri tambahan
def arch_shape(u, uc, R, rise, kind):
    t = min(1.0, abs(u - uc) / R)
    if kind == 'pointed':
        return rise * (1.0 - t ** 1.6) ** 0.62
    if kind == 'ogee':
        return rise * (1.0 - t ** 1.25) ** 0.85 + 0.12 * rise * math.exp(-((1 - t) / 0.12) ** 2) * 0
    return rise * math.sqrt(max(0.0, 1 - t * t))


def arch_panel2(mb, face, c, u0, u1, zs, rise, ztop, t0, t1, kind='pointed', n=16):
    """Spandrel di atas bukaan lengkung runcing/bundar (bukaan tembus)."""
    m = G['facemap'](face, c)
    R, uc = (u1 - u0) / 2, (u0 + u1) / 2
    v, f = [], []
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        z = zs + arch_shape(u, uc, R, rise, kind)
        v += [m(u, z, t0), m(u, ztop, t0), m(u, z, t1), m(u, ztop, t1)]
    for k in range(n):
        i, j = 4 * k, 4 * (k + 1)
        f += [(i, j, j + 1, i + 1), (i + 2, i + 3, j + 3, j + 2), (i, i + 2, j + 2, j), (i + 1, j + 1, j + 3, i + 3)]
    e = 4 * n
    f += [(0, 1, 3, 2), (e, e + 2, e + 3, e + 1)]
    mb.add(v, f)


def arch_outline(u0, u1, zs, rise, kind='pointed', n=16):
    R, uc = (u1 - u0) / 2, (u0 + u1) / 2
    pts = [(u0, zs - 0.0)]
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        pts.append((u, zs + arch_shape(u, uc, R, rise, kind)))
    return pts


def arched_window(K, face, c, uc, z0, w, h, rise, frame='green_paint', glass='glass', t=0.0, kind='pointed', sill='cream_paint'):
    """Jendela berkepala lengkung: kaca gelap + bingkai pita + ambang."""
    zs = z0 + h
    pts = [(uc - w / 2, z0)] + arch_outline(uc - w / 2, uc + w / 2, zs, rise, kind, 14)[1:] + [(uc + w / 2, z0)]
    K[glass].panel(face, c, pts, t, t + 0.04)
    rim = [(uc - w / 2, z0)] + arch_outline(uc - w / 2, uc + w / 2, zs, rise, kind, 14)[1:] + [(uc + w / 2, z0)]
    K[frame].ribbon(face, c, rim, 0.14, t, t + 0.1)
    K[frame].fbox(face, c, uc - 0.03, uc + 0.03, z0, zs + rise * 0.9, t + 0.04, t + 0.08)
    K[frame].fbox(face, c, uc - w / 2, uc + w / 2, z0 + h * 0.55, z0 + h * 0.55 + 0.05, t + 0.04, t + 0.08)
    K[sill].fbox(face, c, uc - w / 2 - 0.15, uc + w / 2 + 0.15, z0 - 0.12, z0, t, t + 0.16)


def onion(K, key, cx, cy, zb, r, h, n=32, neck=0.85, bulge=1.12, tip=0.06):
    """Kubah bawang: profil lathe."""
    prof = []
    for k in range(15):
        q = k / 14
        if q < 0.12:
            rr = r * (neck + (bulge - neck) * (q / 0.12) ** 0.7)
        else:
            qq = (q - 0.12) / 0.88
            rr = r * bulge * math.cos(qq * PI / 2) ** 1.25 * (1 - 0.15 * qq)
            if qq > 0.82:
                rr = max(rr, r * tip * (1 - qq) * 4)
        prof.append((max(rr, 0.01), zb + h * q))
    K[key].lathe(cx, cy, prof, n)


def finial(K, cx, cy, z, s=1.0, key='gold', crescent=True):
    K[key].cyl(cx, cy, z, z + 0.9 * s, 0.07 * s, 0.035 * s, 8)
    K[key].sphere(cx, cy, z + 0.35 * s, 0.14 * s, 10)
    K[key].sphere(cx, cy, z + 0.62 * s, 0.09 * s, 8)
    if crescent:
        pts = []
        for k in range(13):
            a = -PI * 0.75 + 1.5 * PI * k / 12
            pts.append((cx + 0.22 * s * math.cos(a), z + 1.05 * s + 0.22 * s * math.sin(a)))
        K[key].ribbon('S', cy, pts, 0.06 * s, -0.025 * s, 0.025 * s)


def octagon_prism(K, key, cx, cy, z0, z1, r0, r1=None):
    K[key].lathe(cx, cy, [(r0, z0), (r1 if r1 is not None else r0, z1)], 8)


def drum_windows(K, key, cx, cy, z0, h, r, n=8, w=0.7):
    for i in range(n):
        a = 2 * PI * (i + 0.5) / n
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        K[key].boxr(x, y, z0, w, 0.12, z0 + h, a + PI / 2)


def balustrade_line(K, key, x0, y0, x1, y1, z0, h=0.9, sp=0.22, rail='white', post=0.05):
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(L / sp))
    ang = math.atan2(y1 - y0, x1 - x0)
    for i in range(n + 1):
        t = i / n
        K[key].boxr(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0, post, post, z0 + h, ang)
    K[rail].boxr((x0 + x1) / 2, (y0 + y1) / 2, z0 + h, L, 0.09, z0 + h + 0.08, ang)
    K[rail].boxr((x0 + x1) / 2, (y0 + y1) / 2, z0 + 0.05, L, 0.08, z0 + 0.12, ang)


def lattice_x(K, key, face, c, u0, u1, z0, z1, t=0.0, cell=0.35, w=0.04):
    """Pagar kisi silang (X) pada bidang fasad."""
    n = max(1, int((u1 - u0) / cell))
    s = (u1 - u0) / n
    for i in range(n):
        a = u0 + i * s
        K[key].ribbon(face, c, [(a, z0), (a + s, z1)], w, t, t + 0.03)
        K[key].ribbon(face, c, [(a, z1), (a + s, z0)], w, t, t + 0.03)
    K[key].fbox(face, c, u0, u1, z1 - 0.04, z1 + 0.04, t - 0.02, t + 0.05)
    K[key].fbox(face, c, u0, u1, z0 - 0.04, z0 + 0.04, t - 0.02, t + 0.05)


def text_mesh(body, size, loc, rot_z, coll, matkey, extrude=0.03, align='CENTER'):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    ob = bpy.data.objects.new('Teks_' + body[:20], cu)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, rot_z)
    coll.objects.link(ob)
    cu.materials.append(G['MAT'][matkey])
    return ob


def ground_disc(coll, r=40, key='grass', z=-0.02):
    K = Kit('Tanah')
    mb = K[key]
    n = 48
    verts = [(0.0, 0.0, z)] + [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for i in range(n)]
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    mb.add(verts, faces)
    return K.emit(coll)
