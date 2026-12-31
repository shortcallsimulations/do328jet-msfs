# DO328JET - minimal glTF 2.0 reader / writer for the LOD tools (numpy only; no pip packages reachable from the cloud workspace).
# Reads the exporter's .gltf + .bin (one buffer), gives world-space geometry per primitive at the rest pose, and writes new files.
import json, os, struct
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Gltf:
    def __init__(self, path):
        self.path = path; self.dir = os.path.dirname(path)
        self.j = json.load(open(path, encoding='utf-8'))
        b = self.j['buffers'][0]
        self.bin = open(os.path.join(self.dir, b['uri']), 'rb').read()
        self._world = None

    # ---------------------------------------------------------------- accessors
    def acc(self, i):
        a = self.j['accessors'][i]; bv = self.j['bufferViews'][a['bufferView']]
        n = NC[a['type']]; dt = CT[a['componentType']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0); isz = np.dtype(dt).itemsize * n
        if stride and stride != isz:
            raw = np.frombuffer(self.bin, np.uint8, count=stride * (a['count'] - 1) + isz, offset=off)
            out = np.empty((a['count'], n), dt)
            for k in range(a['count']):
                out[k] = np.frombuffer(raw[k * stride:k * stride + isz].tobytes(), dt)
            return out if n > 1 else out[:, 0]
        arr = np.frombuffer(self.bin, dt, count=a['count'] * n, offset=off)
        return arr.reshape(-1, n) if n > 1 else arr

    # ---------------------------------------------------------------- transforms
    @staticmethod
    def trs(n):
        if 'matrix' in n:
            return np.array(n['matrix'], float).reshape(4, 4).T
        t = n.get('translation', [0, 0, 0]); r = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
        x, y, z, w = r
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4); M[:3, :3] = R * np.array(s)[None, :]; M[:3, 3] = t
        return M

    def parents(self):
        p = {}
        for i, n in enumerate(self.j['nodes']):
            for c in n.get('children', []):
                p[c] = i
        return p

    def world(self):
        if self._world is None:
            W = {}
            def rec(i, M):
                W[i] = M @ self.trs(self.j['nodes'][i])
                for c in self.j['nodes'][i].get('children', []):
                    rec(c, W[i])
            for r in self.j['scenes'][self.j.get('scene', 0)]['nodes']:
                rec(r, np.eye(4))
            self._world = W
        return self._world

    # ---------------------------------------------------------------- geometry
    def prims(self, node_filter=None):
        """yield (node index, prim index, material index, P world (n,3), N world (n,3), idx (m,3), uv or None, local P, local N)"""
        W = self.world()
        for ni, n in enumerate(self.j['nodes']):
            if 'mesh' not in n or ni not in W:
                continue
            if node_filter and not node_filter(ni, n):
                continue
            M = W[ni]; R = M[:3, :3]
            if abs(np.linalg.det(R)) < 1e-12:                   # scaled to zero at rest (visibility clip) - not drawn
                continue
            Nm = np.linalg.inv(R).T
            for pi, p in enumerate(self.j['meshes'][n['mesh']]['primitives']):
                if p.get('mode', 4) != 4:
                    continue
                P = self.acc(p['attributes']['POSITION']).astype(np.float64)
                N = self.acc(p['attributes']['NORMAL']).astype(np.float64) if 'NORMAL' in p['attributes'] else np.zeros_like(P)
                uv = self.acc(p['attributes']['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in p['attributes'] else None
                I = self.acc(p['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in p else np.arange(len(P)).reshape(-1, 3)
                Pw = P @ R.T + M[:3, 3]; Nw = N @ Nm.T
                ln = np.linalg.norm(Nw, axis=1, keepdims=True); Nw = Nw / np.maximum(ln, 1e-12)
                yield ni, pi, p.get('material', -1), Pw, Nw, I, uv, P, N


class Writer:
    """accumulates buffer data and writes a .gltf + .bin pair"""
    def __init__(self):
        self.chunks = []; self.size = 0; self.bufferViews = []; self.accessors = []

    def _bv(self, data, target=None):
        pad = (-self.size) % 4
        if pad:
            self.chunks.append(b'\0' * pad); self.size += pad
        bv = {'buffer': 0, 'byteOffset': self.size, 'byteLength': len(data)}
        if target:
            bv['target'] = target
        self.chunks.append(data); self.size += len(data); self.bufferViews.append(bv)
        return len(self.bufferViews) - 1

    def add(self, arr, kind, target=None, minmax=False):
        arr = np.ascontiguousarray(arr)
        ct = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[arr.dtype]
        bv = self._bv(arr.tobytes(), target)
        a = {'bufferView': bv, 'componentType': ct, 'count': int(arr.shape[0]), 'type': kind}
        if minmax:
            a['min'] = [float(x) for x in np.atleast_1d(arr.min(axis=0))]; a['max'] = [float(x) for x in np.atleast_1d(arr.max(axis=0))]
        self.accessors.append(a)
        return len(self.accessors) - 1

    def write(self, j, path):
        binname = os.path.splitext(os.path.basename(path))[0] + '.bin'
        j['buffers'] = [{'byteLength': self.size, 'uri': binname}]
        j['bufferViews'] = self.bufferViews; j['accessors'] = self.accessors
        with open(os.path.join(os.path.dirname(path), binname), 'wb') as f:
            for c in self.chunks:
                f.write(c)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(j, f, separators=(',', ':'))
        return path
