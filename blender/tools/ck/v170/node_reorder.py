# Put a glTF's nodes in the same order as a reference glTF (matched by name), remapping every node index: nodes[].children,
# scenes[].nodes, skins[].joints / skeleton, animations[].channels[].target.node.  JSON only; the .bin is untouched (same uri).
# v1.70: the export of the fan review copy lists the 102 WFX_BOOT_* wing-flex nodes in another order than exp164 / the deployed LOD00
# (same nodes, same data); this restores the deployed order so LOD00 and LOD01-06 keep one node order.
#   python node_reorder.py <reference.gltf> <in.gltf> <out.gltf>
import json, sys
ref, src, dst = sys.argv[1:4]
R = json.load(open(ref, encoding='utf-8')); J = json.load(open(src, encoding='utf-8'))
rn = [n.get('name') for n in R['nodes']]; sn = [n.get('name') for n in J['nodes']]
assert len(set(rn)) == len(rn) and len(set(sn)) == len(sn), 'node names not unique'
assert sorted(rn) == sorted(sn), 'different node sets'
pos = {n: i for i, n in enumerate(rn)}; mp = [pos[n] for n in sn]          # old index -> new index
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
# children order inside each node as in the reference (by name)
for i, n in enumerate(J['nodes']):
    if 'children' in n and 'children' in R['nodes'][i] and sorted(n['children']) == sorted(R['nodes'][i]['children']): n['children'] = list(R['nodes'][i]['children'])
for i, s in enumerate(J.get('scenes', [])):
    if sorted(s['nodes']) == sorted(R['scenes'][i]['nodes']): s['nodes'] = list(R['scenes'][i]['nodes'])
moved = sum(1 for i, k in enumerate(mp) if i != k)
json.dump(J, open(dst, 'w', encoding='utf-8'), separators=(',', ':'))
print('NODE_REORDER_DONE moved', moved)
