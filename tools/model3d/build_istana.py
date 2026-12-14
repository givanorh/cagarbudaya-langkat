# -*- coding: utf-8 -*-
"""
Model 3D konseptual Istana Darussalam (Istana ke-II) dan Istana Darul Aman
(Istana Pertama), Kesultanan Langkat, Tanjung Pura.
Acuan visual: video "The Revival of Istana Langkat" (Politeknik Port Dickson, 2017).
Satuan: meter. Sumbu +Y = utara. Sungai berada di selatan Istana Darussalam.
Jalankan di Blender 5.x (Scripting > Run Script) atau lewat MCP.
"""
import bpy, bmesh, math, random

PI = math.pi
random.seed(11)

# ------------------------------------------------------------------ utilitas
def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def col(h, a=1.0):
    h = h.lstrip('#')
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

def reset_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.curves,
                   bpy.data.cameras, bpy.data.lights):
        for b in list(blocks):
            if b.users == 0:
                blocks.remove(b)

def ntree(idb):
    if idb.node_tree is None:
        try:
            idb.use_nodes = True
        except Exception:
            pass
    return idb.node_tree

# ------------------------------------------------------------------ material
MAT = {}

def principled(m):
    nt = ntree(m)
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(b.outputs[0], out.inputs['Surface'])
    return nt, b

def make_mat(key, hexc, rough=0.75, metal=0.0):
    m = bpy.data.materials.new('M_' + key)
    nt, b = principled(m)
    b.inputs['Base Color'].default_value = col(hexc)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.diffuse_color = col(hexc)
    m.roughness = rough
    MAT[key] = m
    return m

def darken(h, f):
    h = h.lstrip('#')
    return '#' + ''.join('%02x' % max(0, min(255, int(int(h[i:i + 2], 16) * f))) for i in (0, 2, 4))

# ---- pembantu node shader
def _new(nt, t, **props):
    n = nt.nodes.new(t)
    for k, v in props.items():
        try:
            setattr(n, k, v)
        except Exception:
            pass
    return n

def _plug(nt, sock, val):
    if hasattr(val, 'is_output'):
        nt.links.new(val, sock)
    elif isinstance(val, str):
        sock.default_value = col(val)
    else:
        sock.default_value = val

def _set(nt, n, name, val):
    _plug(nt, n.inputs[name], val)

def N_noise(nt, vec, scale, detail=4.0, rough=0.55, dist=0.0):
    n = _new(nt, 'ShaderNodeTexNoise')
    _set(nt, n, 'Vector', vec); _set(nt, n, 'Scale', scale)
    _set(nt, n, 'Detail', detail); _set(nt, n, 'Roughness', rough); _set(nt, n, 'Distortion', dist)
    return n.outputs['Fac']

def N_voronoi(nt, vec, scale, out='Distance', rand=1.0):
    n = _new(nt, 'ShaderNodeTexVoronoi')
    _set(nt, n, 'Vector', vec); _set(nt, n, 'Scale', scale)
    try:
        _set(nt, n, 'Randomness', rand)
    except Exception:
        pass
    return n.outputs[out]

def N_wave(nt, vec, period, profile='SAW', direction='Z', dist=0.0):
    n = _new(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction=direction, wave_profile=profile)
    _set(nt, n, 'Vector', vec); _set(nt, n, 'Scale', 0.314159 / period); _set(nt, n, 'Distortion', dist)
    return n.outputs['Fac']

def N_map(nt, vec, scale=(1, 1, 1), loc=(0, 0, 0)):
    n = _new(nt, 'ShaderNodeMapping')
    _set(nt, n, 'Vector', vec)
    n.inputs['Scale'].default_value = scale
    n.inputs['Location'].default_value = loc
    return n.outputs['Vector']

def N_ramp(nt, fac, stops, interp='LINEAR'):
    n = _new(nt, 'ShaderNodeValToRGB')
    _set(nt, n, 'Fac', fac)
    cr = n.color_ramp
    cr.interpolation = interp
    els = cr.elements
    stops = sorted(stops, key=lambda s: s[0])
    els[0].position, els[0].color = stops[0][0], col(stops[0][1])
    els[1].position, els[1].color = stops[-1][0], col(stops[-1][1])
    for p, c in stops[1:-1]:
        e = els.new(p)
        e.color = col(c)
    return n.outputs['Color']

def N_math(nt, op, a, b=None, c=None, clamp=False):
    n = _new(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b, c)):
        if v is not None:
            _plug(nt, n.inputs[i], v)
    return n.outputs[0]

def N_mix(nt, fac, a, b):
    n = _new(nt, 'ShaderNodeMix', data_type='RGBA', clamp_factor=True)
    try:
        f = [s for s in n.inputs if s.enabled and s.type == 'VALUE'][0]
        ca, cb = [s for s in n.inputs if s.enabled and s.type == 'RGBA'][:2]
        out = [s for s in n.outputs if s.enabled and s.type == 'RGBA'][0]
    except Exception:
        f, ca, cb, out = n.inputs[0], n.inputs[6], n.inputs[7], n.outputs[2]
    _plug(nt, f, fac); _plug(nt, ca, a); _plug(nt, cb, b)
    return out

def N_bump(nt, height, strength=0.2, distance=0.05):
    n = _new(nt, 'ShaderNodeBump')
    _set(nt, n, 'Height', height); _set(nt, n, 'Strength', strength)
    try:
        _set(nt, n, 'Distance', distance)
    except Exception:
        pass
    return n.outputs['Normal']

def N_sep(nt, vec):
    n = _new(nt, 'ShaderNodeSeparateXYZ')
    _set(nt, n, 'Vector', vec)
    return n.outputs

def N_comb(nt, x, y, z):
    n = _new(nt, 'ShaderNodeCombineXYZ')
    _set(nt, n, 'X', x); _set(nt, n, 'Y', y); _set(nt, n, 'Z', z)
    return n.outputs['Vector']

def N_range(nt, v, a0, a1, b0=0.0, b1=1.0):
    n = _new(nt, 'ShaderNodeMapRange', clamp=True)
    _set(nt, n, 'Value', v); _set(nt, n, 'From Min', a0); _set(nt, n, 'From Max', a1)
    _set(nt, n, 'To Min', b0); _set(nt, n, 'To Max', b1)
    return n.outputs['Result']

def M(key, base, rough=0.7, metal=0.0):
    m = make_mat(key, base, rough, metal)
    nt, b = principled(m)
    tc = _new(nt, 'ShaderNodeTexCoord')
    return nt, b, tc.outputs['Object']

# ---- resep material
def mat_paint(key, base, rough=0.5, var=0.86, metal=0.0, bump=0.04):
    nt, b, P = M(key, base, rough, metal)
    n1 = N_noise(nt, P, 2.2, 5, 0.6)
    _set(nt, b, 'Base Color', N_ramp(nt, n1, [(0.25, darken(base, var)), (0.75, base)]))
    _set(nt, b, 'Roughness', N_range(nt, N_noise(nt, P, 6.0, 3), 0.3, 0.7, rough * 0.8, min(1.0, rough * 1.25)))
    _set(nt, b, 'Normal', N_bump(nt, N_noise(nt, P, 40.0, 3, 0.5), bump, 0.01))

def mat_plaster(key, base, dark, dirt='#5f5848', bump=0.18, dirt_h=1.3, rough=0.88):
    nt, b, P = M(key, base, rough)
    big = N_noise(nt, P, 0.9, 6, 0.62)
    fine = N_noise(nt, P, 24.0, 4, 0.6)
    c = N_ramp(nt, big, [(0.32, dark), (0.68, base)])
    z = N_sep(nt, P)['Z']
    g = N_range(nt, z, 0.0, dirt_h, 1.0, 0.0)
    streak = N_noise(nt, N_map(nt, P, (1.6, 1.6, 0.12)), 2.2, 4, 0.55)
    df = N_math(nt, 'MULTIPLY', g, N_math(nt, 'MULTIPLY_ADD', streak, 0.9, 0.15))
    c = N_mix(nt, N_math(nt, 'MULTIPLY', df, 0.85, clamp=True), c, dirt)
    pits = N_voronoi(nt, P, 55.0)
    c = N_mix(nt, N_range(nt, pits, 0.0, 0.12, 0.35, 0.0), c, darken(dark, 0.75))
    _set(nt, b, 'Base Color', c)
    h = N_math(nt, 'MULTIPLY_ADD', fine, 0.6, N_math(nt, 'MULTIPLY', N_range(nt, pits, 0.0, 0.1), 0.4))
    _set(nt, b, 'Normal', N_bump(nt, h, bump, 0.02))

def mat_siding(key, base, dark, period=0.19):
    """Dinding papan kayu bercat (lapisan horizontal)."""
    nt, b, P = M(key, base, 0.62)
    wv = N_wave(nt, P, period, 'SAW', 'Z')
    groove = N_range(nt, wv, 0.0, 0.06, 0.0, 1.0)
    lap = N_math(nt, 'MULTIPLY_ADD', wv, 0.35, N_math(nt, 'MULTIPLY', groove, 0.65))
    grain = N_noise(nt, N_map(nt, P, (0.22, 0.22, 10.0)), 3.0, 5, 0.6)
    c = N_ramp(nt, grain, [(0.3, darken(base, 0.84)), (0.72, base)])
    c = N_mix(nt, N_math(nt, 'MULTIPLY', N_math(nt, 'SUBTRACT', 1.0, groove), 0.75), c, dark)
    weather = N_range(nt, N_noise(nt, N_map(nt, P, (1.2, 1.2, 0.2)), 1.5, 4), 0.5, 0.75, 0.0, 0.35)
    c = N_mix(nt, weather, c, darken(base, 0.7))
    _set(nt, b, 'Base Color', c)
    _set(nt, b, 'Normal', N_bump(nt, N_math(nt, 'MULTIPLY_ADD', grain, 0.15, lap), 0.32, 0.03))

def mat_shingle(key, c1, c2, mortar, moss, row=0.115, width=0.3):
    """Sirap/genteng: baris horizontal pada semua sisi atap, tumpang-tindih, lumut."""
    nt, b, P = M(key, c1, 0.82)
    s = N_sep(nt, P)
    u = N_math(nt, 'ADD', s['X'], s['Y'])
    vec = N_comb(nt, u, s['Z'], 0.0)
    br = _new(nt, 'ShaderNodeTexBrick', offset=0.5, offset_frequency=2, squash=1.0, squash_frequency=2)
    _set(nt, br, 'Vector', vec); _set(nt, br, 'Scale', 1.0)
    _set(nt, br, 'Mortar Size', 0.01); _set(nt, br, 'Mortar Smooth', 0.25); _set(nt, br, 'Bias', 0.0)
    _set(nt, br, 'Brick Width', width); _set(nt, br, 'Row Height', row)
    _set(nt, br, 'Color1', c1); _set(nt, br, 'Color2', c2); _set(nt, br, 'Mortar', mortar)
    saw = N_wave(nt, P, row, 'SAW', 'Z')
    weather = N_noise(nt, N_map(nt, P, (1.0, 1.0, 0.22)), 0.55, 6, 0.62)
    c = N_mix(nt, N_range(nt, weather, 0.48, 0.78, 0.0, 0.55), br.outputs['Color'], moss)
    _set(nt, b, 'Base Color', c)
    h = N_math(nt, 'MULTIPLY_ADD', N_math(nt, 'SUBTRACT', 1.0, br.outputs['Fac']), 0.55, N_math(nt, 'MULTIPLY', saw, 0.45))
    _set(nt, b, 'Normal', N_bump(nt, h, 0.5, 0.03))

def mat_concrete(key, base, dark):
    nt, b, P = M(key, base, 0.9)
    big = N_noise(nt, P, 0.7, 6, 0.65)
    c = N_ramp(nt, big, [(0.3, dark), (0.7, base)])
    pits = N_voronoi(nt, P, 70.0)
    c = N_mix(nt, N_range(nt, pits, 0.0, 0.1, 0.5, 0.0), c, darken(dark, 0.6))
    stain = N_noise(nt, N_map(nt, P, (1.5, 1.5, 0.15)), 1.8, 5)
    c = N_mix(nt, N_range(nt, stain, 0.55, 0.8, 0.0, 0.45), c, '#4d4a42')
    _set(nt, b, 'Base Color', c)
    _set(nt, b, 'Normal', N_bump(nt, N_math(nt, 'ADD', N_noise(nt, P, 30, 4), N_range(nt, pits, 0, 0.1)), 0.25, 0.02))

def mat_asphalt(key):
    nt, b, P = M(key, '#2f3134', 0.9)
    agg = N_voronoi(nt, P, 70.0)
    c = N_ramp(nt, agg, [(0.0, '#4a4d52'), (0.25, '#2c2e31'), (0.6, '#232527')])
    patch = N_noise(nt, P, 0.12, 5, 0.6)
    c = N_mix(nt, N_range(nt, patch, 0.45, 0.7, 0.0, 0.6), c, '#3d3f41')
    _set(nt, b, 'Base Color', c)
    _set(nt, b, 'Roughness', N_range(nt, patch, 0.3, 0.7, 0.75, 0.95))
    _set(nt, b, 'Normal', N_bump(nt, agg, 0.35, 0.01))

