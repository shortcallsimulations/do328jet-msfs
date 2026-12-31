# DO328JET v1.70 export check (live Blender, read only): what changed between two exterior glTFs, mesh by mesh.
#   g = {'PAIRS': [(old_gltf, new_gltf, tag), ...], 'OUT': json}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
# Per pair: node names / tree, skins, materials, images, textures, animations (channels + sampler data), and for every mesh each
# primitive's material, attribute arrays and indices.  Lists the meshes that differ (with the node names that use them) and, for those,
# vertex / index counts and the TEXCOORD_0 range.  Expected for v1.70: only the ENG_Fan_L / _R meshes, UVs only.
import json, os, hashlib, numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
class G:
    def __init__(self, p):
        self.j = json.load(open(p, encoding='utf-8')); self.bin = open(os.path.join(os.path.dirname(p), self.j['buffers'][0]['uri']), 'rb').read()
        self.uri = self.j['buffers'][0]['uri']
    def acc(self, ai):
        a = self.j['accessors'][ai]; bv = self.j['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
        isz = dt.itemsize * n; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or isz
        buf = np.frombuffer(self.bin, np.uint8, count=st * (a['count'] - 1) + isz, offset=off)
        if st == isz: return buf.view(dt).reshape(a['count'], n)
        return np.lib.stride_tricks.as_strided(buf, (a['count'], isz), (st, 1)).copy().view(dt).reshape(a['count'], n)
def strip(x):
    return json.dumps(x, sort_keys=True)
def compare(po, pn):
    A, B = G(po), G(pn); R = {'old': po, 'new': pn, 'uri_new': B.uri}
    ja, jb = A.j, B.j
    R['nodes_same_names'] = [n.get('name') for n in ja['nodes']] == [n.get('name') for n in jb['nodes']]
    R['node_tree_same'] = [strip({k: v for k, v in n.items() if k != 'mesh'}) for n in ja['nodes']] == [strip({k: v for k, v in n.items() if k != 'mesh'}) for n in jb['nodes']]
    R['node_mesh_idx_same'] = [n.get('mesh') for n in ja['nodes']] == [n.get('mesh') for n in jb['nodes']]
    for k in ('materials', 'images', 'textures', 'samplers', 'extensionsUsed', 'scenes'):
        R[k + '_same'] = strip(ja.get(k)) == strip(jb.get(k))
    R['skins_same'] = len(ja.get('skins', [])) == len(jb.get('skins', [])) and all(
        sa.get('joints') == sb.get('joints') and (('inverseBindMatrices' not in sa) or np.array_equal(A.acc(sa['inverseBindMatrices']), B.acc(sb['inverseBindMatrices'])))
        for sa, sb in zip(ja.get('skins', []), jb.get('skins', [])))
    an_ok = len(ja.get('animations', [])) == len(jb.get('animations', []))
    if an_ok:
        for xa, xb in zip(ja['animations'], jb['animations']):
            if xa.get('name') != xb.get('name') or strip(xa['channels']) != strip(xb['channels']): an_ok = False; break
            for sa, sb in zip(xa['samplers'], xb['samplers']):
                if sa.get('interpolation') != sb.get('interpolation') or not np.array_equal(A.acc(sa['input']), B.acc(sb['input'])) or not np.array_equal(A.acc(sa['output']), B.acc(sb['output'])):
                    an_ok = False; break
            if not an_ok: break
    R['animations_same'] = an_ok
    users = {}
    for n in jb['nodes']:
        if 'mesh' in n: users.setdefault(n['mesh'], []).append(n.get('name'))
    diff = []
    R['meshes_count'] = (len(ja['meshes']), len(jb['meshes']))
    for mi_, (ma, mb) in enumerate(zip(ja['meshes'], jb['meshes'])):
        d = []
        if ma.get('name') != mb.get('name') or len(ma['primitives']) != len(mb['primitives']): d.append('structure')
        else:
            for pi, (pa, pb) in enumerate(zip(ma['primitives'], mb['primitives'])):
                if pa.get('material') != pb.get('material'): d.append('p%d material' % pi)
                if sorted(pa['attributes']) != sorted(pb['attributes']): d.append('p%d attr keys' % pi); continue
                for k in pa['attributes']:
                    x, y = A.acc(pa['attributes'][k]), B.acc(pb['attributes'][k])
                    if x.shape != y.shape or not np.array_equal(x, y): d.append('p%d %s' % (pi, k))
                if ('indices' in pa) != ('indices' in pb) or ('indices' in pa and not np.array_equal(A.acc(pa['indices']).ravel().astype(np.int64), B.acc(pb['indices']).ravel().astype(np.int64))):
                    d.append('p%d indices' % pi)
        if d:
            e = {'mesh': mb.get('name'), 'nodes': users.get(mi_, []), 'diffs': d[:12], 'n_diffs': len(d), 'prims': []}
            for pa, pb in zip(ma['primitives'], mb['primitives']):
                q = {'mat': jb['materials'][pb['material']]['name'] if 'material' in pb else None,
                     'verts': (ja['accessors'][pa['attributes']['POSITION']]['count'], jb['accessors'][pb['attributes']['POSITION']]['count']),
                     'idx': (ja['accessors'][pa['indices']]['count'] if 'indices' in pa else None, jb['accessors'][pb['indices']]['count'] if 'indices' in pb else None)}
                if 'TEXCOORD_0' in pb['attributes']:
                    t = B.acc(pb['attributes']['TEXCOORD_0']); q['uv_new_min'] = [round(float(v), 4) for v in t.min(0)]; q['uv_new_max'] = [round(float(v), 4) for v in t.max(0)]
                # same 3D point set?
                pa_ = np.unique(np.round(A.acc(pa['attributes']['POSITION']), 5), axis=0); pb_ = np.unique(np.round(B.acc(pb['attributes']['POSITION']), 5), axis=0)
                q['same_positions'] = bool(pa_.shape == pb_.shape and np.array_equal(pa_, pb_))
                e['prims'].append(q)
            diff.append(e)
    for k in range(len(ja['meshes']), len(jb['meshes'])): diff.append({'mesh': jb['meshes'][k].get('name'), 'added': True})
    R['mesh_diffs'] = diff
    return R
PAIRS = globals().get('PAIRS'); OUT = globals().get('OUT')
RESULT = {'pairs': [dict(tag=t, **compare(a, b)) for a, b, t in PAIRS]}
if OUT: json.dump(RESULT, open(OUT, 'w'), indent=1)
