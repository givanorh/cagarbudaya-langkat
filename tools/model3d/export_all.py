import sys, os, json, time, subprocess
sys.path.insert(0, '/home/claude/web3d')
import bpy, lib
from mathutils import Vector
import assets_a as A, assets_b as B, assets_c as CC

OUT = '/home/claude/web3d/out'
ASSETS = {
    'situs-istana-darussalam': lambda r: lib.G['build_darussalam'](r),
    'situs-istana-darul-aman': lambda r: lib.G['build_darul_aman'](r),
    'masjid-azizi': A.build_masjid_azizi,
    'komplek-makam-kesultanan-langkat': A.build_makam,
    'sekolah-jam-iyah-mahmudiyah': A.build_jamiyah,
    'kolam-pemandian-kesultanan': A.build_kolam,
}
ASSETS.update(B.ALL_B)
ASSETS.update(CC.ALL_C)

def bbox():
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for o in bpy.context.scene.objects:
        if o.type in ('MESH', 'FONT'):
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx

only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
man = json.load(open(os.path.join(OUT, 'manifest_raw.json'))) if os.path.exists(os.path.join(OUT, 'manifest_raw.json')) else {}
for slug, fn in ASSETS.items():
    if only and slug not in only:
        continue
    t = time.time()
    root = lib.fresh()
    P = fn(root)
    if P is not None:
        P.location = (0, 0, 0); P.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    mn, mx = bbox()
    raw = os.path.join(OUT, 'raw', slug)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    lib.export_gltf(raw)
    man[slug] = {'min': [round(v, 2) for v in mn], 'max': [round(v, 2) for v in mx],
                 'verts': sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == 'MESH')}
    print('EXPORT', slug, round(time.time() - t, 1), man[slug], flush=True)
json.dump(man, open(os.path.join(OUT, 'manifest_raw.json'), 'w'), indent=1)
