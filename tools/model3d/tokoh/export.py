import numpy as np, io
from glb import GLB
import mh
from PIL import Image

def img_bytes(im, fmt='JPEG', q=88):
    b = io.BytesIO()
    if fmt == 'JPEG': im.convert('RGB').save(b, 'JPEG', quality=q)
    else: im.save(b, 'PNG')
    return b.getvalue(), 'image/jpeg' if fmt == 'JPEG' else 'image/png'

def export(path, J, parts, clips, name='Tokoh', extras=None, bones=None, parent=None):
    """parts: list of dict(prim keys..., mat=dict(name,color,tex(PIL),rough,alpha,double,normal(PIL)))"""
    g = GLB()
    # rangka
    nodes = {}
    order = bones or mh.BONES
    PAR = parent or mh.PARENT
    for b in order: nodes[b] = None
    # buat node dalam urutan sehingga anak terdaftar
    kids = {b: [k for k in order if PAR[k] == b] for b in order}
    def mk(b):
        ch = [mk(k) for k in kids[b]]
        p = PAR[b]
        t = J[b] - (J[p] if p else 0)
        i = g.node(b, t=t, children=ch or None); nodes[b] = i; return i
    hips = mk(order[0])
    ibm = np.array([np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [-J[b][0], -J[b][1], -J[b][2], 1]]).reshape(16) for b in order])
    rigroot = g.node('Rig', children=[hips])
    skin = g.skin('Rig', [nodes[b] for b in order], ibm, skeleton=hips)
    texcache = {}; matcache = {}
    groups = {}
    for p in parts: groups.setdefault(p.get('mesh', name), []).append(p)
    mnodes = []
    for mname, gparts in groups.items():
      prims = []
      for p in gparts:
        m = p['mat']
        tex = None
        if m.get('tex') is not None:
            k = id(m['tex'])
            if k not in texcache:
                data, mime = img_bytes(m['tex'], 'PNG' if m.get('alpha') else 'JPEG')
                texcache[k] = g.image(data, mime)
            tex = texcache[k]
        nt = None
        if m.get('normal') is not None:
            k = id(m['normal'])
            if k not in texcache:
                data, mime = img_bytes(m['normal'], 'JPEG', 92); texcache[k] = g.image(data, mime)
            nt = texcache[k]
        mk_key = (m['name'], id(m.get('tex')), tuple(m.get('color', (1, 1, 1, 1))))
        mi = matcache.get(mk_key)
        if mi is None:
            mi = g.material(m['name'], color=m.get('color', (1, 1, 1, 1)), tex=tex, rough=m.get('rough', 0.8), metal=m.get('metal', 0.0),
                            normal=nt, alpha=m.get('alpha'), double=m.get('double', False), cutoff=m.get('cutoff', 0.5))
            matcache[mk_key] = mi
        uv = p.get('uv')
        if uv is None: uv = np.zeros((len(p['pos']), 2))
        prims.append(dict(pos=p['pos'], nrm=p['nrm'], uv=uv, idx=p['idx'], joints=p['joints'], weights=p['weights'], material=mi, col=p.get('col')))
      mesh = g.skinned_mesh(mname, prims)
      mnodes.append(g.node(mname, mesh=mesh, skin=skin))
    root = g.node(name, children=[rigroot] + mnodes)
    for cname, (tracks, (rt, rv)) in clips.items():
        T = []
        for b in order:
            ts, qs = tracks[b]
            if np.allclose(qs, qs[0], atol=1e-5) and np.allclose(qs[0], [0, 0, 0, 1], atol=1e-5) and cname != 'Rest': continue
            T.append((nodes[b], 'rotation', ts, qs))
        T.append((nodes[order[0]], 'translation', rt, rv + J[order[0]]))
        g.animation(cname, T)
    g.write(path, [root], extras)
