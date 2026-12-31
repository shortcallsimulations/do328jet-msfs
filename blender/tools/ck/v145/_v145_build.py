# DO328JET v1.45 (2026-10-28) floor pass: D-CIRJ cockpit + entrance panos triangulated (rays meet within 1-4 mm): walkway WL 1.71
# (was 1.76), step up to the raised cockpit floor at STA 4.303 (was 4.12) with two stowage doors + crash axe / extinguisher / smoke hood
# placards, metal nosing, threshold strip flush, cockpit door bottom extended 3 cm.  the author: "Go ahead and build the floor fix".
#   blender -b <main copy> --factory-startup --python _v145_build.py -- <payload.json> <out.blend> <report.json>
# vops: world-space rules on base-mesh vertices (all targets have no modifiers on the edited data except CAB_PartitionFwd's boolean,
# whose cutter reaches WL 1.697 below the new 1.71 bottom); new: triangle meshes, flat shaded, existing materials only.
import bpy, bmesh, sys, json, traceback
from mathutils import Vector, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': [], 'warn': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def guard(fn, *a):
    try: fn(*a)
    except Exception: R['errors'].append('%s%s: %s' % (fn.__name__, a[:1], traceback.format_exc()[-900:]))
def sel(w, rule):
    if rule == 'all': return True
    for r in rule.split('&'):
        k, op, val = r[0], r[1], float(r[2:]); x = w['xyz'.index(k)]
        if (op == '<' and not x < val) or (op == '>' and not x > val): return False
    return True
def vop(n, rule, act):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); return
    me = o.data
    if me.users != 1 or me.shape_keys: R['errors'].append('shared mesh / shape keys ' + n); return
    M = o.matrix_world.copy(); Mi = M.inverted(); kind, val = act; cnt = 0
    for v in me.vertices:
        w = M @ v.co
        if not sel(w, rule): continue
        if kind == 'dz': w.z += val
        elif kind == 'setz': w.z = val
        elif kind == 'dy': w.y += val
        elif kind == 'sety': w.y = val
        elif kind == 'remapy':
            a0, a1, b0, b1 = val
            if w.y <= a1 + 1e-4: w.y = b0 + (w.y - a0) * (b1 - b0) / (a1 - a0)
            else: continue
        else: R['errors'].append('op ' + kind); return
        v.co = Mi @ w; cnt += 1
    me.update(); o['detail_v145'] = TAG + 'floor geometry moved (see build report)'
    R.setdefault('vops', []).append([n, rule, kind, val, cnt])
for n, rule, act in P['vops']: guard(vop, n, rule, act)
def new_obj(j):
    nm = j['name']
    if D.objects.get(nm) is not None: R['errors'].append('exists ' + nm); return
    for mn in j['mats']:
        if D.materials.get(mn) is None: R['errors'].append('material ' + mn); return
    me = D.meshes.new(nm); bm = bmesh.new(); vs = {}
    def V(p):
        k = tuple(round(c / j['weld']) for c in p)
        if k not in vs: vs[k] = bm.verts.new(Vector(p))
        return vs[k]
    nf = bad = 0
    for t, k in zip(j['tris'], j['fmat']):
        vv = [V(p) for p in t]
        if len(set(vv)) < 3: bad += 1; continue
        try: f = bm.faces.new(vv); f.material_index = k; f.smooth = j['smooth']; nf += 1
        except ValueError: bad += 1
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for mn in j['mats']: me.materials.append(D.materials.get(mn))
    ob = D.objects.new(nm, me); D.collections[j['coll']].objects.link(ob); ob['detail_v145'] = TAG + j['note']
    R.setdefault('new', {})[nm] = {'faces': nf, 'bad': bad, 'verts': len(me.vertices), 'coll': j['coll']}
    if bad: R['warn'].append('%s: %d faces not created' % (nm, bad))
for j in P['new']: guard(new_obj, j)
R['objects'] = len(D.objects)
bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
if not R['errors']: bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
R['ok'] = not R['errors']
json.dump(R, open(REP, 'w'), indent=1); print('V145_DONE', R['ok'], R['errors'][:5])
