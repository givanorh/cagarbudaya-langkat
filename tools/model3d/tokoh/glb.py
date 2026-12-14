"""Penulis GLB kecil: mesh berkulit (skinned), material, tekstur, rangka tanpa rotasi diam, animasi."""
import json, struct, numpy as np

class GLB:
    def __init__(self, generator='Langkat | Tokoh kawasan (MakeHuman CC0)'):
        self.j = {'asset': {'version': '2.0', 'generator': generator}, 'scenes': [{'nodes': []}], 'scene': 0,
                  'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': [],
                  'textures': [], 'images': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
                  'skins': [], 'animations': []}
        self.bin = bytearray()

    def _view(self, data, target=None):
        while len(self.bin) % 4: self.bin += b'\0'
        off = len(self.bin); self.bin += data
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        self.j['bufferViews'].append(v); return len(self.j['bufferViews']) - 1

    def acc(self, arr, kind, comp=5126, target=None, norm=False, minmax=False):
        arr = np.ascontiguousarray(arr)
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[comp]
        a = arr.astype(dt)
        bv = self._view(a.tobytes(), target)
        n = a.shape[0]
        d = {'bufferView': bv, 'componentType': comp, 'count': int(n), 'type': kind}
        if norm: d['normalized'] = True
        if minmax or kind == 'VEC3' and target == 34962:
            flat = a.reshape(n, -1)
            d['min'] = [float(x) for x in flat.min(0)]; d['max'] = [float(x) for x in flat.max(0)]
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def image(self, data, mime):
        bv = self._view(data)
        self.j['images'].append({'bufferView': bv, 'mimeType': mime})
        self.j['textures'].append({'sampler': 0, 'source': len(self.j['images']) - 1})
        return len(self.j['textures']) - 1

    def material(self, name, color=(1, 1, 1, 1), tex=None, rough=0.8, metal=0.0, normal=None, alpha=None, double=False, cutoff=0.5):
        m = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': list(color), 'metallicFactor': metal, 'roughnessFactor': rough}}
        if tex is not None: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex}
        if normal is not None: m['normalTexture'] = {'index': normal}
        if alpha == 'MASK': m['alphaMode'] = 'MASK'; m['alphaCutoff'] = cutoff
        elif alpha == 'BLEND': m['alphaMode'] = 'BLEND'
        if double: m['doubleSided'] = True
        self.j['materials'].append(m); return len(self.j['materials']) - 1

    def node(self, name, t=None, r=None, s=None, children=None, mesh=None, skin=None):
        n = {'name': name}
        if t is not None: n['translation'] = [float(x) for x in t]
        if r is not None: n['rotation'] = [float(x) for x in r]
        if s is not None: n['scale'] = [float(x) for x in s]
        if children: n['children'] = children
        if mesh is not None: n['mesh'] = mesh
        if skin is not None: n['skin'] = skin
        self.j['nodes'].append(n); return len(self.j['nodes']) - 1

    def skinned_mesh(self, name, prims):
        """prims: list of dict(pos, nrm, uv, idx, joints(n,4), weights(n,4), material)"""
        P = []
        for p in prims:
            attrs = {'POSITION': self.acc(p['pos'], 'VEC3', target=34962), 'NORMAL': self.acc(p['nrm'], 'VEC3', target=34962)}
            if p.get('uv') is not None: attrs['TEXCOORD_0'] = self.acc(p['uv'], 'VEC2', target=34962)
            if p.get('col') is not None: attrs['COLOR_0'] = self.acc(np.clip(p['col'] * 255, 0, 255), 'VEC4', comp=5121, target=34962, norm=True)
            if p.get('joints') is not None:
                attrs['JOINTS_0'] = self.acc(p['joints'], 'VEC4', comp=5121 if p['joints'].max() < 256 else 5123, target=34962)
                attrs['WEIGHTS_0'] = self.acc(p['weights'], 'VEC4', target=34962)
            idx = p['idx'].astype(np.uint32)
            ia = self.acc(idx, 'SCALAR', comp=5123 if idx.max() < 65536 else 5125, target=34963)
            P.append({'attributes': attrs, 'indices': ia, 'material': p['material']})
        self.j['meshes'].append({'name': name, 'primitives': P}); return len(self.j['meshes']) - 1

    def skin(self, name, joints, ibm, skeleton=None):
        s = {'name': name, 'joints': joints, 'inverseBindMatrices': self.acc(ibm.reshape(len(joints), 16), 'MAT4')}
        if skeleton is not None: s['skeleton'] = skeleton
        self.j['skins'].append(s); return len(self.j['skins']) - 1

    def animation(self, name, tracks):
        """tracks: list of (node, path, times, values)"""
        A = {'name': name, 'channels': [], 'samplers': []}
        for node, path, t, v in tracks:
            ti = self.acc(np.asarray(t, np.float32), 'SCALAR', minmax=True)
            vi = self.acc(np.asarray(v, np.float32), 'VEC4' if path == 'rotation' else 'VEC3')
            A['samplers'].append({'input': ti, 'output': vi, 'interpolation': 'LINEAR'})
            A['channels'].append({'sampler': len(A['samplers']) - 1, 'target': {'node': node, 'path': path}})
        self.j['animations'].append(A)

    def write(self, path, roots, extras=None):
        self.j['scenes'][0]['nodes'] = roots
        if extras: self.j['asset']['extras'] = extras
        for k in ['textures', 'images', 'skins', 'animations', 'materials']:
            if not self.j[k]: del self.j[k]
        if 'textures' not in self.j: self.j.pop('samplers', None)
        while len(self.bin) % 4: self.bin += b'\0'
        self.j['buffers'] = [{'byteLength': len(self.bin)}]
        js = json.dumps(self.j, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(self.bin))
        out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin)
        open(path, 'wb').write(out)
