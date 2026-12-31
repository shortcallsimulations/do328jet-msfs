# DO328JET v1.67 walkaround: add the collision envelope (tools/lodx/cloud/add_collision.py, parts in envelope.npz) to an exterior
# glTF - device-side copy of add_collision.add_to (numpy only, runs in Blender's Python).  Every existing accessor is copied unchanged.
#   python inject_env.py <envelope.npz> <in.gltf> <out.gltf>   (or exec with g = {'ARGS': [...]})
import copy, json, os, sys
import numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

class Src:
    def __init__(self, path):
        self.dir = os.path.dirname(path); self.j = json.load(open(path, encoding='utf-8'))
        self.bin = open(os.path.join(self.dir, self.j['buffers'][0]['uri']), 'rb').read()

    def raw(self, ai):
        """accessor -> (numpy array (count, n), accessor dict)"""
        a = self.j['accessors'][ai]; bv = self.j['bufferViews'][a['bufferView']]
        n = NC[a['type']]; dt = np.dtype(CT[a['componentType']]); isz = dt.itemsize * n
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or isz
        buf = np.frombuffer(self.bin, np.uint8, count=st * (a['count'] - 1) + isz, offset=off)
        if st == isz:
            arr = buf.view(dt).reshape(a['count'], n)
        else:
            arr = np.lib.stride_tricks.as_strided(buf, (a['count'], isz), (st, 1)).copy().view(dt).reshape(a['count'], n)
        return arr, a


class Out:
    def __init__(self):
        self.chunks = []; self.size = 0; self.bvs = []; self.accs = []

    def add(self, arr, a_src=None, kind=None, target=None, minmax=False):
        arr = np.ascontiguousarray(arr); pad = (-self.size) % 4
        if pad: self.chunks.append(b'\0' * pad); self.size += pad
        data = arr.tobytes(); bv = {'buffer': 0, 'byteOffset': self.size, 'byteLength': len(data)}
        if target: bv['target'] = target
        self.chunks.append(data); self.size += len(data); self.bvs.append(bv)
        ct = {v: k for k, v in CT.items()}[arr.dtype.type]
        a = {'bufferView': len(self.bvs) - 1, 'componentType': ct, 'count': int(arr.shape[0]),
             'type': kind or (a_src['type'] if a_src else 'SCALAR')}
        if a_src:
            for k in ('normalized', 'min', 'max', 'name'):
                if k in a_src: a[k] = a_src[k]
        if minmax:
            a['min'] = [float(x) for x in arr.min(axis=0)]; a['max'] = [float(x) for x in arr.max(axis=0)]
        self.accs.append(a); return len(self.accs) - 1

    def write(self, j, path):
        b = os.path.splitext(os.path.basename(path))[0] + '.bin'
        j['buffers'] = [{'byteLength': self.size, 'uri': b}]; j['bufferViews'] = self.bvs; j['accessors'] = self.accs
        with open(os.path.join(os.path.dirname(path), b), 'wb') as f:
            for c in self.chunks: f.write(c)
        with open(path, 'w', encoding='utf-8') as f: json.dump(j, f, separators=(',', ':'))

COL_MAT = {'name': 'MX_Collision_Envelope', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 1},
           'extensions': {'ASOBO_material_invisible': {}, 'ASOBO_tags': {'tags': ['Collision']}}}

def add_to(src_gltf, out_gltf, parts):
    S = Src(src_gltf); j = copy.deepcopy(S.j); O = Out()
    # copy every existing accessor (identity order), then append the envelope
    for ai in range(len(S.j['accessors'])):
        arr, a = S.raw(ai); O.add(arr, a)
    for k, a in enumerate(S.j['accessors']):
        tgt = S.j['bufferViews'][a['bufferView']].get('target')
        if tgt: O.bvs[O.accs[k]['bufferView']]['target'] = tgt
    j['materials'].append(copy.deepcopy(COL_MAT)); mi = len(j['materials']) - 1
    for name, (V, F) in parts.items():
        V = V.astype(np.float32); Nn = np.zeros_like(V)
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        for c in range(3): np.add.at(Nn, F[:, c], fn)
        Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
        pa = O.add(V, None, 'VEC3', target=34962, minmax=True); na = O.add(Nn.astype(np.float32), None, 'VEC3', target=34962)
        ia = O.add(F.astype(np.uint16).ravel(), None, 'SCALAR', target=34963)
        j['meshes'].append({'name': 'COLLISION_ENV_' + name, 'primitives': [{'attributes': {'POSITION': pa, 'NORMAL': na}, 'indices': ia, 'material': mi}]})
        j['nodes'].append({'name': 'COLLISION_ENV_' + name, 'mesh': len(j['meshes']) - 1})
        j['scenes'][j.get('scene', 0)]['nodes'].append(len(j['nodes']) - 1)
    for e in ('ASOBO_material_invisible', 'ASOBO_tags'):
        if e not in j.get('extensionsUsed', []): j.setdefault('extensionsUsed', []).append(e)
    O.write(j, out_gltf)

if __name__ == '__main__' or 'ARGS' in globals():
    a = globals().get('ARGS') or sys.argv[1:]
    Z = np.load(a[0]); keys = sorted({k[:-2] for k in Z.files})
    order = ['FUS', 'WING_L', 'WING_R', 'HT', 'FIN', 'NAC_L', 'NAC_R']
    parts = {k: (Z[k + '_V'], Z[k + '_F']) for k in order if k in keys}
    add_to(a[1], a[2], parts)
