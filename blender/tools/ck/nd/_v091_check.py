# DO328JET v0.91 - READ-ONLY check of the export blender\_export_v091e (main b9b4007a = roof hatch + FUSELAGE UV map + NS5 nose) against
# the deployed models: per node what changed (transform / POSITION data / other attributes / attribute set / materials), added /
# removed nodes, animation channel changes.  Run in the live Blender:  g = {}; exec(open(p).read(), g); result = g['RESULT']
import json, os, hashlib
NEW = r"C:\dev\do328jet\blender\_export_v091e"
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
OUT = r"C:\dev\do328jet\blender\tools\ck\nd\_v091_check_result.json"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def load(d, stem):
    g = json.load(open(os.path.join(d, stem+'.gltf'), encoding='utf-8')); b = open(os.path.join(d, g['buffers'][0]['uri']), 'rb').read(); return g, b
def ah(g, b, ai):
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
    s = bv.get('byteOffset', 0)+a.get('byteOffset', 0); n = bv['byteLength']-a.get('byteOffset', 0)
    return (a['count'], hashlib.md5(b[s:s+n]).hexdigest()[:10])
def sig(g, b):
    out = {}
    for n in g['nodes']:
        s = {'t': [round(x, 5) for x in n.get('translation', [])], 'r': [round(x, 5) for x in n.get('rotation', [])], 's': [round(x, 5) for x in n.get('scale', [])],
             'ch': sorted(g['nodes'][c]['name'] for c in n.get('children', []))}
        if 'mesh' in n:
            s['prims'] = [{'mat': g['materials'][p['material']]['name'] if 'material' in p else None, 'idx': ah(g, b, p['indices']) if 'indices' in p else None,
                           'attr': {k: ah(g, b, v) for k, v in p['attributes'].items()}} for p in g['meshes'][n['mesh']]['primitives']]
        out.setdefault(n['name'], []).append(s)
    return out
def anims(g): return {a['name']: sorted({g['nodes'][c['target']['node']]['name']+'.'+c['target']['path'] for c in a['channels']}) for a in g.get('animations', [])}
R = {}
for stem in ('DO328JET_Exterior', 'DO328JET_Interior'):
    r = {'new': [os.path.getsize(os.path.join(NEW, stem+e)) for e in ('.gltf', '.bin')], 'md5': [md5(os.path.join(NEW, stem+e)) for e in ('.gltf', '.bin')]}
    go, bo = load(OLD, stem); gn, bn = load(NEW, stem); so, sn = sig(go, bo), sig(gn, bn)
    r['added'] = sorted(set(sn)-set(so)); r['removed'] = sorted(set(so)-set(sn)); kinds = {}
    for k in sorted(set(so) & set(sn)):
        if so[k] == sn[k]: continue
        o, n = so[k][0], sn[k][0]; why = []
        for f in ('t', 'r', 's', 'ch'):
            if o.get(f) != n.get(f): why.append(f)
        po, pn = o.get('prims', []), n.get('prims', [])
        if len(po) != len(pn): why.append('nprims')
        for a, c in zip(po, pn):
            if a['mat'] != c['mat']: why.append('mat')
            if a['idx'] != c['idx']: why.append('idx')
            ka, kc = set(a['attr']), set(c['attr'])
            if ka != kc: why.append('attrs+' + ','.join(sorted(kc-ka)) + '-' + ','.join(sorted(ka-kc)))
            for at in ka & kc:
                if a['attr'][at] != c['attr'][at]: why.append(at)
        kinds[k] = sorted(set(why))
    r['changed'] = kinds
    ao, an = anims(go), anims(gn)
    r['anims_added'] = sorted(set(an)-set(ao)); r['anims_removed'] = sorted(set(ao)-set(an))
    r['anims_changed'] = sorted(k for k in set(ao) & set(an) if ao[k] != an[k])
    R[stem] = r
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
