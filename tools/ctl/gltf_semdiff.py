# Semantic glTF diff (CONTROLS candidate): node / mesh / material / animation content compared by NAME, independent of the order the
# exporter writes things in (a re-saved .blend can change the raw order).  Per node: TRS, mesh = list of primitives (material name +
# md5 of every attribute / index accessor's bytes), children names, extensions / extras.  Materials: JSON with texture indices replaced by
# the image URIs.  Animations: per channel (target node name, path) the md5 of input / output bytes.
#   python gltf_semdiff.py <a.gltf> <b.gltf> <out.json>
import json, sys, os, hashlib, struct
def load(p):
    g = json.load(open(p, encoding='utf-8')); d = os.path.dirname(p); bins = {}
    for i, b in enumerate(g.get('buffers', [])): bins[i] = open(os.path.join(d, b['uri']), 'rb').read()
    return g, bins
CS = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc_bytes(g, bins, ai):
    a = g['accessors'][ai]
    if 'bufferView' not in a: return b'none%d' % a['count']
    bv = g['bufferViews'][a['bufferView']]; es = CS[a['componentType']] * NC[a['type']]; st = bv.get('byteStride', es)
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); buf = bins[bv['buffer']]
    if st == es: raw = buf[o:o + es * a['count']]
    else: raw = b''.join(buf[o + k * st:o + k * st + es] for k in range(a['count']))
    return ('%s|%d|%s|' % (a['type'], a['componentType'], a.get('normalized', False))).encode() + raw
def h(b): return hashlib.md5(b).hexdigest()[:12]
def sem(p):
    g, bins = load(p); NN = [n.get('name', '#%d' % i) for i, n in enumerate(g['nodes'])]; MN = [m.get('name', '#%d' % i) for i, m in enumerate(g.get('materials', []))]
    IM = [im.get('uri', im.get('name', '')) for im in g.get('images', [])]; TX = [IM[t['source']] if 'source' in t else json.dumps(t, sort_keys=True) for t in g.get('textures', [])]
    def fix(o):
        if isinstance(o, dict): return {k: (TX[v] if k == 'index' and isinstance(v, int) else fix(v)) for k, v in o.items()}
        if isinstance(o, list): return [fix(x) for x in o]
        return o
    nodes = {}
    for i, n in enumerate(g['nodes']):
        e = {k: n[k] for k in ('translation', 'rotation', 'scale', 'matrix') if k in n}
        e['children'] = sorted(NN[c] for c in n.get('children', []))
        for k in ('extensions', 'extras'):
            if k in n: e[k] = n[k]
        if 'mesh' in n:
            m = g['meshes'][n['mesh']]; pr = []
            for q in m['primitives']:
                pr.append([MN[q['material']] if 'material' in q else None, q.get('mode', 4)] + sorted('%s:%s' % (k, h(acc_bytes(g, bins, v))) for k, v in q['attributes'].items())
                          + (['IDX:' + h(acc_bytes(g, bins, q['indices']))] if 'indices' in q else []))
            e['mesh'] = {'name': m.get('name'), 'prims': pr}
        nm = NN[i]
        while nm in nodes: nm += '+'
        nodes[nm] = e
    mats = {MN[i]: json.dumps(fix(m), sort_keys=True) for i, m in enumerate(g.get('materials', []))}
    anims = {}
    for a in g.get('animations', []):
        ch = []
        for c in a['channels']:
            s = a['samplers'][c['sampler']]
            ch.append('%s/%s/%s/%s/%s' % (NN[c['target']['node']] if 'node' in c['target'] else '-', c['target']['path'], s.get('interpolation', 'LINEAR'),
                                         h(acc_bytes(g, bins, s['input'])), h(acc_bytes(g, bins, s['output']))))
        anims[a.get('name', '?')] = sorted(ch)
    scenes = [sorted(NN[r] for r in s.get('nodes', [])) for s in g.get('scenes', [])]
    top = {k: g[k] for k in ('asset', 'extensionsUsed', 'extensionsRequired') if k in g}
    return {'nodes': nodes, 'mats': mats, 'anims': anims, 'scenes': scenes, 'top': top, 'images': sorted(IM)}
A = sem(sys.argv[1]); B = sem(sys.argv[2]); R = {'a': sys.argv[1], 'b': sys.argv[2]}
for k in ('nodes', 'mats', 'anims'):
    ka, kb = set(A[k]), set(B[k])
    R[k] = {'only_a': sorted(ka - kb), 'only_b': sorted(kb - ka), 'changed': sorted(x for x in ka & kb if A[k][x] != B[k][x]), 'n_a': len(ka), 'n_b': len(kb)}
# what changed inside the changed nodes (mesh only / TRS / children / extras)
det = {}
for x in R['nodes']['changed']:
    det[x] = sorted(f for f in set(A['nodes'][x]) | set(B['nodes'][x]) if A['nodes'][x].get(f) != B['nodes'][x].get(f))
R['node_fields'] = det
R['scenes_same'] = A['scenes'] == B['scenes']; R['top_same'] = A['top'] == B['top']
R['images'] = {'only_a': sorted(set(A['images']) - set(B['images'])), 'only_b': sorted(set(B['images']) - set(A['images']))}
R['identical'] = all(not (R[k]['only_a'] or R[k]['only_b'] or R[k]['changed']) for k in ('nodes', 'mats', 'anims')) and R['scenes_same'] and R['top_same'] and not (R['images']['only_a'] or R['images']['only_b'])
json.dump(R, open(sys.argv[3], 'w'), indent=1)
print('SEMDIFF identical' if R['identical'] else 'SEMDIFF differs', {k: (len(R[k]['only_a']), len(R[k]['only_b']), len(R[k]['changed'])) for k in ('nodes', 'mats', 'anims')})