def mat_grass_ground(key):
    nt, b, P = M(key, '#46731d', 0.95)
    big = N_noise(nt, P, 0.022, 4, 0.6)
    mid = N_noise(nt, P, 0.32, 6, 0.6)
    c = N_ramp(nt, big, [(0.3, '#355d16'), (0.5, '#4a7a1f'), (0.72, '#6a902c')])
    c2 = N_ramp(nt, mid, [(0.35, '#2b4e12'), (0.68, '#6c963a')])
    c = N_mix(nt, 0.45, c, c2)
    dirt = N_range(nt, N_noise(nt, P, 0.05, 6, 0.65), 0.63, 0.72, 0.0, 0.85)
    c = N_mix(nt, dirt, c, '#7b6a46')
    blades = N_voronoi(nt, N_map(nt, P, (1, 1, 1)), 30.0)
    _set(nt, b, 'Base Color', N_mix(nt, N_range(nt, blades, 0.0, 0.25, 0.25, 0.0), c, '#2a4610'))
    _set(nt, b, 'Normal', N_bump(nt, N_math(nt, 'ADD', N_noise(nt, P, 9.0, 4), blades), 0.35, 0.02))

def mat_water(key):
    nt, b, P = M(key, '#173f52', 0.02)
    try:
        _set(nt, b, 'IOR', 1.33)
    except Exception:
        pass
    w1 = N_noise(nt, N_map(nt, P, (0.5, 1.7, 1.0)), 0.35, 5, 0.55)
    w2 = N_noise(nt, N_map(nt, P, (1.0, 2.0, 1.0)), 2.4, 3, 0.5)
    _set(nt, b, 'Base Color', N_ramp(nt, w1, [(0.3, '#10313f'), (0.7, '#225466')]))
    h = N_math(nt, 'MULTIPLY_ADD', w1, 0.65, N_math(nt, 'MULTIPLY', w2, 0.35))
    _set(nt, b, 'Normal', N_bump(nt, h, 0.32, 0.12))

def mat_rock(key):
    nt, b, P = M(key, '#6d6551', 0.92)
    cells = N_voronoi(nt, P, 2.6)
    soil = N_noise(nt, P, 3.0, 6)
    c = N_ramp(nt, soil, [(0.3, '#5b4f3b'), (0.7, '#7b705a')])
    stone = N_ramp(nt, N_noise(nt, P, 7.0, 4), [(0.3, '#7d7a72'), (0.7, '#a29e92')])
    mask = N_range(nt, cells, 0.05, 0.18, 1.0, 0.0)
    _set(nt, b, 'Base Color', N_mix(nt, mask, c, stone))
    _set(nt, b, 'Normal', N_bump(nt, N_math(nt, 'ADD', mask, N_math(nt, 'MULTIPLY', soil, 0.4)), 0.6, 0.1))

def mat_wood(key, base, dark, period=0.15, direction='X', rough=0.55):
    nt, b, P = M(key, base, rough)
    planks = N_wave(nt, P, period, 'SAW', direction)
    gap = N_range(nt, planks, 0.0, 0.05, 0.0, 1.0)
    sc = (0.25, 8.0, 8.0) if direction == 'X' else ((8.0, 0.25, 8.0) if direction == 'Y' else (8.0, 8.0, 0.25))
    grain = N_noise(nt, N_map(nt, P, sc), 2.5, 6, 0.6, 1.5)
    c = N_ramp(nt, grain, [(0.25, dark), (0.75, base)])
    c = N_mix(nt, N_math(nt, 'MULTIPLY', N_math(nt, 'SUBTRACT', 1.0, gap), 0.85), c, darken(dark, 0.5))
    _set(nt, b, 'Base Color', c)
    _set(nt, b, 'Normal', N_bump(nt, N_math(nt, 'MULTIPLY_ADD', grain, 0.2, gap), 0.3, 0.02))

def mat_bark(key, base, dark, ringed=False):
    nt, b, P = M(key, base, 0.92)
    if ringed:
        rings = N_wave(nt, P, 0.11, 'SIN', 'Z', 2.0)
        n = N_noise(nt, N_map(nt, P, (3.0, 3.0, 0.5)), 4.0, 6)
        h = N_math(nt, 'MULTIPLY_ADD', rings, 0.7, N_math(nt, 'MULTIPLY', n, 0.3))
    else:
        h = N_noise(nt, N_map(nt, P, (4.0, 4.0, 0.35)), 5.0, 8, 0.65)
    _set(nt, b, 'Base Color', N_ramp(nt, h, [(0.25, dark), (0.75, base)]))
    _set(nt, b, 'Normal', N_bump(nt, h, 0.7, 0.05))

def mat_leaf(key, c1, c2, c3=None, rough=0.55):
    nt, b, P = M(key, c2, rough)
    oi = _new(nt, 'ShaderNodeObjectInfo')
    n = N_noise(nt, P, 1.3, 3, 0.5)
    f = N_math(nt, 'MULTIPLY_ADD', oi.outputs['Random'], 0.45, N_math(nt, 'MULTIPLY', n, 0.55))
    stops = [(0.2, c1), (0.65, c2)] + ([(0.95, c3)] if c3 else [])
    _set(nt, b, 'Base Color', N_ramp(nt, f, stops))
    try:
        _set(nt, b, 'Subsurface Weight', 0.12)
        _set(nt, b, 'Subsurface Radius', (0.2, 0.3, 0.1))
    except Exception:
        pass

def mat_grass_blade(key):
    nt, b, P = M(key, '#4e7d22', 0.6)
    uvn = _new(nt, 'ShaderNodeUVMap')
    v = N_sep(nt, uvn.outputs['UV'])['Y']
    oi = _new(nt, 'ShaderNodeObjectInfo')
    f = N_math(nt, 'MULTIPLY_ADD', v, 0.75, N_math(nt, 'MULTIPLY', oi.outputs['Random'], 0.25))
    _set(nt, b, 'Base Color', N_ramp(nt, f, [(0.0, '#203c10'), (0.45, '#4a7a1e'), (0.85, '#86a83c'), (1.0, '#b3b35a')]))
    try:
        _set(nt, b, 'Subsurface Weight', 0.15)
    except Exception:
        pass

def mat_emit(key, base, strength=3.0):
    m = make_mat(key, base, 0.2)
    nt, b = principled(m)
    try:
        _set(nt, b, 'Emission Color', base)
        _set(nt, b, 'Emission Strength', strength)
    except Exception:
        pass

def build_materials():
    # Istana Darussalam
    mat_siding('ds_wall', '#79b83a', '#2f5d16', 0.19)
    mat_paint('ds_wall2', '#4d9a2c', 0.6, 0.85)
    mat_paint('ds_trim', '#1f6e2c', 0.5, 0.82)
    mat_paint('yel', '#f3d81c', 0.5, 0.86)
    mat_paint('yel2', '#c9a514', 0.55, 0.8)
    mat_shingle('ds_roof', '#7a6046', '#5e4834', '#2a2018', '#4c5233', 0.115, 0.3)
    mat_plaster('mas', '#ddd3b6', '#bdb194', '#5f5848', 0.2, 1.4)
    mat_paint('shadow', '#2c2a26', 0.95, 0.9)
    mat_wood('floor', '#9a6a3f', '#5e3b1f', 0.14, 'X')
    # pintu & ukiran
    mat_wood('door', '#1f6e2c', '#134a1c', 0.6, 'Z', 0.45)
    mat_paint('carve', '#efc92a', 0.35, 0.8, 0.25, 0.06)
    # Istana Darul Aman
    mat_plaster('da_wall', '#f0dc1e', '#d5bf14', '#7d7330', 0.12, 1.1, 0.7)
    mat_paint('da_green', '#2f9a3c', 0.45, 0.85)
    mat_wood('da_win', '#1d6a2b', '#0f4a1a', 0.08, 'Z', 0.45)
    mat_shingle('da_roof', '#45494f', '#383b40', '#1d1f22', '#3f4535', 0.12, 0.32)
    mat_paint('dome', '#141414', 0.22, 0.75, 0.6, 0.03)
    mat_paint('gold', '#d8b23a', 0.25, 0.85, 0.9, 0.02)
    mat_wood('rail_brown', '#7b3b26', '#4a2014', 0.06, 'Z', 0.5)
    mat_plaster('column', '#ebe4cc', '#d2c9ad', '#6d6656', 0.1, 0.9, 0.75)
    # lanskap
    mat_grass_ground('grass')
    mat_asphalt('asphalt')
    mat_water('water')
    mat_rock('bank')
    mat_concrete('concrete', '#a9a69c', '#85827a')
    mat_bark('trunk', '#8a7d68', '#4d4436', True)
    mat_bark('bark', '#6b5a48', '#3a2f25', False)
    mat_leaf('frond', '#2f5e19', '#4d8a26', '#8aa83c', 0.5)
    mat_leaf('tree', '#1f4514', '#356b1f', '#5c8e2a', 0.6)
    mat_paint('tree_core', '#1b3a10', 0.9, 0.8)
    mat_leaf('bush', '#24501a', '#3f7d25', None, 0.6)
    mat_leaf('flower', '#b0125e', '#e2398a', '#f5f0f0', 0.5)
    mat_grass_blade('grass_blade')
    mat_paint('lamp_post', '#1e1f22', 0.35, 0.8, 0.7)
    mat_emit('lamp_glass', '#fff3cf', 2.5)
    mat_paint('white', '#eeeeea', 0.55, 0.9)


# ------------------------------------------------------------------ geometri
def facemap(face, c):
    """Pemetaan (u sepanjang fasad, z, t keluar) -> (x,y,z)."""
    if face == 'S':
        return lambda u, z, t: (u, c - t, z)
    if face == 'N':
        return lambda u, z, t: (u, c + t, z)
    if face == 'W':
        return lambda u, z, t: (c - t, u, z)
    return lambda u, z, t: (c + t, u, z)


