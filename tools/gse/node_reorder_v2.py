# v1.99G: as tools\ck\v170\node_reorder.py (put a glTF's nodes in the reference glTF's order, matched by name, remapping every node
# index), but the node sets may differ: nodes in both keep the reference order, nodes only in the new export follow in their own order,
# reference-only nodes are simply absent (v1.99G: + gse_gpu_00 / gse_acu_00 / lp_cover_00; bays_02 gone - the exporter re-cut the bays
# group once the LP cover left it).  Children / scene roots in reference order by NAME, new ones after.  JSON only; .bin untouched.
#   python node_reorder_v2.py <reference.gltf> <in.gltf> <out.gltf> [report.json]
import json, sys
ref, src, dst = sys.argv[1:4]
R = json.load(open(ref, encoding='utf-8')); J = json.load(open(src, encoding='utf-8'))
rn = [n.get('name') for n in R['nodes']]; sn = [n.get('name') for n in J['nodes']]
assert len(set(rn)) == len(rn) and len(set(sn)) == len(sn), 'node names not unique'
srs, rrs = set(sn), set(rn)
order = [n for n in rn if n in srs] + [n for n in sn if n not in rrs]
pos = {n: i for i, n in enumerate(order)}; mp = [pos[n] for n in sn]          # old index -> new index
nodes = [None] * len(sn)
for i, n in enumerate(J['nodes']):
    n = dict(n)
    if 'children' in n: n['children'] = [mp[c] for c in n['children']]
    nodes[mp[i]] = n
J['nodes'] = nodes
for s in J.get('scenes', []): s['nodes'] = [mp[c] for c in s.get('nodes', [])]
for sk in J.get('skins', []):
    sk['joints'] = [mp[c] for c in sk['joints']]
    if 'skeleton' in sk: sk['skeleton'] = mp[sk['skeleton']]
for an in J.get('animations', []):
    for ch in an['channels']:
        if 'node' in ch.get('target', {}): ch['target']['node'] = mp[ch['target']['node']]
rpos = {n: i for i, n in enumerate(rn)}
def by_ref(names_ref, idx):          # idx (new indices): reference order by name first, then the rest in their current order
    rank = {nm: k for k, nm in enumerate(names_ref)}
    a = [c for c in idx if J['nodes'][c].get('name') in rank]; b = [c for c in idx if J['nodes'][c].get('name') not in rank]
    return sorted(a, key=lambda c: rank[J['nodes'][c].get('name')]) + b
for n in J['nodes']:
    nm = n.get('name')
    if 'children' in n and nm in rpos and 'children' in R['nodes'][rpos[nm]]:
        n['children'] = by_ref([R['nodes'][c].get('name') for c in R['nodes'][rpos[nm]]['children']], n['children'])
for i, s in enumerate(J.get('scenes', [])):
    if i < len(R.get('scenes', [])): s['nodes'] = by_ref([R['nodes'][c].get('name') for c in R['scenes'][i]['nodes']], s['nodes'])
moved = sum(1 for i, k in enumerate(mp) if i != k)
rep = {'added': [n for n in sn if n not in rrs], 'absent': [n for n in rn if n not in srs], 'moved': moved}
json.dump(J, open(dst, 'w', encoding='utf-8'), separators=(',', ':'))
if len(sys.argv) > 4: json.dump(rep, open(sys.argv[4], 'w'), indent=1)
print('NODE_REORDER_V2_DONE', rep)
