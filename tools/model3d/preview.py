import sys, math, time
sys.path.insert(0, '/home/claude/web3d')
import bpy, lib
from mathutils import Vector

def frame_and_render(path, az=-35, el=28, res=(1100, 680), dist_k=1.25):
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type in ('MESH', 'FONT')]
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    ctr = (mn + mx) / 2
    rad = (mx - mn).length / 2
    cam = bpy.data.cameras.new('pv'); cam.lens = 35; cam.clip_end = 5000
    co = bpy.data.objects.new('pv', cam); sc.collection.objects.link(co)
    d = rad * 2.0 * dist_k
    a, e = math.radians(az), math.radians(el)
    co.location = ctr + Vector((math.sin(a) * math.cos(e) * d, -math.cos(a) * math.cos(e) * d, math.sin(e) * d))
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = True; sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)

if __name__ == '__main__':
    mod, fn, slug = sys.argv[sys.argv.index('--') + 1:][:3]
    views = sys.argv[sys.argv.index('--') + 4:] if len(sys.argv) > sys.argv.index('--') + 4 else []
    M = __import__(mod)
    t = time.time()
    root = lib.fresh()
    getattr(M, fn)(root)
    nverts = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == 'MESH')
    print('BUILD', slug, round(time.time() - t, 1), 's verts', nverts)
    frame_and_render(f'/tmp/pv_{slug}_a.png', -35, 25)
    frame_and_render(f'/tmp/pv_{slug}_b.png', 150, 35)
