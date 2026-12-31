# Tip lights (s3 squawk 12, claude/tiplights_design.md) - A2 step: append four helper nodes LIGHT_TIP_NAV_L / _R, LIGHT_TIP_STROBE_L / _R as
# children of the tip flex bones WFX_L_12 / WFX_R_12 (rest = identity at the model origin, so the translation = the model position; the
# same way the FX_HEAT_ENG helpers sit on WFX_*_03).  Positions = systems.cfg lightdef.0-3 (z, x, y ft from the datum = model origin):
# glTF x = -lateral (left +), y = vertical, z = longitudinal.  JSON only (compact, as a1_append); the same nodes in LOD00 and every LOD so
# the node lists stay identical.   python3 tip_a2.py <in.gltf> <out.gltf>
import json, sys, hashlib
FT = 0.3048
LD = {'NAV': (-3.753, 34.482, 4.268), 'STROBE': (-4.098, 34.544, 4.265)}
src, dst = sys.argv[1], sys.argv[2]
j = json.load(open(src, encoding='utf-8')); N = j['nodes']; idx = {n.get('name'): i for i, n in enumerate(N)}
if any(n.get('name', '').startswith('LIGHT_TIP_') for n in N): raise SystemExit('helpers already present')
for side, sg in (('L', 1), ('R', -1)):
    bone = idx['WFX_%s_12' % side]
    if any(k in N[bone] for k in ('translation', 'rotation', 'scale', 'matrix')): raise SystemExit('bone not identity at rest: ' + side)
    for kind in ('NAV', 'STROBE'):
        z, x, y = LD[kind]
        N.append({'name': 'LIGHT_TIP_%s_%s' % (kind, side), 'translation': [round(sg * x * FT, 4), round(y * FT, 4), round(z * FT, 4)]})
        N[bone].setdefault('children', []).append(len(N) - 1)
out = json.dumps(j, separators=(',', ':')).encode('utf-8')
open(dst, 'wb').write(out); print(dst, hashlib.md5(out).hexdigest()[:8], [(n['name'], n['translation']) for n in N[-4:]])
