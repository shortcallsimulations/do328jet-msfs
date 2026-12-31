# DO328JET interior LODs: the Interior XML's Visibility / EmissiveFactor code per node -> tools/ck/lod/xml_vis_emis.json (dump_scene.py's
# 3rd argument: nodes with BOTH are lit states, left out of the LODs).  v1.17: + 'lod_skip' = nodes hidden in the default state that a LOD
# (no behaviours) must not show - the seat-layout groups of the non-default layouts.
#   python3 xml_vis_emis.py <DO328JET_Interior.xml> <out.json> [lod_skip node,node,...]
import re, sys, json
src, out = sys.argv[1], sys.argv[2]
xs = open(src, encoding='utf-8').read().replace('\r', '')
V, E = {}, {}
for m in re.finditer(r'<Component ID="[^"]*" Node="([^"]+)">(.*?)\n\t\t</Component>', xs, re.S):
    nd, body = m.group(1), m.group(2)
    v = re.search(r'<Visibility>\s*<Parameter>\s*<Code>(.*?)</Code>', body, re.S)
    e = re.search(r'<EmissiveFactor>\s*<Parameter>\s*<Code>(.*?)</Code>', body, re.S)
    un = lambda s: s.replace('&gt;', '>').replace('&lt;', '<').replace('&amp;', '&')
    if v: V[nd] = un(v.group(1))
    if e: E[nd] = un(e.group(1))
J = {'visibility': V, 'emissive': E}
if len(sys.argv) > 3 and sys.argv[3]: J['lod_skip'] = sys.argv[3].split(',')
json.dump(J, open(out, 'w', newline=''), indent=0)
print('visibility', len(V), 'emissive', len(E), 'both', len(set(V) & set(E)), 'lod_skip', J.get('lod_skip'))
