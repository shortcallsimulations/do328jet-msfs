# DO328JET v0.95 (tiller r8 + placard, console light pocket r2, side CB r9) - READ-ONLY check of the export
# blender\_export_v095 (main after the ltp r2 + cb r9 swaps + LTX lift) against the deployed models (v0.94): per node what changed, added / removed nodes, animation
# channel changes, and the LTX materials (BLEND, base colour atlas, emissive mask) + the images they reference.
# Run in the live Blender:  g = {}; exec(open(p).read(), g); result = g['RESULT']
import json, os, hashlib
NEW = r"C:\dev\do328jet\blender\_export_v095b"
OLD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
OUT = r"C:\dev\do328jet\blender\tools\ck\v095\_v095_check_result.json"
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
def img(g, ti): return g['images'][g['textures'][ti]['source']].get('uri')
def emissive_mats(g): return sorted(m['name'] for m in g.get('materials', []) if any(v > 0 for v in m.get('emissiveFactor', [0, 0, 0])))
R = {}
for stem in ('DO328JET_Exterior', 'DO328JET_Interior'):
    r = {'new': [os.path.getsize(os.path.join(NEW, stem+e)) for e in ('.gltf', '.bin')], 'md5': [md5(os.path.join(NEW, stem+e)) for e in ('.gltf', '.bin')],
         'old_md5': [md5(os.path.join(OLD, stem+e)) for e in ('.gltf', '.bin')]}
    go, bo = load(OLD, stem); gn, bn = load(NEW, stem); so, sn = sig(go, bo), sig(gn, bn)
    r['added'] = sorted(set(sn)-set(so)); r['removed'] = sorted(set(so)-set(sn)); kinds = {}
    for k in sorted(set(so) & set(sn)):
        if so[k] == sn[k]: continue
        o, n = so[k][0], sn[k][0]; why = []
        for f in ('t', 'r', 's', 'ch'):
            if o.get(f) != n.get(f): why.append(f)
        po, pn = o.get('prims', []), n.get('prims', [])
        if len(po) != len(pn): why.append('nprims %d>%d' % (len(po), len(pn)))
        for a, c in zip(po, pn):
            if a['mat'] != c['mat']: why.append('mat')
            if a['idx'] != c['idx']: why.append('idx')
            ka, kc = set(a['attr']), set(c['attr'])
            if ka != kc: why.append('attrs+' + ','.join(sorted(kc-ka)) + '-' + ','.join(sorted(ka-kc)))
            for at in ka & kc:
                if a['attr'][at] != c['attr'][at]: why.append(at)
        kinds[k] = sorted(set(why))
    r['changed'] = kinds; r['n_changed'] = len(kinds)
    ao, an = anims(go), anims(gn)
    r['anims'] = [len(ao), len(an)]
    r['anims_added'] = sorted(set(an)-set(ao)); r['anims_removed'] = sorted(set(ao)-set(an))
    r['anims_changed'] = sorted(k for k in set(ao) & set(an) if ao[k] != an[k])
    eo, en = emissive_mats(go), emissive_mats(gn)
    r['emissive_mats_added'] = sorted(set(en)-set(eo)); r['emissive_mats_removed'] = sorted(set(eo)-set(en))
    lm = {}
    for i, m in enumerate(gn.get('materials', [])):
        if 'LTX' not in m['name']: continue
        pb = m.get('pbrMetallicRoughness', {}); e = {'alpha': m.get('alphaMode'), 'base': img(gn, pb['baseColorTexture']['index']) if 'baseColorTexture' in pb else None,
              'emis': img(gn, m['emissiveTexture']['index']) if 'emissiveTexture' in m else None, 'ef': m.get('emissiveFactor'), 'ext': sorted(m.get('extensions', {}).keys()),
              'rough': pb.get('roughnessFactor'), 'normal': 'normalTexture' in m}
        e['users'] = sorted({nd['name'] for nd in gn['nodes'] if 'mesh' in nd and any(p.get('material') == i for p in gn['meshes'][nd['mesh']]['primitives'])})
        e['n_users'] = len(e['users']); lm[m['name']] = e
    r['ltx_materials'] = lm
    tm = {}
    for i, m in enumerate(gn.get('materials', [])):
        if not m['name'].endswith(('_TX', '_TX_SS')): continue
        pb = m.get('pbrMetallicRoughness', {})
        tm[m['name']] = {'base': img(gn, pb['baseColorTexture']['index']) if 'baseColorTexture' in pb else None,
                         'mr': img(gn, pb['metallicRoughnessTexture']['index']) if 'metallicRoughnessTexture' in pb else None,
                         'occ': img(gn, m['occlusionTexture']['index']) if 'occlusionTexture' in m else None, 'alpha': m.get('alphaMode'),
                         'n_users': sum(1 for nd in gn['nodes'] if 'mesh' in nd and any(p.get('material') == i for p in gn['meshes'][nd['mesh']]['primitives']))}
    r['tx_materials'] = tm
    r['prims_tx_without_uv'] = sum(1 for me in gn['meshes'] for p in me['primitives'] if 'material' in p and gn['materials'][p['material']]['name'].endswith(('_TX', '_TX_SS')) and 'TEXCOORD_0' not in p['attributes'])
    r['ltx_images'] = sorted({im.get('uri') for im in gn.get('images', []) if 'LTX' in str(im.get('uri'))})
    r['images'] = [len(go.get('images', [])), len(gn.get('images', []))]
    r['materials'] = [len(go.get('materials', [])), len(gn.get('materials', []))]
    R[stem] = r
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