class MB:
    """Penghimpun mesh sederhana."""
    def __init__(self):
        self.v, self.f = [], []

    def add(self, verts, faces):
        o = len(self.v)
        self.v.extend(tuple(p) for p in verts)
        self.f.extend(tuple(i + o for i in fc) for fc in faces)

    def box(self, x0, y0, z0, x1, y1, z1):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(v, f)

    def boxr(self, cx, cy, z0, sx, sy, z1, rot):
        ca, sa = math.cos(rot), math.sin(rot)
        pts = []
        for (dx, dy) in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
            pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
        v = [(p[0], p[1], z0) for p in pts] + [(p[0], p[1], z1) for p in pts]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(v, f)

    def fbox(self, face, c, u0, u1, z0, z1, t0, t1):
        m = facemap(face, c)
        a, b = m(u0, z0, t0), m(u1, z1, t1)
        self.box(a[0], a[1], a[2], b[0], b[1], b[2])

    def frustum(self, cx, cy, z0, w0, d0, z1, w1, d1):
        v = [(cx - w0 / 2, cy - d0 / 2, z0), (cx + w0 / 2, cy - d0 / 2, z0),
             (cx + w0 / 2, cy + d0 / 2, z0), (cx - w0 / 2, cy + d0 / 2, z0),
             (cx - w1 / 2, cy - d1 / 2, z1), (cx + w1 / 2, cy - d1 / 2, z1),
             (cx + w1 / 2, cy + d1 / 2, z1), (cx - w1 / 2, cy + d1 / 2, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(v, f)

    def lathe(self, cx, cy, prof, n=24, closed=False, caps=True):
        m = len(prof)
        v = []
        for r, z in prof:
            for i in range(n):
                a = 2 * PI * i / n
                v.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        f = []
        rows = m if closed else m - 1
        for k in range(rows):
            k2 = (k + 1) % m
            for i in range(n):
                j = (i + 1) % n
                f.append((k * n + i, k * n + j, k2 * n + j, k2 * n + i))
        if not closed and caps:
            f.append(tuple(range(n - 1, -1, -1)))
            f.append(tuple((m - 1) * n + i for i in range(n)))
        self.add(v, f)

    def cyl(self, cx, cy, z0, z1, r0, r1=None, n=16):
        self.lathe(cx, cy, [(r0, z0), (r0 if r1 is None else r1, z1)], n)

    def ring(self, cx, cy, z0, z1, ri, ro, n=32):
        self.lathe(cx, cy, [(ri, z0), (ro, z0), (ro, z1), (ri, z1)], n, closed=True)

    def sphere(self, cx, cy, cz, r, n=12):
        prof = [(max(r * math.sin(PI * k / 8), 0.002), cz - r * math.cos(PI * k / 8)) for k in range(9)]
        self.lathe(cx, cy, prof, n)

    def hip(self, x0, y0, x1, y1, z0, h, over=0.0):
        x0 -= over; y0 -= over; x1 += over; y1 += over
        w, d = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if w >= d:
            r = (w - d) / 2
            v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                 (cx - r, cy, z0 + h), (cx + r, cy, z0 + h)]
            f = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (0, 3, 2, 1)]
        else:
            r = (d - w) / 2
            v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                 (cx, cy - r, z0 + h), (cx, cy + r, z0 + h)]
            f = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (0, 3, 2, 1)]
        self.add(v, f)

    def gable_y(self, x0, y0, x1, y1, z0, h):
        cx = (x0 + x1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (cx, y0, z0 + h), (cx, y1, z0 + h)]
        f = [(0, 1, 4), (2, 3, 5), (1, 2, 5, 4), (3, 0, 4, 5), (0, 3, 2, 1)]
        self.add(v, f)

    def prism_x(self, x0, x1, poly):
        """Ekstrusi poligon cembung (y,z) sepanjang x."""
        n = len(poly)
        v = [(x0, y, z) for y, z in poly] + [(x1, y, z) for y, z in poly]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            f.append((i, j, n + j, n + i))
        self.add(v, f)

    def panel(self, face, c, pts, t0, t1):
        m = facemap(face, c)
        n = len(pts)
        v = [m(u, z, t0) for u, z in pts] + [m(u, z, t1) for u, z in pts]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            f.append((i, j, n + j, n + i))
        self.add(v, f)

    def ribbon(self, face, c, pts, w, t0, t1):
        m = facemap(face, c)
        n = len(pts)
        v, f = [], []
        for i, (u, z) in enumerate(pts):
            p0, p1 = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
            du, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(du, dz) or 1.0
            nu, nz = -dz / L * w / 2, du / L * w / 2
            v += [m(u + nu, z + nz, t0), m(u - nu, z - nz, t0), m(u + nu, z + nz, t1), m(u - nu, z - nz, t1)]
        for i in range(n - 1):
            a, b = 4 * i, 4 * (i + 1)
            f += [(a, a + 1, b + 1, b), (a + 2, b + 2, b + 3, a + 3), (a, b, b + 2, a + 2), (a + 1, a + 3, b + 3, b + 1)]
        self.add(v, f)

    def arch_panel(self, face, c, u0, u1, zs, rise, ztop, t0, t1, n=14):
        """Bidang di atas lengkung (spandrel) dengan bukaan elips/setengah lingkaran."""
        m = facemap(face, c)
        R, uc = (u1 - u0) / 2, (u0 + u1) / 2
        v, f = [], []
        for k in range(n + 1):
            a = PI - PI * k / n
            u, z = uc + R * math.cos(a), zs + rise * math.sin(a)
            v += [m(u, z, t0), m(u, ztop, t0), m(u, z, t1), m(u, ztop, t1)]
        for k in range(n):
            i, j = 4 * k, 4 * (k + 1)
            f += [(i, j, j + 1, i + 1), (i + 2, i + 3, j + 3, j + 2), (i, i + 2, j + 2, j), (i + 1, j + 1, j + 3, i + 3)]
        e = 4 * n
        f += [(0, 1, 3, 2), (e, e + 2, e + 3, e + 1)]
        self.add(v, f)

    def fringe(self, face, c, u0, u1, z, depth=0.32, step=0.3, t=0.0):
        """Renda 'lebah bergantung' di bawah lisplang."""
        n = max(1, int((u1 - u0) / step))
        s = (u1 - u0) / n
        for i in range(n):
            a = u0 + i * s
            self.panel(face, c, [(a, z), (a + s, z), (a + s * 0.5, z - depth)], t, t + 0.03)


class Kit:
    """Satu MB per material, dipancarkan menjadi objek per bangunan."""
    def __init__(self, prefix):
        self.prefix, self.d = prefix, {}

    def __getitem__(self, k):
        return self.d.setdefault(k, MB())

    def emit(self, collection, parent=None, smooth=()):
        out = []
        for k, mb in self.d.items():
            ob = emit_mesh(mb, '%s_%s' % (self.prefix, k), k, collection, parent, k in smooth)
            if ob:
                out.append(ob)
        return out


def emit_mesh(mb, name, matkey, collection, parent=None, smooth=False):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata(mb.v, [], mb.f)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT[matkey])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def new_root(name, coll, loc, rot_z=0.0):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 3
    e.location = loc
    e.rotation_euler = (0, 0, rot_z)
    coll.objects.link(e)
    return e

SIDES = ('S', 'N', 'W', 'E')

def rect_faces(x0, y0, x1, y1):
    return (('S', y0, x0, x1), ('N', y1, x0, x1), ('W', x0, y0, y1), ('E', x1, y0, y1))

# ------------------------------------------------------------------ ornamen Melayu
def tebar_layar(K, face, c, uc, zb, half, h, t=0.0, wall='ds_wall2', orn='yel'):
    """Bidang segitiga (tebar layar) dengan ukiran awan larat kuning."""
    K[wall].panel(face, c, [(uc - half, zb), (uc + half, zb), (uc, zb + h)], t, t + 0.08)
    s = max(h / 4.0, 0.35)
    tt0, tt1 = t + 0.08, t + 0.13
    K[orn].ribbon(face, c, [(uc - half, zb + 0.08), (uc, zb + h - 0.05), (uc + half, zb + 0.08)], 0.24 * s, tt0, tt1)
    K[orn].ribbon(face, c, [(uc - half, zb + 0.12), (uc + half, zb + 0.12)], 0.24 * s, tt0, tt1)
    spirals = ((0.38, 0.30, 0.24, 1.55, 1.5 * PI), (0.70, 0.15, 0.11, 1.4, 1.0 * PI), (0.14, 0.62, 0.10, 1.3, 1.5 * PI))
    for sg in (-1, 1):
        prev_start = None
        for (cxf, czf, rf, turns, th0) in spirals:
            pts = []
            N = 44
            for i in range(N + 1):
                q = i / N
                ang = th0 + q * turns * 2 * PI
                rr = rf * h * (1 - 0.78 * q)
                pts.append((uc + sg * (cxf * half + rr * math.cos(ang)), zb + czf * h + rr * math.sin(ang)))
            K[orn].ribbon(face, c, pts, 0.11 * s, tt0, tt1)
            if prev_start is None:
                a = (uc + sg * 0.06 * half, zb + 0.10 * h)
                b = pts[0]
                mid = ((a[0] + b[0]) / 2, min(a[1], b[1]) - 0.02 * h)
                K[orn].ribbon(face, c, [a, mid, b], 0.10 * s, tt0, tt1)
                prev_start = pts[0]
        # sulur penghubung ke ikal atas
        K[orn].ribbon(face, c, [(uc + sg * 0.04 * half, zb + 0.45 * h), (uc + sg * 0.12 * half, zb + 0.52 * h)], 0.09 * s, tt0, tt1)
    # tangkai tengah + bunga puncak
    K[orn].ribbon(face, c, [(uc, zb + 0.1 * h), (uc, zb + 0.78 * h)], 0.16 * s, tt0, tt1)
    K[orn].panel(face, c, [(uc, zb + 0.70 * h), (uc + 0.07 * half, zb + 0.80 * h), (uc, zb + 0.90 * h), (uc - 0.07 * half, zb + 0.80 * h)], tt0, tt1)


def spiral_pts(cu, cz, r, turns, th0, sg=1, n=36, shrink=0.8):
    pts = []
    for i in range(n + 1):
        q = i / n
        a = th0 + q * turns * 2 * PI
        rr = r * (1 - shrink * q)
        pts.append((cu + sg * rr * math.cos(a), cz + rr * math.sin(a)))
    return pts


def petal(K, key, face, c, cu, cz, ang, r, t0, t1):
    du, dz = math.cos(ang), math.sin(ang)
    pu, pz = -dz, du
    pts = [(cu + du * 0.12 * r, cz + dz * 0.12 * r),
           (cu + du * 0.55 * r + pu * 0.3 * r, cz + dz * 0.55 * r + pz * 0.3 * r),
           (cu + du * r, cz + dz * r),
           (cu + du * 0.55 * r - pu * 0.3 * r, cz + dz * 0.55 * r - pz * 0.3 * r)]
    K[key].panel(face, c, pts, t0, t1)


def kerawang_strip(K, face, c, u0, u1, zc, h, t, key='ds_trim', step=0.34):
    """Deretan belah ketupat (kerawang) pada lis kuning."""
    n = max(1, int((u1 - u0) / step))
    s = (u1 - u0) / n
    for i in range(n):
        uc = u0 + s * (i + 0.5)
        K[key].panel(face, c, [(uc, zc - h / 2), (uc + s * 0.32, zc), (uc, zc + h / 2), (uc - s * 0.32, zc)], t, t + 0.025)


