# DO328JET v0.91d (roof hatch, cabin side) - READ-ONLY check of the background export blender\_export_v091d against the deployed
# Interior model: node / mesh / animation diff + per-accessor data hashes.  Expected: + node CKPT_HatchLining (+ its mesh), clip
# 'hatch_crew' only on CKPT_HatchLining, data changes only on CKPT_Reveal_RoofHatch / CKPT_Rack_L (and the new lining); nothing else.
# Run in the live Blender (exec, quick, no writes except the result json):  g = {}; exec(open(p).read(), g); result = g['RESULT']
import json, os, hashlib
NEW = r"C:\dev\do328jet\blender\_export_v091d"
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
OUT = r"C:\dev\do328jet\blender\tools\ck\hd\_v091d_check_result.json"
EXPECT_CHANGED = {'CKPT_Reveal_RoofHatch', 'CKPT_Rack_L', 'CKPT_HatchLining'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def load(d, stem):
    g = json.load(open(os.path.join(d, stem + '.gltf'), encoding='utf-8'))
    b = open(os.path.join(d, g['buffers'][0]['uri']), 'rb').read()
    return g, b
def acc_hash(g, b, ai):
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
    s = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = bv['byteLength'] - a.get('byteOffset', 0)
    return (a['count'], a['type'], a['componentType'], hashlib.md5(b[s:s + n]).hexdigest()[:12])
def node_sig(g, b):
    out = {}
    for ni, n in enumerate(g['nodes']):
        sig = {'t': [round(x, 6) for x in n.get('translation', [])], 'r': [round(x, 6) for x in n.get('rotation', [])],
               's': [round(x, 6) for x in n.get('scale', [])], 'children': sorted(g['nodes'][c]['name'] for c in n.get('children', []))}
        if 'mesh' in n:
            m = g['meshes'][n['mesh']]; prims = []
            for p in m['primitives']:
                prims.append({'mat': g['materials'][p['material']]['name'] if 'material' in p else None,
                              'idx': acc_hash(g, b, p['indices']) if 'indices' in p else None,
                              'attr': {k: acc_hash(g, b, v) for k, v in sorted(p['attributes'].items())}})
            sig['prims'] = prims
        out.setdefault(n['name'], []).append(sig)
    return out
def anims(g):
    r = {}
    for a in g.get('animations', []):
        r[a['name']] = sorted({g['nodes'][c['target']['node']]['name'] + '.' + c['target']['path'] for c in a['channels']})
    return r
R = {'files': {}}
for stem in ('DO328JET_Interior', 'DO328JET_Exterior'):
    for ext in ('.gltf', '.bin'):
        p = os.path.join(NEW, stem + ext)
        R['files'][stem + ext] = (os.path.getsize(p), md5(p)) if os.path.exists(p) else None
go, bo = load(OLD, 'DO328JET_Interior'); gn, bn = load(NEW, 'DO328JET_Interior')
so, sn = node_sig(go, bo), node_sig(gn, bn)
R['nodes_old'], R['nodes_new'] = len(go['nodes']), len(gn['nodes'])
R['meshes_old'], R['meshes_new'] = len(go['meshes']), len(gn['meshes'])
R['added'] = sorted(set(sn) - set(so)); R['removed'] = sorted(set(so) - set(sn))
R['changed'] = sorted(k for k in set(so) & set(sn) if so[k] != sn[k])
DET = {}
for k in R['changed']:
    o, n = so[k][0], sn[k][0]
    DET[k] = {f: (o.get(f), n.get(f)) for f in ('t', 'r', 's', 'children') if o.get(f) != n.get(f)}
    if len(so[k]) != len(sn[k]) or so[k][1:] != sn[k][1:]: DET[k]['dupes'] = (len(so[k]), len(sn[k]))
    if o.get('prims') != n.get('prims'):
        DET[k]['prims'] = [(po['attr'].get('POSITION'), pn['attr'].get('POSITION'))
                           for po, pn in zip(o.get('prims', []), n.get('prims', []))][:4] or [(len(o.get('prims', [])), len(n.get('prims', [])))]
R['changed_detail'] = {k: DET[k] for k in R['changed'][:16]}
ao, an = anims(go), anims(gn)
R['anims_added'] = {k: an[k] for k in an if k not in ao}
R['anims_removed'] = sorted(k for k in ao if k not in an)
R['anims_changed'] = {k: (sorted(set(ao[k]) - set(an[k])), sorted(set(an[k]) - set(ao[k]))) for k in ao if k in an and ao[k] != an[k]}
R['hatch_crew'] = an.get('hatch_crew')
# the changed set may contain parents (children lists) - those are listed separately
# the exporter merges static cockpit objects into 'cockpit_NN' nodes: there a change is expected only in primitives of the reveal /
# rack materials (same vertex count, same indices, POSITION only)
ALLOW_MATS = {'MX_M_CkReveal', 'MX_M_CkRack_SS'}
def merged_ok(k):
    o, n = so[k][0], sn[k][0]
    if set(DET[k]) - {'prims'} or len(o.get('prims', [])) != len(n.get('prims', [])): return False
    for po, pn in zip(o['prims'], n['prims']):
        if po == pn: continue
        if pn['mat'] not in ALLOW_MATS or po['mat'] != pn['mat'] or po['idx'] != pn['idx']: return False
        if {a: v for a, v in po['attr'].items() if a not in ('POSITION', 'NORMAL', 'TANGENT')} != \
           {a: v for a, v in pn['attr'].items() if a not in ('POSITION', 'NORMAL', 'TANGENT')}: return False
    return True
R['merged_changes_ok'] = {k: merged_ok(k) for k in R['changed'] if k.startswith('cockpit_')}
unexp = [k for k in R['changed'] if k not in EXPECT_CHANGED and not (set(DET[k]) <= {'children'})
         and not (k.startswith('cockpit_') and merged_ok(k))]
R['unexpected'] = unexp + [k for k in R['added'] if k != 'CKPT_HatchLining'] + R['removed']
R['ok'] = (R['added'] == ['CKPT_HatchLining'] and not R['removed'] and not R['unexpected'] and not R['anims_removed']
           and R['hatch_crew'] is not None and all(x.startswith('CKPT_HatchLining.') for x in R['hatch_crew']))
json.dump(R, open(OUT, 'w'), indent=1, default=str)
RESULT = R