def malay_door(K, face, c, uc, z0, w, h, t=0.0, body='door', orn='carve', back='shadow', frame='ds_trim', transom=True):
    """Pintu dua daun bermotif Melayu: bunga cengkih, awan larat, pucuk rebung, dan kerawang di atas pintu."""
    fw = 0.2
    K[frame].fbox(face, c, uc - w / 2 - fw, uc + w / 2 + fw, z0, z0 + h + fw, t, t + 0.12)
    K[orn].fbox(face, c, uc - w / 2 - fw, uc - w / 2 - fw + 0.06, z0, z0 + h + fw, t + 0.12, t + 0.15)
    K[orn].fbox(face, c, uc + w / 2 + fw - 0.06, uc + w / 2 + fw, z0, z0 + h + fw, t + 0.12, t + 0.15)
    K[orn].fbox(face, c, uc - w / 2 - fw - 0.08, uc + w / 2 + fw + 0.08, z0 + h + fw, z0 + h + fw + 0.14, t, t + 0.2)
    lw = w / 2 - 0.015
    T0, T1, T2 = t + 0.12, t + 0.18, t + 0.215
    for sg in (-1, 1):
        lu0 = uc + 0.015 if sg > 0 else uc - w / 2
        lu1 = lu0 + lw
        cu = (lu0 + lu1) / 2
        K[body].fbox(face, c, lu0, lu1, z0, z0 + h, T0, T1)
        bands = ((0.68, 0.95), (0.33, 0.63), (0.05, 0.28))
        for (pa, pb) in bands:
            za, zb = z0 + pa * h, z0 + pb * h
            ua, ub = lu0 + 0.09, lu1 - 0.09
            K[orn].ribbon(face, c, [(ua, za), (ub, za), (ub, zb), (ua, zb), (ua, za)], 0.045, T1, T2)
        # panel atas: bunga cengkih (empat kelopak) + sudut daun
        za, zb = z0 + 0.68 * h, z0 + 0.95 * h
        zc = (za + zb) / 2
        r = min(lw * 0.32, (zb - za) * 0.38)
        for k in range(4):
            petal(K, orn, face, c, cu, zc, PI / 4 + k * PI / 2, r, T1, T2)
        K[orn].panel(face, c, [(cu - 0.05, zc), (cu, zc - 0.05), (cu + 0.05, zc), (cu, zc + 0.05)], T1, T2 + 0.01)
        for (du, dz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            pu, pz = cu + du * (lw / 2 - 0.16), zc + dz * ((zb - za) / 2 - 0.12)
            K[orn].panel(face, c, [(pu - du * 0.07, pz), (pu, pz), (pu, pz - dz * 0.07)], T1, T2)
        # panel tengah: sepasang ikal awan larat berbentuk S
        za, zb = z0 + 0.33 * h, z0 + 0.63 * h
        hh = zb - za
        rr = min(lw * 0.2, hh * 0.2)
        p1 = spiral_pts(cu - lw * 0.12, za + hh * 0.66, rr, 1.4, 1.5 * PI, 1, 30, 0.78)
        p2 = spiral_pts(cu + lw * 0.12, za + hh * 0.34, rr, 1.4, 0.5 * PI, 1, 30, 0.78)
        K[orn].ribbon(face, c, p1, 0.035, T1, T2)
        K[orn].ribbon(face, c, p2, 0.035, T1, T2)
        K[orn].ribbon(face, c, [p1[0], (cu, za + hh * 0.5), p2[0]], 0.035, T1, T2)
        for (lu, lz, a) in ((cu + lw * 0.22, za + hh * 0.75, 0.9), (cu - lw * 0.22, za + hh * 0.25, 0.9 + PI)):
            petal(K, orn, face, c, lu, lz, a, rr * 0.9, T1, T2)
        # panel bawah: pucuk rebung
        za, zb = z0 + 0.05 * h, z0 + 0.28 * h
        ua, ub = lu0 + 0.13, lu1 - 0.13
        ntri = 2
        sw = (ub - ua) / ntri
        for k in range(ntri):
            a = ua + k * sw
            apex = (a + sw / 2, zb - 0.05)
            K[orn].ribbon(face, c, [(a + 0.02, za + 0.04), apex, (a + sw - 0.02, za + 0.04), (a + 0.02, za + 0.04)], 0.03, T1, T2)
            K[orn].ribbon(face, c, [(a + sw / 2, za + 0.06), (a + sw / 2, zb - 0.16)], 0.025, T1, T2)
            sp = spiral_pts(a + sw / 2, za + 0.12, sw * 0.12, 1.1, PI, 1, 16, 0.7)
            K[orn].ribbon(face, c, sp, 0.02, T1, T2)
        # tombol pintu
        kn = lu1 - 0.12 if sg < 0 else lu0 + 0.12
        K['gold'].fbox(face, c, kn - 0.03, kn + 0.03, z0 + 0.45 * h, z0 + 0.53 * h, T1, T1 + 0.06)
    # kerawang di atas pintu
    if transom:
        zt0 = z0 + h + fw + 0.14
        zt1 = zt0 + 0.62
        ua, ub = uc - w / 2 - fw, uc + w / 2 + fw
        K[frame].fbox(face, c, ua, ub, zt0, zt1, t, t + 0.1)
        K[back].fbox(face, c, ua + 0.08, ub - 0.08, zt0 + 0.08, zt1 - 0.08, t + 0.1, t + 0.11)
        n = max(2, int((ub - ua - 0.16) / 0.42))
        s = (ub - ua - 0.16) / n
        zc = (zt0 + zt1) / 2
        for k in range(n):
            cu = ua + 0.08 + s * (k + 0.5)
            K[orn].ribbon(face, c, [(cu, zc - 0.2), (cu + s * 0.42, zc), (cu, zc + 0.2), (cu - s * 0.42, zc), (cu, zc - 0.2)], 0.035, t + 0.1, t + 0.15)
            K[orn].ribbon(face, c, spiral_pts(cu, zc, 0.09, 1.2, 0.0, 1 if k % 2 else -1, 16, 0.7), 0.025, t + 0.1, t + 0.15)
        K[orn].fbox(face, c, ua + 0.08, ub - 0.08, zt0 + 0.08, zt0 + 0.12, t + 0.1, t + 0.15)
        K[orn].fbox(face, c, ua + 0.08, ub - 0.08, zt1 - 0.12, zt1 - 0.08, t + 0.1, t + 0.15)



def window_ds(K, face, c, uc, z0, w=1.5, h=2.3):
    K['yel'].fbox(face, c, uc - w / 2, uc + w / 2, z0, z0 + h, 0, 0.06)
    for (a, b, zz0, zz1) in ((uc - w / 2 - 0.1, uc + w / 2 + 0.1, z0 + h, z0 + h + 0.12),
                             (uc - w / 2 - 0.1, uc + w / 2 + 0.1, z0 - 0.12, z0),
                             (uc - w / 2 - 0.1, uc - w / 2, z0, z0 + h),
                             (uc + w / 2, uc + w / 2 + 0.1, z0, z0 + h),
                             (uc - 0.04, uc + 0.04, z0, z0 + h)):
        K['ds_trim'].fbox(face, c, a, b, zz0, zz1, 0, 0.09)
    for k in range(1, 7):
        z = z0 + h * k / 7
        K['yel2'].fbox(face, c, uc - w / 2, uc + w / 2, z - 0.025, z + 0.025, 0.06, 0.08)


def masonry_base(K, x0, y0, x1, y1, top, bay=3.0, pier=0.55):
    for face, c, u0, u1 in rect_faces(x0, y0, x1, y1):
        n = max(1, round((u1 - u0) / bay))
        st = (u1 - u0) / n
        for i in range(n + 1):
            u = u0 + i * st
            K['mas'].fbox(face, c, u - pier / 2, u + pier / 2, 0, top, -0.35, 0.05)
        for i in range(n):
            a, b = u0 + i * st + pier / 2, u0 + (i + 1) * st - pier / 2
            rise = min((b - a) / 2, 0.75)
            K['mas'].arch_panel(face, c, a, b, top - 0.22 - rise, rise, top, -0.3, 0.0, 10)
    if x1 - x0 > 2.4 and y1 - y0 > 2.4:
        K['shadow'].box(x0 + 1.0, y0 + 1.0, 0.0, x1 - 1.0, y1 - 1.0, top)


def post_base(K, x0, y0, x1, y1, top, sp=3.5):
    nx = max(1, round((x1 - x0) / sp)); ny = max(1, round((y1 - y0) / sp))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            K['mas'].box(x - 0.25, y - 0.25, 0, x + 0.25, y + 0.25, top)


def ds_block(K, x0, y0, x1, y1, FL, EAVE, faces=SIDES, base='arch', bay=2.9, skip=None):
    skip = skip or {}
    if base == 'arch':
        masonry_base(K, x0, y0, x1, y1, FL - 0.35)
    else:
        post_base(K, x0, y0, x1, y1, FL - 0.35)
    K['mas'].box(x0 - 0.15, y0 - 0.15, FL - 0.35, x1 + 0.15, y1 + 0.15, FL - 0.05)
    K['ds_trim'].box(x0 - 0.18, y0 - 0.18, FL - 0.05, x1 + 0.18, y1 + 0.18, FL + 0.22)
    t = 0.25
    K['ds_wall'].box(x0, y0, FL, x1, y0 + t, EAVE)
    K['ds_wall'].box(x0, y1 - t, FL, x1, y1, EAVE)
    K['ds_wall'].box(x0, y0, FL, x0 + t, y1, EAVE)
    K['ds_wall'].box(x1 - t, y0, FL, x1, y1, EAVE)
    for face, c, u0, u1 in rect_faces(x0, y0, x1, y1):
        K['yel'].fbox(face, c, u0, u1, EAVE - 0.5, EAVE - 0.15, 0, 0.04)
        K['ds_trim'].fbox(face, c, u0, u1, EAVE - 0.15, EAVE, 0, 0.06)
        kerawang_strip(K, face, c, u0 + 0.1, u1 - 0.1, EAVE - 0.325, 0.25, 0.04)
        if face in faces:
            n = max(1, int((u1 - u0) // bay))
            st = (u1 - u0) / n
            for i in range(n):
                uc = u0 + st * (i + 0.5)
                if any(a <= uc <= b for a, b in skip.get(face, ())):
                    continue
                window_ds(K, face, c, uc, FL + 0.55)


def eave_dress(K, x0, y0, x1, y1, z, over, sides=SIDES):
    """Lisplang hijau + renda kuning di sekeliling tepi atap."""
    X0, Y0, X1, Y1 = x0 - over, y0 - over, x1 + over, y1 + over
    for face, c, u0, u1 in rect_faces(X0, Y0, X1, Y1):
        if face not in sides:
            continue
        K['ds_trim'].fbox(face, c, u0, u1, z - 0.22, z + 0.02, -0.05, 0.03)
        K['yel'].fringe(face, c, u0 + 0.05, u1 - 0.05, z - 0.22, 0.3, 0.28, -0.02)


def lantern(K, cx, cy, zb, s=1.0):
    """Menara tinjau (lentera) bertingkat dua di puncak atap."""
    w1, w2 = 4.4 * s, 2.8 * s
    K['ds_wall'].frustum(cx, cy, zb, w1, w1, zb + 3.0 * s, w1, w1)
    for face, c, u0, u1 in rect_faces(cx - w1 / 2, cy - w1 / 2, cx + w1 / 2, cy + w1 / 2):
        uc = (u0 + u1) / 2
        for du in (-0.9 * s, 0.9 * s):
            K['yel'].fbox(face, c, uc + du - 0.6 * s, uc + du + 0.6 * s, zb + 1.2 * s, zb + 2.4 * s, 0, 0.05)
            K['ds_trim'].fbox(face, c, uc + du - 0.04, uc + du + 0.04, zb + 1.2 * s, zb + 2.4 * s, 0.05, 0.08)
        K['ds_trim'].fbox(face, c, u0, u1, zb + 2.4 * s, zb + 2.55 * s, 0, 0.07)
        K['yel'].fbox(face, c, u0, u1, zb + 2.55 * s, zb + 3.0 * s, 0, 0.05)
    z = zb + 3.0 * s
    K['ds_trim'].frustum(cx, cy, z - 0.15 * s, w1 + 1.4 * s, w1 + 1.4 * s, z, w1 + 1.4 * s, w1 + 1.4 * s)
    K['ds_roof'].frustum(cx, cy, z, w1 + 1.4 * s, w1 + 1.4 * s, z + 1.2 * s, w2 + 0.2 * s, w2 + 0.2 * s)
    z2 = z + 1.2 * s
    K['ds_wall'].frustum(cx, cy, z2, w2, w2, z2 + 1.6 * s, w2, w2)
    for face, c, u0, u1 in rect_faces(cx - w2 / 2, cy - w2 / 2, cx + w2 / 2, cy + w2 / 2):
        uc = (u0 + u1) / 2
        K['yel'].fbox(face, c, uc - 0.8 * s, uc + 0.8 * s, z2 + 0.3 * s, z2 + 1.3 * s, 0, 0.05)
        K['ds_trim'].fbox(face, c, uc - 0.04, uc + 0.04, z2 + 0.3 * s, z2 + 1.3 * s, 0.05, 0.08)
    z3 = z2 + 1.6 * s
    K['ds_trim'].frustum(cx, cy, z3 - 0.12 * s, w2 + 1.0 * s, w2 + 1.0 * s, z3, w2 + 1.0 * s, w2 + 1.0 * s)
    K['ds_roof'].frustum(cx, cy, z3, w2 + 1.0 * s, w2 + 1.0 * s, z3 + 1.9 * s, 0.12, 0.12)
    K['yel'].cyl(cx, cy, z3 + 1.85 * s, z3 + 2.7 * s, 0.07 * s, 0.03, 8)
    K['yel'].sphere(cx, cy, z3 + 2.35 * s, 0.17 * s, 10)


def roof_vent(K, x, y, z, s=1.0):
    K['yel'].box(x - 0.6 * s, y - 0.6 * s, z, x + 0.6 * s, y + 0.6 * s, z + 1.0 * s)
    K['ds_trim'].frustum(x, y, z + 1.0 * s, 1.7 * s, 1.7 * s, z + 1.7 * s, 0.1, 0.1)


def stair_y(K, x0, x1, y_top, z_top, direction=-1, rise=0.17, tread=0.3, mat='mas', cheek=0.35):
    n = max(1, math.ceil(z_top / rise))
    r = z_top / n
    for i in range(1, n):
        ya = y_top + direction * (i - 1) * tread
        yb = y_top + direction * i * tread
        K[mat].box(x0, ya, 0, x1, yb, z_top - i * r)
    run = (n - 1) * tread
    y_end = y_top + direction * run
    for xx in (x0 - cheek, x1):
        poly = [(y_top, z_top + 0.9), (y_top, 0.0), (y_end, 0.0), (y_end, 0.9)]
        if direction < 0:
            poly = poly[::-1]
        K[mat].prism_x(xx, xx + cheek, poly)
        K['ds_trim'].prism_x(xx - 0.02, xx + cheek + 0.02,
                              ([(y_top, z_top + 1.05), (y_top, z_top + 0.9), (y_end, 0.9), (y_end, 1.05)])[::(-1 if direction < 0 else 1)])
    return y_end


# ------------------------------------------------------------------ ISTANA DARUSSALAM
def build_darussalam(root):
    C = new_coll('Istana_Darussalam', root)
    P = new_root('Darussalam_Root', C, (0, -15, 0), PI)   # fasad lokal -Y menghadap utara
    K = Kit('DS')
    FL, EAVE = 2.4, 6.0

    # A. Balai utama memanjang di tepi sungai
    ds_block(K, -30, 4, 30, 18, FL, EAVE, skip={'N': [(6.4, 9.6)]})
    malay_door(K, 'N', 18, 8.0, FL, 1.8, 2.6, 0.0)
    K['ds_roof'].hip(-30, 4, 30, 18, EAVE - 0.3, 5.0, 1.1)
    eave_dress(K, -30, 4, 30, 18, EAVE - 0.3, 1.1)
    for x in (-23.0, 23.0):
        roof_vent(K, x, 11, EAVE + 4.4, 1.0)

    # B. Balai penghadapan di depan, dengan menara tinjau
    ds_block(K, -10, -12, 10, 4.2, FL, EAVE, skip={'S': [(-2.0, 2.0)]})
    K['ds_roof'].hip(-10, -12, 10, 4.2, EAVE - 0.3, 5.6, 1.1)
    eave_dress(K, -10, -12, 10, 4.2, EAVE - 0.3, 1.1, ('S', 'W', 'E'))
    lantern(K, 0, -3.9, EAVE + 3.4, 1.0)

    # C. Anjung (serambi) depan dengan tebar layar besar
    K['mas'].box(-6.2, -18.2, FL - 0.35, 6.2, -12, FL - 0.05)
    masonry_base(K, -6, -18, 6, -12, FL - 0.35, 3.0)
    K['floor'].box(-6.0, -18.0, FL - 0.05, 6.0, -12, FL + 0.02)
    for x in (-5.8, -2.1, 2.1, 5.8):
        for y in (-17.8, -12.3):
            K['ds_trim'].box(x - 0.18, y - 0.18, FL, x + 0.18, y + 0.18, EAVE)
            K['yel'].box(x - 0.24, y - 0.24, FL, x + 0.24, y + 0.24, FL + 0.3)
            K['yel'].box(x - 0.24, y - 0.24, EAVE - 0.5, x + 0.24, y + 0.24, EAVE - 0.3)
    for (a, b) in ((-5.8, -2.1), (2.1, 5.8)):
        K['ds_trim'].box(a, -17.9, FL + 0.95, b, -17.7, FL + 1.05)
        n = int((b - a) / 0.22)
        for i in range(1, n):
            x = a + (b - a) * i / n
            K['yel'].box(x - 0.04, -17.84, FL, x + 0.04, -17.76, FL + 0.95)
    for y0 in (-17.8,):
        for xs in (-5.8, 5.8):
            for i in range(1, 22):
                y = -17.8 + 5.5 * i / 22
                K['yel'].box(xs - 0.04, y - 0.04, FL, xs + 0.04, y + 0.04, FL + 0.95)
            K['ds_trim'].box(xs - 0.1, -17.8, FL + 0.95, xs + 0.1, -12.3, FL + 1.05)
    K['ds_trim'].box(-6.2, -18.3, EAVE - 0.3, 6.2, -12, EAVE)
    K['yel'].fringe('S', -18.3, -6.2, 6.2, EAVE - 0.3, 0.32, 0.28, 0.02)
    # pintu utama bermotif Melayu
    malay_door(K, 'S', -12, 0.0, FL, 2.2, 2.55, 0.0)
    # atap pelana anjung + tebar layar
    ZG, HG = EAVE - 0.3, 5.3
    K['ds_roof'].gable_y(-7.4, -19.2, 7.4, -6.0, ZG, HG)
    tebar_layar(K, 'S', -19.2, 0.0, ZG + 0.05, 6.9, HG - 0.35, 0.0)
    K['ds_trim'].ribbon('S', -19.2, [(-7.5, ZG - 0.05), (0, ZG + HG + 0.1), (7.5, ZG - 0.05)], 0.35, -0.02, 0.12)
    K['yel'].cyl(0, -19.3, ZG + HG, ZG + HG + 1.1, 0.08, 0.03, 8)
    # tangga utama
    stair_y(K, -2.0, 2.0, -18.0, FL, -1)

    # D. Sayap ujung barat & timur (atap pelana dengan tebar layar kecil)
    for sg in (-1, 1):
        x0, x1 = (-36, -26) if sg < 0 else (26, 36)
        xc = (x0 + x1) / 2
        ds_block(K, x0, 0, x1, 22, FL, EAVE, skip={'S': [(xc - 1.5, xc + 1.5)]})
        malay_door(K, 'S', 0, xc, FL, 1.8, 2.55, 0.0)
        K['ds_roof'].gable_y(x0 - 1.0, -1.0, x1 + 1.0, 23.0, EAVE - 0.3, 4.6)
        eave_dress(K, x0, 0, x1, 22, EAVE - 0.3, 1.0, ('W', 'E'))
        for (face, c) in (('S', -1.0), ('N', 23.0)):
            tebar_layar(K, face, c, (x0 + x1) / 2, EAVE - 0.25, 5.4, 4.25, 0.0)
            K['ds_trim'].ribbon(face, c, [(x0 - 1.05, EAVE - 0.35), ((x0 + x1) / 2, EAVE - 0.3 + 4.7), (x1 + 1.05, EAVE - 0.35)], 0.3, -0.02, 0.12)
            K['yel'].fringe(face, c, x0 - 0.9, x1 + 0.9, EAVE - 0.3, 0.32, 0.28, 0.0)
        stair_y(K, (x0 + x1) / 2 - 1.3, (x0 + x1) / 2 + 1.3, 0.0, FL, -1)

    # E. Bangunan kediaman timur di atas tiang + selasar
    ds_block(K, 44, -6, 60, 10, FL, EAVE, base='posts', skip={'S': [(50.5, 53.5)]})
    malay_door(K, 'S', -6, 52.0, FL, 1.8, 2.55, 0.0)
    K['ds_roof'].hip(44, -6, 60, 10, EAVE - 0.3, 5.0, 1.1)
    eave_dress(K, 44, -6, 60, 10, EAVE - 0.3, 1.1)
    K['mas'].box(36, 7.5, FL - 0.35, 44, 11.5, FL - 0.05)
    post_base(K, 36, 7.5, 44, 11.5, FL - 0.35, 4.0)
    for x in (36.5, 40, 43.5):
        for y in (7.7, 11.3):
            K['ds_trim'].box(x - 0.13, y - 0.13, FL, x + 0.13, y + 0.13, EAVE - 0.6)
    K['ds_roof'].hip(36, 7.4, 44, 11.6, EAVE - 0.6, 1.6, 0.5)
    stair_y(K, 50.7, 53.3, -6.0, FL, -1)

    # F. Balai kecil barat dengan lentera
    ds_block(K, -52, -2, -40, 10, FL, EAVE)
    K['ds_roof'].hip(-52, -2, -40, 10, EAVE - 0.3, 4.6, 1.0)
    eave_dress(K, -52, -2, -40, 10, EAVE - 0.3, 1.0)
    lantern(K, -46, 4, EAVE + 3.3, 0.6)
    K['mas'].box(-40, 3, FL - 0.35, -36, 7, FL - 0.05)
    post_base(K, -40, 3, -36, 7, FL - 0.35, 4.0)
    K['ds_roof'].hip(-40, 2.8, -36, 7.2, EAVE - 0.6, 1.4, 0.4)

    # G. Tangga dan dermaga ke sungai (sisi belakang, +Y lokal)
    K['mas'].box(5.5, 18, FL - 0.35, 10.5, 20, FL - 0.05)
    stair_y(K, 6.5, 9.5, 20.0, FL, +1)
    K['concrete'].box(4.5, 24.0, -1.2, 11.5, 33.0, 0.25)
    for x in (4.7, 11.3):
        for i in range(0, 10):
            y = 24.2 + i * 0.95
            K['white'].box(x - 0.06, y - 0.06, 0.25, x + 0.06, y + 0.06, 1.15)
        K['white'].box(x - 0.08, 24.1, 1.1, x + 0.08, 32.9, 1.2)

    K.emit(C, P, smooth=())
    return P


# ------------------------------------------------------------------ ISTANA DARUL AMAN
def window_da(K, face, c, uc, z0, w=1.2, h=2.5, arched=False):
    K['da_green'].fbox(face, c, uc - w / 2 - 0.16, uc + w / 2 + 0.16, z0 - 0.16, z0 + h + 0.16, 0, 0.06)
    K['da_win'].fbox(face, c, uc - w / 2, uc + w / 2, z0, z0 + h, 0.06, 0.1)
    K['da_green'].fbox(face, c, uc - 0.035, uc + 0.035, z0, z0 + h, 0.1, 0.13)
    K['da_green'].fbox(face, c, uc - w / 2, uc + w / 2, z0 + h * 0.66, z0 + h * 0.66 + 0.07, 0.1, 0.13)
    for k in range(1, 9):
        z = z0 + h * 0.66 * k / 9
        K['da_green'].fbox(face, c, uc - w / 2, uc + w / 2, z - 0.015, z + 0.015, 0.1, 0.12)
    if arched:
        pts = [(uc + (w / 2 + 0.08) * math.cos(PI - PI * k / 12), z0 + h + 0.08 + (w / 2 + 0.08) * math.sin(PI - PI * k / 12)) for k in range(13)]
        K['da_green'].ribbon(face, c, pts, 0.18, 0, 0.08)
        K['da_win'].panel(face, c, [(uc - w / 2, z0 + h)] + [(uc + (w / 2) * math.cos(PI - PI * k / 10), z0 + h + (w / 2) * math.sin(PI - PI * k / 10)) for k in range(1, 10)] + [(uc + w / 2, z0 + h)], 0.04, 0.09)
    else:
        K['da_green'].fbox(face, c, uc - w / 2 - 0.3, uc + w / 2 + 0.3, z0 + h + 0.16, z0 + h + 0.36, 0, 0.18)


def da_facade(K, face, c, u0, u1, PL, F2, TOP, bay=3.0, skip=(), doors=()):
    """Bingkai hijau (gaya rangka) dan jendela di fasad kuning."""
    K['da_green'].fbox(face, c, u0, u1, PL, PL + 1.0, 0, 0.03)          # lis bawah hijau
    K['da_green'].fbox(face, c, u0, u1, F2 - 0.18, F2 + 0.18, 0, 0.12)  # lis lantai
    K['da_green'].fbox(face, c, u0, u1, TOP - 0.45, TOP, 0, 0.14)       # lis atas
    n = max(1, round((u1 - u0) / bay))
    st = (u1 - u0) / n
    for i in range(n + 1):
        u = u0 + i * st
        K['da_green'].fbox(face, c, u - 0.13, u + 0.13, PL, TOP, 0, 0.08)
    for i in range(n):
        uc = u0 + st * (i + 0.5)
        if any(a <= uc <= b for a, b in skip):
            continue
        if any(abs(uc - d) < st / 2 for d in doors):
            malay_door(K, face, c, uc, PL, 1.6, 2.9, 0.0, body='da_win', frame='da_green')
        else:
            window_da(K, face, c, uc, PL + 1.1, 1.15, 2.6)
        window_da(K, face, c, uc, F2 + 0.75, 1.15, 2.5)
        K['da_green'].fbox(face, c, uc - st / 2, uc + st / 2, F2 + 3.55, F2 + 3.7, 0, 0.05)


def da_tower(K, cx, y0, y1, PL, F2, TOP, outer):
    w = 5.0
    x0, x1 = cx - w / 2, cx + w / 2
    ZT = 13.2
    # lantai dasar: lorong berlengkung
    for (xa, xb) in ((x0, x0 + 0.9), (x1 - 0.9, x1)):
        for (ya, yb) in ((y0, y0 + 0.9), (y1 - 0.9, y1)):
            K['column'].box(xa, ya, 0, xb, yb, F2 - 0.3)
    K['da_wall'].arch_panel('S', y0, x0 + 0.9, x1 - 0.9, F2 - 0.3 - 1.6 - 0.15, 1.6, F2 - 0.3, -0.9, 0.0, 14)
    for face, c in (('W', x0), ('E', x1)):
        K['da_wall'].arch_panel(face, c, y0 + 0.9, y1 - 0.9, F2 - 0.3 - 1.6 - 0.15, 1.6, F2 - 0.3, -0.9, 0.0, 14)
    K['column'].box(x0 - 0.1, y0 - 0.1, F2 - 0.3, x1 + 0.1, y1 + 0.1, F2 + 0.05)
    # badan menara
    t = 0.3
    K['da_wall'].box(x0, y0, F2, x1, y0 + t, ZT)
    K['da_wall'].box(x0, y1 - t, F2, x1, y1, ZT)
    K['da_wall'].box(x0, y0, F2, x0 + t, y1, ZT)
    K['da_wall'].box(x1 - t, y0, F2, x1, y1, ZT)
    for face, c, u0, u1 in rect_faces(x0, y0, x1, y1):
        K['da_green'].fbox(face, c, u0, u0 + 0.3, F2, ZT, 0, 0.1)
        K['da_green'].fbox(face, c, u1 - 0.3, u1, F2, ZT, 0, 0.1)
        K['da_green'].fbox(face, c, u0, u1, F2 - 0.1, F2 + 0.25, 0, 0.14)
        K['da_green'].fbox(face, c, u0, u1, TOP - 0.45, TOP, 0, 0.12)
        uc = (u0 + u1) / 2
        if face == 'S' or face == outer:
            window_da(K, face, c, uc, F2 + 0.9, 1.3, 2.7, arched=True)
            K['da_green'].ribbon(face, c, [(u0 + 0.3, F2 + 0.4), (uc, ZT - 0.3), (u1 - 0.3, F2 + 0.4)], 0.2, 0.05, 0.12)
            K['da_green'].ribbon(face, c, [(u0 + 0.3, TOP + 0.2), (uc, ZT - 0.3), (u1 - 0.3, TOP + 0.2)], 0.14, 0.05, 0.12)
            window_da(K, face, c, uc, TOP + 0.6, 0.9, 1.4)
        else:
            window_da(K, face, c, uc, F2 + 0.9, 1.0, 2.3)
    # kornis + kubah hitam
    K['da_green'].box(x0 - 0.35, y0 - 0.35, ZT, x1 + 0.35, y1 + 0.35, ZT + 0.4)
    K['da_wall'].box(x0 + 0.1, y0 + 0.1, ZT + 0.4, x1 - 0.1, y1 - 0.1, ZT + 0.75)
    K['da_green'].box(x0 - 0.05, y0 - 0.05, ZT + 0.75, x1 + 0.05, y1 + 0.05, ZT + 0.9)
    cy = (y0 + y1) / 2
    zb = ZT + 0.9
    prof = [(2.35, zb), (2.55, zb + 0.35), (2.65, zb + 0.9), (2.55, zb + 1.5), (2.25, zb + 2.05),
            (1.75, zb + 2.55), (1.1, zb + 2.95), (0.5, zb + 3.2), (0.12, zb + 3.35), (0.02, zb + 3.38)]
    K['dome'].lathe(cx, cy, prof, 32)
    K['gold'].cyl(cx, cy, zb + 3.3, zb + 4.3, 0.09, 0.04, 10)
    K['gold'].sphere(cx, cy, zb + 3.75, 0.22, 12)


def build_darul_aman(root):
    C = new_coll('Istana_Darul_Aman', root)
    P = new_root('DarulAman_Root', C, (0, 85, 0), 0.0)    # fasad lokal -Y menghadap selatan
    K = Kit('DA')
    PL, F2, TOP = 0.7, 5.2, 9.6
    X0, X1, Y0, Y1 = -22.0, 22.0, -7.0, 9.0

    # plint + badan utama
    K['column'].box(X0 - 0.3, Y0 - 0.3, 0, X1 + 0.3, Y1 + 0.3, PL)
    t = 0.35
    K['da_wall'].box(X0, Y0, PL, X1, Y0 + t, TOP)
    K['da_wall'].box(X0, Y1 - t, PL, X1, Y1, TOP)
    K['da_wall'].box(X0, Y0, PL, X0 + t, Y1, TOP)
    K['da_wall'].box(X1 - t, Y0, PL, X1, Y1, TOP)
    K['da_wall'].box(X0 + 1, Y0 + 1, F2 - 0.2, X1 - 1, Y1 - 1, F2)      # pelat lantai
    da_facade(K, 'S', Y0, X0, X1, PL, F2, TOP, 3.0, skip=((-8.6, 8.6),), doors=(-15.0, 15.0))
    da_facade(K, 'N', Y1, X0, X1, PL, F2, TOP, 3.0, doors=(0.0,))
    da_facade(K, 'W', X0, Y0, Y1, PL, F2, TOP, 3.2)
    da_facade(K, 'E', X1, Y0, Y1, PL, F2, TOP, 3.2)

    # atap sayap: atap tempias + dinding loteng + perabung limas
    for (a, b) in ((X0, -8.5), (8.5, X1)):
        K['da_roof'].frustum((a + b) / 2, (Y0 + Y1) / 2, TOP - 0.55, (b - a) + 3.0, (Y1 - Y0) + 3.0, TOP + 0.35, (b - a) + 0.2, (Y1 - Y0) + 0.2)
        K['da_green'].frustum((a + b) / 2, (Y0 + Y1) / 2, TOP - 0.75, (b - a) + 3.05, (Y1 - Y0) + 3.05, TOP - 0.55, (b - a) + 3.05, (Y1 - Y0) + 3.05)
        K['da_wall'].box(a + 0.7, Y0 + 0.7, TOP, b - 0.7, Y1 - 0.7, TOP + 1.3)
        for face, c, u0, u1 in rect_faces(a + 0.7, Y0 + 0.7, b - 0.7, Y1 - 0.7):
            n = max(1, round((u1 - u0) / 2.2))
            for i in range(n):
                uc = u0 + (u1 - u0) * (i + 0.5) / n
                K['da_win'].fbox(face, c, uc - 0.45, uc + 0.45, TOP + 0.4, TOP + 1.0, 0, 0.05)
            K['da_green'].fbox(face, c, u0, u1, TOP + 1.1, TOP + 1.3, 0, 0.08)
        K['da_roof'].hip(a + 0.7, Y0 + 0.7, b - 0.7, Y1 - 0.7, TOP + 1.3, 3.4, 0.8)
        K['da_green'].frustum((a + b) / 2, (Y0 + Y1) / 2, TOP + 1.1, (b - a) + 0.2, (Y1 - Y0) + 0.2, TOP + 1.3, (b - a) + 0.2, (Y1 - Y0) + 0.2)
    # atap bagian tengah
    K['da_roof'].hip(-8.5, -5.0, 8.5, Y1, TOP - 0.1, 4.3, 0.8)
    K['da_green'].box(-9.3, -5.8, TOP - 0.3, 9.3, Y1 + 0.8, TOP - 0.1)

    # menara kembar berkubah
    da_tower(K, -6.0, -10.0, -5.0, PL, F2, TOP, 'W')
    da_tower(K, 6.0, -10.0, -5.0, PL, F2, TOP, 'E')

    # teluk tengah + pedimen segitiga hijau
    K['da_wall'].box(-3.5, -9.0, PL, 3.5, -7.0, TOP)
    K['da_green'].fbox('S', -9.0, -3.5, 3.5, TOP - 0.45, TOP, 0, 0.14)
    window_da(K, 'S', -9.0, 0.0, F2 + 0.7, 1.6, 2.7, arched=True)
    malay_door(K, 'S', -9.0, 0.0, PL, 2.0, 3.0, 0.0, body='da_win', frame='da_green')
    K['da_roof'].gable_y(-3.9, -9.8, 3.9, 2.0, TOP - 0.15, 3.6)
    K['da_green'].panel('S', -9.8, [(-3.75, TOP - 0.05), (3.75, TOP - 0.05), (0, TOP + 3.35)], 0.0, 0.1)
    K['da_wall'].panel('S', -9.8, [(-2.9, TOP + 0.35), (2.9, TOP + 0.35), (0, TOP + 2.75)], 0.1, 0.15)
    K['da_green'].ribbon('S', -9.8, [(-3.95, TOP - 0.25), (0, TOP + 3.6), (3.95, TOP - 0.25)], 0.3, -0.05, 0.2)
    for k in range(5):
        u = -1.6 + 0.8 * k
        K['da_green'].fbox('S', -9.8, u - 0.06, u + 0.06, TOP + 0.4, TOP + 0.4 + 2.2 * (1 - abs(u) / 2.9), 0.15, 0.2)
    K['gold'].cyl(0, -9.9, TOP + 3.3, TOP + 4.4, 0.08, 0.03, 8)
    K['gold'].sphere(0, -9.9, TOP + 3.9, 0.2, 10)

    # rotunda (serambi bundar dua lantai)
    rcx, rcy = 0.0, -12.4
    K['column'].lathe(rcx, rcy, [(5.0, 0.0), (5.0, 0.35), (4.6, 0.35), (4.6, PL), (0.01, PL)], 40)
    K['column'].box(-2.6, -9.6, 0, 2.6, -7.0, PL)
    for i in range(8):
        a = 2 * PI * (i + 0.5) / 8
        x, y = rcx + 3.75 * math.cos(a), rcy + 3.75 * math.sin(a)
        K['column'].cyl(x, y, PL, PL + 0.3, 0.45, 0.4, 12)
        K['column'].cyl(x, y, PL + 0.3, F2 - 0.75, 0.33, 0.29, 12)
        K['column'].cyl(x, y, F2 - 0.75, F2 - 0.45, 0.3, 0.45, 12)
    K['column'].lathe(rcx, rcy, [(3.3, PL - 0.02), (3.3, PL + 0.02)], 40)
    K['da_wall'].ring(rcx, rcy, F2 - 0.45, F2 - 0.05, 3.3, 4.35, 40)
    K['da_green'].ring(rcx, rcy, F2 - 0.05, F2 + 0.25, 0.01, 4.5, 40)
    K['rail_brown'].ring(rcx, rcy, F2 + 0.25, F2 + 0.4, 4.0, 4.3, 40)
    K['rail_brown'].ring(rcx, rcy, F2 + 1.3, F2 + 1.45, 3.95, 4.35, 40)
    for i in range(56):
        a = 2 * PI * i / 56
        K['rail_brown'].cyl(rcx + 4.15 * math.cos(a), rcy + 4.15 * math.sin(a), F2 + 0.4, F2 + 1.3, 0.055, 0.055, 6)
    for i in range(16):
        a = 2 * PI * (i + 0.5) / 16
        x, y = rcx + 3.95 * math.cos(a), rcy + 3.95 * math.sin(a)
        K['column'].cyl(x, y, F2 + 0.25, TOP - 0.45, 0.11, 0.1, 10)
    K['da_wall'].lathe(rcx, rcy, [(2.9, F2 + 0.25), (2.9, TOP - 0.45)], 32)
    for i in range(6):
        a = PI + PI * (i + 0.5) / 6
        x, y = rcx + 2.92 * math.cos(a), rcy + 2.92 * math.sin(a)
        K['da_win'].boxr(x, y, F2 + 0.9, 1.0, 0.12, F2 + 3.4, a + PI / 2)
    K['da_wall'].ring(rcx, rcy, TOP - 0.45, TOP, 2.9, 4.25, 40)
    K['da_green'].ring(rcx, rcy, TOP, TOP + 0.2, 0.01, 4.45, 40)
    K['da_roof'].lathe(rcx, rcy, [(4.6, TOP + 0.2), (3.1, TOP + 0.95), (1.4, TOP + 1.6), (0.3, TOP + 1.95), (0.02, TOP + 2.0)], 40)
    K['da_green'].ring(rcx, rcy, TOP + 0.12, TOP + 0.35, 4.45, 4.65, 40)
    K['gold'].cyl(rcx, rcy, TOP + 1.9, TOP + 2.8, 0.07, 0.03, 8)

    # serambi lengkung sayap depan + balkon
    for sg in (-1, 1):
        a, b = sorted((sg * 8.6, sg * 21.6))
        ya, yb = -10.2, -7.0
        piers = [a + (b - a) * k / 3 for k in range(4)]
        for p in piers:
            K['column'].box(p - 0.45, ya, 0, p + 0.45, ya + 0.9, F2 - 0.35)
            K['column'].box(p - 0.55, ya - 0.1, 0, p + 0.55, ya + 1.0, PL + 0.2)
        for k in range(3):
            u0, u1 = piers[k] + 0.45, piers[k + 1] - 0.45
            r = (u1 - u0) / 2
            K['da_wall'].arch_panel('S', ya, u0, u1, F2 - 0.35 - 0.25 - r, r, F2 - 0.35, -0.9, 0.0, 16)
        end = b if sg > 0 else a
        face = 'E' if sg > 0 else 'W'
        K['column'].box(end - 0.45, yb - 0.6, 0, end + 0.45, yb, F2 - 0.35)
        K['da_wall'].arch_panel(face, end + (0.45 if sg > 0 else -0.45), ya + 0.9, yb - 0.6, F2 - 0.35 - 0.2 - 1.0, 1.0, F2 - 0.35, -0.9, 0.0, 12)
        K['column'].box(a - 0.5, ya - 0.3, F2 - 0.35, b + 0.5, yb, F2 + 0.05)
        K['da_green'].box(a - 0.55, ya - 0.35, F2 - 0.15, b + 0.55, ya - 0.25, F2 + 0.05)
        K['da_green'].box(a - 0.4, ya - 0.2, F2 + 1.0, b + 0.4, ya - 0.05, F2 + 1.12)
        n = int((b - a) / 0.2)
        for i in range(n + 1):
            x = a - 0.3 + (b - a + 0.6) * i / n
            K['da_green'].box(x - 0.025, ya - 0.17, F2 + 0.05, x + 0.025, ya - 0.08, F2 + 1.0)
        K['da_green'].box(end - 0.15, ya - 0.2, F2 + 1.0, end + 0.15, yb, F2 + 1.12)
        for i in range(16):
            y = ya - 0.2 + (yb - ya + 0.2) * i / 16
            K['da_green'].box(end - 0.03, y - 0.025, F2 + 0.05, end + 0.03, y + 0.025, F2 + 1.0)
    K.emit(C, P, smooth=('dome', 'gold'))
    return P


# ------------------------------------------------------------------ lanskap
def tube(mb, p0, p1, r0, r1, n=8):
    from mathutils import Vector
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    u = d.cross(up).normalized()
    v = d.cross(u)
    verts = []
    for (cc, r) in ((a, r0), (b, r1)):
        for i in range(n):
            ang = 2 * PI * i / n
            verts.append(tuple(cc + (u * math.cos(ang) + v * math.sin(ang)) * r))
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    mb.add(verts, faces)


def mesh_from(mb, name, matkey, smooth=True, uv_height=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mb.v, [], mb.f)
    me.materials.append(MAT[matkey])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if uv_height:
        uvl = me.uv_layers.new(name='UVMap')
        zs = [v[2] for v in mb.v]
        z0, z1 = min(zs), max(zs)
        for lp in me.loops:
            z = mb.v[lp.vertex_index][2]
            uvl.data[lp.index].uv = (0.5, (z - z0) / max(z1 - z0, 1e-4))
    return me


def leaf_cloud(mb, blobs, nleaf, L, W, shell=(0.55, 1.0)):
    for _ in range(nleaf):
        (c, br) = random.choice(blobs)
        z = random.uniform(-1, 1)
        t = random.uniform(0, 2 * PI)
        s = math.sqrt(1 - z * z)
        rad = br * (shell[0] + (shell[1] - shell[0]) * random.random() ** 0.5)
        p = (c[0] + s * math.cos(t) * rad, c[1] + s * math.sin(t) * rad, c[2] + z * rad * 0.8)
        a1 = random.uniform(0, 2 * PI)
        tilt = random.uniform(-0.7, 0.5)
        ax = (math.cos(a1) * math.cos(tilt), math.sin(a1) * math.cos(tilt), math.sin(tilt))
        px = (-math.sin(a1), math.cos(a1), 0.0)
        Lk = L * random.uniform(0.75, 1.25)
        v0 = p
        v1 = tuple(p[i] + ax[i] * Lk * 0.45 + px[i] * W / 2 for i in range(3))
        v2 = tuple(p[i] + ax[i] * Lk for i in range(3))
        v3 = tuple(p[i] + ax[i] * Lk * 0.45 - px[i] * W / 2 for i in range(3))
        mb.add([v0, v1, v2, v3], [(0, 1, 2, 3)])


def palm_meshes():
    out = []
    for H in (7.5, 9.5, 11.5):
        tr = MB()
        prof = [(0.27, 0.0), (0.24, 0.5)] + [(0.22 - 0.07 * k / 8, H * k / 8) for k in range(1, 9)]
        tr.lathe(0, 0, prof, 12)
        cr = MB()
        cr.lathe(0, 0, [(0.2, H - 0.3), (0.34, H + 0.2), (0.3, H + 0.55), (0.12, H + 0.85)], 12)
        rach, leafl = MB(), MB()
        nf = 15
        for i in range(nf):
            ang = 2 * PI * i / nf + random.uniform(-0.12, 0.12)
            ca, sa = math.cos(ang), math.sin(ang)
            young = (i % 5 == 0)
            L = random.uniform(3.2, 4.1) * (0.85 if young else 1.0)
            droop = random.uniform(0.4, 0.7) if young else random.uniform(1.3, 2.1)
            lift = random.uniform(1.2, 1.8) if young else random.uniform(0.5, 1.0)
            N = 20
            pts = []
            for k in range(N + 1):
                q = k / N
                r = q * L
                pts.append((r * ca, r * sa, H + 0.55 + lift * q - droop * q * q))
            for k in range(N):
                p0, p1 = pts[k], pts[k + 1]
                w0, w1 = 0.05 * (1 - k / N) + 0.01, 0.05 * (1 - (k + 1) / N) + 0.01
                rach.add([(p0[0] - sa * w0, p0[1] + ca * w0, p0[2]), (p0[0] + sa * w0, p0[1] - ca * w0, p0[2]),
                          (p1[0] + sa * w1, p1[1] - ca * w1, p1[2]), (p1[0] - sa * w1, p1[1] + ca * w1, p1[2])], [(0, 1, 2, 3)])
            for k in range(2, N):
                q = k / N
                p = pts[k]
                tx, ty, tz = (pts[k + 1][j] - pts[k - 1][j] for j in range(3))
                tl = math.sqrt(tx * tx + ty * ty + tz * tz) or 1
                tx, ty, tz = tx / tl, ty / tl, tz / tl
                ll = 1.05 * math.sin(PI * min(1.0, q * 1.05)) * (1.0 - 0.3 * q) + 0.12
                for sd in (-1, 1):
                    dx = sd * (-sa) * 0.82 + tx * 0.45
                    dy = sd * ca * 0.82 + ty * 0.45
                    dz = 0.35 - 0.95 * q
                    dl = math.sqrt(dx * dx + dy * dy + dz * dz)
                    dx, dy, dz = dx / dl, dy / dl, dz / dl
                    w = 0.055
                    tip = (p[0] + dx * ll, p[1] + dy * ll, p[2] + dz * ll - 0.08 * q)
                    m1 = (p[0] + dx * ll * 0.45 + tx * w, p[1] + dy * ll * 0.45 + ty * w, p[2] + dz * ll * 0.45 + tz * w)
                    m2 = (p[0] + dx * ll * 0.45 - tx * w, p[1] + dy * ll * 0.45 - ty * w, p[2] + dz * ll * 0.45 - tz * w)
                    leafl.add([p, m1, tip, m2], [(0, 1, 2, 3)])
        out.append([mesh_from(tr, 'Palm_trunk_%d' % H, 'trunk'), mesh_from(cr, 'Palm_crown_%d' % H, 'trunk'),
                    mesh_from(rach, 'Palm_rachis_%d' % H, 'frond'), mesh_from(leafl, 'Palm_leaflets_%d' % H, 'frond')])
    return out


def tree_meshes():
    out = []
    for vi, (H, R) in enumerate(((6.0, 3.3), (7.8, 4.3), (5.0, 2.7))):
        tr, core, lv = MB(), MB(), MB()
        tube(tr, (0, 0, 0), (0.1, 0.05, H * 0.5), 0.34, 0.22, 10)
        blobs = []
        nb = 5
        for i in range(nb):
            ang = 2 * PI * i / nb + random.uniform(-0.3, 0.3)
            rr = R * random.uniform(0.38, 0.6)
            cc = (rr * math.cos(ang), rr * math.sin(ang), H * random.uniform(0.6, 0.78))
            tube(tr, (0.1, 0.05, H * 0.45), (cc[0] * 0.8, cc[1] * 0.8, cc[2] - 0.2), 0.18, 0.06, 7)
            blobs.append((cc, R * random.uniform(0.5, 0.64)))
        blobs.append(((0, 0, H * 0.86), R * 0.62))
        for (cc, br) in blobs:
            core.sphere(cc[0], cc[1], cc[2], br * 0.78, 12)
        leaf_cloud(lv, blobs, 4200, 0.42, 0.2)
        out.append([mesh_from(tr, 'Tree_trunk_%d' % vi, 'bark'), mesh_from(core, 'Tree_core_%d' % vi, 'tree_core'),
                    mesh_from(lv, 'Tree_leaves_%d' % vi, 'tree', smooth=False)])
    return out


def bush_meshes():
    out = []
    for vi, flowers in enumerate((False, True)):
        core, lv, fl = MB(), MB(), MB()
        blobs = [((0, 0, 0.55), 0.75), ((0.45, 0.2, 0.45), 0.55), ((-0.4, -0.15, 0.42), 0.55)]
        for (cc, br) in blobs:
            core.sphere(cc[0], cc[1], cc[2], br * 0.8, 10)
        leaf_cloud(lv, blobs, 900, 0.17, 0.08)
        ms = [mesh_from(core, 'Bush_core_%d' % vi, 'tree_core'), mesh_from(lv, 'Bush_leaves_%d' % vi, 'bush', smooth=False)]
        if flowers:
            leaf_cloud(fl, blobs, 260, 0.08, 0.08, (0.95, 1.08))
            ms.append(mesh_from(fl, 'Bush_flowers_%d' % vi, 'flower', smooth=False))
        out.append(ms)
    return out


def grass_clump():
    mb = MB()
    for i in range(9):
        a = 2 * PI * i / 9 + random.uniform(-0.3, 0.3)
        r = random.uniform(0.0, 0.07)
        bx, by = r * math.cos(a), r * math.sin(a)
        h = random.uniform(0.12, 0.3)
        lean = random.uniform(0.04, 0.12)
        da = random.uniform(0, 2 * PI)
        lx, ly = math.cos(da) * lean, math.sin(da) * lean
        px, py = -math.sin(da) * 0.012, math.cos(da) * 0.012
        v = [(bx - px, by - py, 0.0), (bx + px, by + py, 0.0),
             (bx + lx * 0.35 + px * 0.8, by + ly * 0.35 + py * 0.8, h * 0.5),
             (bx + lx * 0.35 - px * 0.8, by + ly * 0.35 - py * 0.8, h * 0.5),
             (bx + lx, by + ly, h)]
        mb.add(v, [(0, 1, 2, 3), (3, 2, 4)])
    return mesh_from(mb, 'Grass_clump', 'grass_blade', smooth=True, uv_height=True)


def _rv_socks(node, dtype):
    idx = {'FLOAT_VECTOR': (0, 1, 0), 'FLOAT': (2, 3, 1)}[dtype]
    try:
        ins = [s for s in node.inputs if s.enabled]
        outs = [s for s in node.outputs if s.enabled]
        if len(ins) >= 2 and outs:
            return ins[0], ins[1], outs[0]
    except Exception:
        pass
    return node.inputs[idx[0]], node.inputs[idx[1]], node.outputs[idx[2]]


def grass_nodegroup(clump_obj, density):
    ng = bpy.data.node_groups.new('GN_Rumput', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces')
    dist.distribute_method = 'RANDOM'
    na = N.new('GeometryNodeInputNamedAttribute')
    na.data_type = 'FLOAT'
    na.inputs['Name'].default_value = 'grass_density'
    isv = N.new('GeometryNodeIsViewport')
    sw = N.new('GeometryNodeSwitch')
    sw.input_type = 'FLOAT'
    sw.inputs['False'].default_value = density
    sw.inputs['True'].default_value = density * 0.06
    mul = N.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    L.new(isv.outputs[0], sw.inputs['Switch'])
    L.new(na.outputs['Attribute'], mul.inputs[0])
    L.new(sw.outputs[0], mul.inputs[1])
    L.new(gi.outputs[0], dist.inputs['Mesh'])
    L.new(mul.outputs[0], dist.inputs['Density'])
    oi = N.new('GeometryNodeObjectInfo')
    oi.inputs['Object'].default_value = clump_obj
    ip = N.new('GeometryNodeInstanceOnPoints')
    rv = N.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
    a, b, o = _rv_socks(rv, 'FLOAT_VECTOR')
    a.default_value = (-0.15, -0.15, 0.0); b.default_value = (0.15, 0.15, 6.283)
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    a2, b2, o2 = _rv_socks(rs, 'FLOAT')
    a2.default_value = 0.65; b2.default_value = 1.35
    L.new(dist.outputs['Points'], ip.inputs['Points'])
    L.new(oi.outputs['Geometry'], ip.inputs['Instance'])
    L.new(o, ip.inputs['Rotation'])
    L.new(o2, ip.inputs['Scale'])
    L.new(ip.outputs['Instances'], go.inputs[0])
    return ng


def grass_excluded(x, y):
    m = 0.35
    rects = [(-1e9, 1e9, 17.5, 28.3),                     # jalan utama + pagar
             (-2.6, 2.6, 7.0, 17.5), (-6.2, 6.2, 7.0, 9.4),  # jalan masuk Darussalam
             (-3.6, 3.6, 28.3, 37.0), (-3.4, 3.4, 62.0, 73.0),
             (-23.0, 23.0, 74.3, 95.0),                    # Istana Darul Aman
             (-30.5, 30.5, -33.5, -18.7), (-10.5, 10.5, -19.5, -2.5), (-6.6, 6.6, -3.0, 7.6),
             (25.5, 36.5, -37.5, -14.5), (-36.5, -25.5, -37.5, -14.5),
             (29.0, 33.0, -15.0, -10.5), (-33.0, -29.0, -15.0, -10.5),
             (-60.5, -43.5, -25.5, -8.5), (-44.0, -35.5, -27.0, -22.0), (-53.8, -50.2, -9.0, -4.6),
             (39.5, 52.5, -25.5, -12.5), (35.5, 40.5, -22.5, -17.5),
             (-12.0, -4.0, -40.0, -32.5)]
    for (a, b, c, d) in rects:
        if a - m <= x <= b + m and c - m <= y <= d + m:
            return True
    r = math.hypot(x, y - 50.0)
    if 8.6 <= r <= 15.9 or r <= 2.6:
        return True
    if math.hypot(x, y - 72.6) <= 5.6:
        return True
    return False


def build_grass(coll, asset_coll, density=7.0):
    x0, x1, y0, y1, st = -95, 95, -37.5, 128, 1.0
    nx, ny = int((x1 - x0) / st) + 1, int((y1 - y0) / st) + 1
    verts = [(x0 + i * st, y0 + j * st, 0.0) for j in range(ny) for i in range(nx)]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new('Lawn_grid')
    me.from_pydata(verts, [], faces)
    att = me.attributes.new('grass_density', 'FLOAT', 'POINT')
    att.data.foreach_set('value', [0.0 if grass_excluded(v[0], v[1]) else 1.0 for v in verts])
    lawn = bpy.data.objects.new('Rumput_GN', me)
    coll.objects.link(lawn)
    clump = bpy.data.objects.new('Aset_Rumput', grass_clump())
    asset_coll.objects.link(clump)
    mod = lawn.modifiers.new('Rumput', 'NODES')
    mod.node_group = grass_nodegroup(clump, density)
    return lawn


def place(meshes, coll, x, y, rot=0.0, s=1.0, name='Palm', z=0.0):
    for me in meshes:
        ob = bpy.data.objects.new(name, me)
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, rot)
        ob.scale = (s, s, s)
        coll.objects.link(ob)


def build_landscape(root):
    C = new_coll('Lanskap', root)
    K = Kit('LS')
    # tanah + tebing + sungai
    K['grass'].box(-1500, -38, -0.3, 1500, 1500, 0.0)
    K['bank'].prism_x(-1500, 1500, [(-38, 0.0), (-38, -0.3), (-42.5, -1.6), (-42.5, -1.3)][::-1])
    K['water'].box(-1500, -1500, -2.0, 1500, -40.5, -0.75)
    # jalan utama timur-barat
    K['asphalt'].box(-1500, 17.5, 0.0, 1500, 26.5, 0.04)
    K['white'].box(-1500, 21.92, 0.04, 1500, 22.08, 0.045)
    K['concrete'].box(-300, 17.25, 0.0, -2.6, 17.5, 0.16)
    K['concrete'].box(2.6, 17.25, 0.0, 300, 17.5, 0.16)
    K['concrete'].box(-300, 26.5, 0.0, -3.6, 26.75, 0.16)
    K['concrete'].box(3.6, 26.5, 0.0, 300, 26.75, 0.16)
    # jalan masuk Istana Darussalam
    K['asphalt'].box(-2.6, 7.4, 0.0, 2.6, 17.5, 0.035)
    K['concrete'].box(-6.0, 7.4, 0.0, 6.0, 9.2, 0.06)
    for sg in (-1, 1):
        K['concrete'].box(sg * 2.6 - 0.12, 9.2, 0.0, sg * 2.6 + 0.12, 17.25, 0.14)
    # bundaran dan jalan masuk Istana Darul Aman
    K['asphalt'].box(-3.6, 26.5, 0.0, 3.6, 36.5, 0.035)
    K['asphalt'].ring(0, 50, 0.0, 0.035, 9.0, 15.5, 64)
    K['asphalt'].box(-3.4, 64.0, 0.0, 3.4, 72.6, 0.035)
    K['mas'].lathe(0, 50, [(2.2, 0.0), (2.2, 0.45), (1.9, 0.45), (1.9, 0.6), (0.01, 0.6)], 32)
    K['water'].cyl(0, 50, 0.45, 0.55, 1.85, 1.85, 32)
    # gapura + pagar
    for sg in (-1, 1):
        x = sg * 5.2
        K['concrete'].box(x - 1.2, 26.4, 0, x + 1.2, 28.4, 0.12)
        K['mas'].box(x - 0.7, 26.7, 0, x + 0.7, 28.1, 3.0)
        K['mas'].box(x - 0.55, 26.85, 3.0, x + 0.55, 27.95, 3.6)
        K['mas'].box(x - 0.4, 27.0, 3.6, x + 0.4, 27.8, 4.0)
        for z in (2.2, 2.45):
            K['shadow'].box(x - 0.72, 26.68, z, x + 0.72, 28.12, z + 0.08)
        a, b = sorted((sg * 5.9, sg * 90.0))
        K['mas'].box(a, 27.15, 0, b, 27.65, 0.55)
        K['white'].box(a, 27.25, 1.15, b, 27.55, 1.25)
        n = int((b - a) / 0.35)
        for i in range(n + 1):
            xx = a + (b - a) * i / n
            K['white'].box(xx - 0.05, 27.35, 0.55, xx + 0.05, 27.45, 1.15)
        for i in range(0, int((b - a) / 6) + 1):
            xx = a + 6 * i
            K['mas'].box(xx - 0.3, 27.1, 0, xx + 0.3, 27.7, 1.4)
    # lampu taman
    lamps = [(0, 50)]
    for (x, y) in lamps:
        h = 4.5 if (x, y) != (0, 50) else 5.5
        z0 = 0.6 if (x, y) == (0, 50) else 0.0
        K['lamp_post'].cyl(x, y, z0, z0 + h, 0.09, 0.06, 8)
        K['lamp_post'].box(x - 0.7, y - 0.04, z0 + h - 0.1, x + 0.7, y + 0.04, z0 + h)
        for dx in (-0.65, 0.65):
            K['lamp_glass'].sphere(x + dx, y, z0 + h + 0.2, 0.22, 10)
    K.emit(C, None, smooth=('lamp_glass',))

    # vegetasi (instans berbagi mesh)
    V = new_coll('Vegetasi', root)
    palms = palm_meshes()
    trees = tree_meshes()
    bushes = bush_meshes()
    A = new_coll('Aset', root)
    A.hide_render = True
    A.hide_viewport = True
    build_grass(V, A, 12.0)
    bpts = []
    for sg in (-1, 1):
        for k in range(6):
            bpts.append((sg * (9.6 + 2.25 * k), 73.2, 0.85))
        for y in (64.5, 67.0, 69.5):
            bpts.append((sg * 4.4, y, 0.8))
        for y in (10.2, 12.4, 14.6, 16.8):
            bpts.append((sg * 3.9, y, 0.75))
    for k in range(8):
        a = 2 * PI * k / 8
        bpts.append((3.4 * math.cos(a), 50 + 3.4 * math.sin(a), 0.7))
    for (x, y, sc) in bpts:
        place(bushes[random.randrange(2)], V, x, y, random.uniform(0, 2 * PI), sc * random.uniform(0.9, 1.1), 'Bush')
    pts = []
    for x in range(-84, 85, 14):
        if abs(x) > 8:
            if abs(x) > 15:
                pts.append((x + random.uniform(-1, 1), 14.5))
            pts.append((x + random.uniform(-1, 1), 30.5))
    for a in range(0, 360, 30):
        if a in (60, 90, 120, 270):
            continue
        r = 19.5
        pts.append((r * math.cos(math.radians(a)), 50 + r * math.sin(math.radians(a))))
    for y in (40, 46):
        pts += [(-26, y), (26, y)]
    for x in (-35, -27, 27, 35):
        pts += [(x, 74), (x, 98)]
    for x in (-40, 40):
        pts.append((x, 4.0))
    for (x, y) in ((-60, 5), (-66, -20), (66, -25), (72, 2), (-70, -32), (68, -34)):
        pts.append((x, y))
    for (x, y) in pts:
        place(palms[random.randrange(3)], V, x, y, random.uniform(0, 2 * PI), random.uniform(0.9, 1.1))
    tpts = []
    for i in range(46):
        ang = random.uniform(0, 2 * PI)
        r = random.uniform(95, 170)
        x, y = r * math.cos(ang), 30 + r * math.sin(ang)
        if y > -30 and not (12 < y < 32):
            tpts.append((x, y))
    for (x, y) in ((-40, 110), (40, 112), (-55, 60), (58, 62), (-90, 40), (92, 44), (-45, 45), (48, 40),
                   (-70, 72), (75, 80), (-52, 100), (52, 104), (0, 126), (-24, 120), (26, 122), (-80, -8), (82, -14),
                   (-62, 30), (64, 34), (-38, 64), (40, 66)):
        tpts.append((x, y))
    for (x, y) in tpts:
        place(trees[random.randrange(3)], V, x, y, random.uniform(0, 2 * PI), random.uniform(0.9, 1.3), 'Tree')


# ------------------------------------------------------------------ kamera, cahaya, label
def look_at(ob, target):
    from mathutils import Vector
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def add_camera(name, loc, target, lens, coll):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.clip_end = 2000
    ob = bpy.data.objects.new(name, cam)
    ob.location = loc
    coll.objects.link(ob)
    look_at(ob, target)
    return ob


def setup_world_and_render(root):
    sc = bpy.context.scene
    W = new_coll('Kamera_Cahaya', root)
    sun = bpy.data.lights.new('Matahari', 'SUN')
    sun.energy = 3.2
    sun.angle = math.radians(1.2)
    sun.color = (1.0, 0.96, 0.9)
    so = bpy.data.objects.new('Matahari', sun)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    W.objects.link(so)

    world = sc.world or bpy.data.worlds.new('Langit')
    sc.world = world
    nt = ntree(world)
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputWorld')
    bg = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    ramp = N.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position = 0.0
    el[0].color = col('#dfe9ef')     # cakrawala pucat
    el[1].position = 0.55
    el[1].color = col('#4f8fd6')     # zenit biru
    e2 = el.new(0.12)
    e2.color = col('#a9cdee')
    L.new(tc.outputs['Generated'], sep.inputs[0])
    L.new(sep.outputs['Z'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    L.new(bg.outputs['Background'], out.inputs['Surface'])

    cams = {}
    cams['Cam_Overview'] = add_camera('Cam_Overview', (92, -92, 62), (0, 22, 4), 32, W)
    cams['Cam_DarulAman'] = add_camera('Cam_DarulAman', (-7, 31, 4.4), (1.5, 79, 9.5), 28, W)
    cams['Cam_Darussalam'] = add_camera('Cam_Darussalam', (21, 11.5, 4.8), (-5, -12, 7.2), 24, W)
    cams['Cam_Sungai'] = add_camera('Cam_Sungai', (42, -86, 3.0), (2, -26, 6.0), 35, W)
    cams['Cam_Walkthrough'] = add_walkthrough(W)
    sc.camera = cams['Cam_Overview']

    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    sc.render.resolution_percentage = 100
    try:
        sc.eevee.taa_render_samples = 64
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        sc.view_settings.view_transform = 'AgX'
        looks = [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items]
        for lk in ('AgX - Punchy', 'AgX - Medium High Contrast'):
            if lk in looks:
                sc.view_settings.look = lk
                break
        sc.view_settings.exposure = -0.35
    except Exception:
        pass
    return cams


WALK_KEYS = [
    # (detik, posisi kamera, titik pandang)
    (0.0, (-85, -125, 48), (0, -28, 4)),
    (6.0, (-30, -78, 12), (0, -30, 6)),
    (12.0, (22, -60, 4.5), (-4, -28, 5)),
    (18.0, (56, -16, 13), (4, -12, 6)),
    (21.5, (24, 6, 5.5), (0, -6, 6)),
    (25.0, (3.5, 17.5, 1.9), (0, 0, 6)),
    (30.0, (1.0, 11.6, 1.75), (0, 2, 5.2)),
    (32.5, (0.6, 12.4, 2.6), (12, 13, 3)),
    (35.0, (0, 14.0, 2.2), (0, 40, 2.5)),
    (40.0, (0, 31, 1.8), (0, 55, 3)),
    (46.0, (-12.5, 51, 1.9), (0, 74, 6)),
    (52.0, (-9, 59.5, 1.8), (0, 74, 6.5)),
    (57.0, (10.5, 62.5, 2.2), (0, 74, 6)),
    (61.0, (20, 70, 9), (0, 80, 8.5)),
    (65.0, (38, 58, 19), (0, 82, 9)),
    (73.0, (85, -45, 62), (0, 22, 4)),
]


def _fcurves(ob):
    ad = ob.animation_data
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return list(cb.fcurves)
    except Exception:
        return list(ad.action.fcurves)


def add_walkthrough(coll, fps=24):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('Cam_Walkthrough')
    cam.lens = 24
    cam.clip_end = 3000
    ob = bpy.data.objects.new('Cam_Walkthrough', cam)
    coll.objects.link(ob)
    tgt = bpy.data.objects.new('Walkthrough_Target', None)
    tgt.empty_display_size = 1.0
    coll.objects.link(tgt)
    con = ob.constraints.new('TRACK_TO')
    con.target = tgt
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    last = 1
    for sec, loc, look in WALK_KEYS:
        f = int(round(sec * fps)) + 1
        ob.location = loc
        ob.keyframe_insert('location', frame=f)
        tgt.location = look
        tgt.keyframe_insert('location', frame=f)
        last = f
    for o in (ob, tgt):
        for fc in _fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = 'AUTO'
                kp.handle_right_type = 'AUTO'
            fc.update()
    sc.render.fps = fps
    sc.frame_start = 1
    sc.frame_end = last + fps // 2
    return ob


def set_video_output(path):
    sc = bpy.context.scene
    r = sc.render
    try:
        r.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    try:
        r.ffmpeg.constant_rate_factor = 'HIGH'
        r.ffmpeg.ffmpeg_preset = 'GOOD'
    except Exception:
        pass
    r.ffmpeg.audio_codec = 'NONE'
    r.filepath = path
    r.use_file_extension = True


def set_still_output():
    sc = bpy.context.scene
    try:
        sc.render.image_settings.media_type = 'IMAGE'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'PNG'



def add_labels(root):
    Lc = new_coll('Label', root)
    for (txt, loc) in (('ISTANA DARUSSALAM', (-14, -2, 22)), ('ISTANA DARUL AMAN', (-14, 82, 24))):
        cu = bpy.data.curves.new(txt, 'FONT')
        cu.body = txt
        cu.size = 3.0
        cu.align_x = 'LEFT'
        ob = bpy.data.objects.new('Label_' + txt.replace(' ', '_'), cu)
        ob.location = loc
        ob.rotation_euler = (math.radians(90), 0, 0)
        ob.hide_render = True
        Lc.objects.link(ob)


# ------------------------------------------------------------------ main
def build_all():
    reset_scene()
    build_materials()
    root = new_coll('Istana_Langkat')
    build_darussalam(root)
    build_darul_aman(root)
    build_landscape(root)
    cams = setup_world_and_render(root)
    add_labels(root)
    return {'objects': len(bpy.data.objects), 'meshes': len(bpy.data.meshes),
            'verts': sum(len(m.vertices) for m in bpy.data.meshes)}

if __name__ != 'istana_lib':
    result = build_all()
