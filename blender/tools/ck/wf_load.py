# DO328JET window-frame rebuild - REVIEW loader (2026-10-17).  Builds review copies in collection CKREV_WF (cleared first), hidden after
# the build; the model is not changed.  Mesh data comes from the cloud builder (wf_mesh.json: LH parts, RH = mirror in x).
# exec() with optional MESH (path), APPLY (True: new parts linked into INT_Cockpit under their final names, edited copies swapped in
# (old meshes kept as <mesh>_pre_wf with a fake user), replaced parts retired (hide_render, 'wf_retired'); guard CKPT_Liner['wf_applied']).
# Parts: WF1_CKPT_WF<part>_<s> (review_of CKPT_WF<part>_<s>, new) and WF1_<orig> copies with faces removed (review_of <orig>).
import bpy, bmesh, json
from mathutils import Vector
MESH = globals().get('MESH', r"C:\dev\do328jet\blender\tools\ck\wf_mesh.json"); PFX = 'WF1_'; APPLY = globals().get('APPLY', False)
J = json.load(open(MESH))
sc = bpy.context.scene; D = bpy.data
coll = D.collections.get('CKREV_WF') or D.collections.new('CKREV_WF')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
for o in list(coll.objects):
    me = o.data if o.type == 'MESH' else None; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
RV = {'made': [], 'notes': []}
if APPLY and D.objects['CKPT_Liner'].get('wf_applied'): raise RuntimeError('window frame rebuild already applied: %s' % D.objects['CKPT_Liner']['wf_applied'])
def mk(name, V, F, mat, review_of, smooth=True, coll_t='INT_Cockpit'):
    me = D.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    m = D.materials.get(mat)
    if m: me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    ob = D.objects.new(name, me); coll.objects.link(ob); ob['review_of'] = review_of; ob['target_coll'] = coll_t
    RV['made'].append(name); return ob
for part, d in J.get('parts', {}).items():
    for S, sg in (('L', 1.0), ('R', -1.0)):
        V = [(sg * v[0], v[1], v[2]) for v in d['v']]
        F = d['f'] if sg > 0 else [list(reversed(f)) for f in d['f']]
        mk(PFX + 'CKPT_WF%s_%s' % (part, S), V, F, d['mat'], 'CKPT_WF%s_%s' % (part, S), d.get('smooth', True), d.get('coll', 'INT_Cockpit'))
# face removal on copies of existing parts.  rule: {'src', 'frame': name of a frame in J['frames'] (LH; RH mirrored), 'zst', 'p', 'q'}
def local(fr, c, sg):
    E0 = Vector((sg * fr['E0'][0], fr['E0'][1], fr['E0'][2])); a = Vector((sg * fr['a'][0], fr['a'][1], fr['a'][2]))
    pd = Vector((sg * fr['p'][0], fr['p'][1], fr['p'][2])); qd = Vector((sg * fr['q'][0], fr['q'][1], fr['q'][2]))
    d = c - E0; s = d.dot(a); zst = E0.z + s * a.z
    return zst, d.dot(pd), d.dot(qd)
copies = {}
for r in J.get('remove', []):
    srcs = [r['src']] if not r['src'].endswith('_*') else [r['src'][:-1] + 'L', r['src'][:-1] + 'R']
    for src in srcs:
        o = D.objects.get(src)
        if o is None: RV['notes'].append('missing ' + src); continue
        if src not in copies:
            c = o.copy(); c.data = o.data.copy(); c.name = PFX + src; c.data.name = PFX + src; coll.objects.link(c); c['review_of'] = src
            copies[src] = (c, set()); RV['made'].append(c.name)
        c, kill = copies[src]; M = c.matrix_world; fr = J['frames'][r['frame']]
        sides = [1.0, -1.0] if r.get('side', 'B') == 'B' else ([1.0] if r['side'] == 'L' else [-1.0])
        if src.endswith('_L'): sides = [1.0]
        if src.endswith('_R'): sides = [-1.0]
        for p in c.data.polygons:
            cc = M @ p.center
            for sg in sides:
                if sg * cc.x <= 0: continue
                z, pp, qq = local(fr, cc, sg)
                if r['zst'][0] <= z <= r['zst'][1] and r['p'][0] <= pp <= r['p'][1] and r['q'][0] <= qq <= r['q'][1]: kill.add(p.index)
# 'near' rules: remove faces of a copy that lie within DIST of a new part's surface and parallel to it (old surfaces that the new frame
# replaces in place - they would z-fight with it)
from mathutils.bvhtree import BVHTree
for r in J.get('near', []):
    src = r['src']; o = D.objects.get(src)
    if o is None: continue
    if src not in copies:
        c = o.copy(); c.data = o.data.copy(); c.name = PFX + src; c.data.name = PFX + src; coll.objects.link(c); c['review_of'] = src
        copies[src] = (c, set()); RV['made'].append(c.name)
    c, kill = copies[src]; M = c.matrix_world; N3 = M.to_3x3(); n0 = len(kill)
    trees = []
    for part in r['parts']:
        for S in ('L', 'R'):
            po = D.objects.get(PFX + 'CKPT_WF%s_%s' % (part, S))
            if po is None: continue
            Mp = po.matrix_world; trees.append(BVHTree.FromPolygons([Mp @ v.co for v in po.data.vertices], [list(p.vertices) for p in po.data.polygons]))
    for p in c.data.polygons:
        nn = (N3 @ p.normal).normalized(); pts = [M @ p.center] + [M @ c.data.vertices[i].co for i in p.vertices]; good = 0
        for q in pts:
            for t in trees:
                loc, nrm, idx, d = t.find_nearest(q, r['dist'])
                if loc is not None and abs(nrm.dot(nn)) > r['dot']: good += 1; break
        if good >= r.get('frac', 0.5) * len(pts): kill.add(p.index)
    RV['notes'].append('%s: %d faces next to the new frame (near rule)' % (src, len(kill) - n0))
for src, (c, kill) in copies.items():
    bm = bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(kill)], context='FACES'); bm.to_mesh(c.data); bm.free(); c.data.update()
    RV['notes'].append('%s: %d faces removed' % (src, len(kill)))
for n in J.get('hide', []):
    for src in ([n[:-1] + 'L', n[:-1] + 'R'] if n.endswith('_*') else [n]):
        if src in D.objects:
            me = D.meshes.new(PFX + src); ob = D.objects.new(PFX + src, me); coll.objects.link(ob); ob['review_of'] = src; RV['made'].append(ob.name)
if APPLY:
    TAG = 'window frame rebuild v0.80 (wf_load.py, 2026-10-17)'
    for n in list(RV['made']):
        c = D.objects[n]; tgt = c['review_of']; o = D.objects.get(tgt)
        if o is None:                                                      # new part
            for cl in list(c.users_collection): cl.objects.unlink(c)
            D.collections[c.get('target_coll', 'INT_Cockpit')].objects.link(c)
            c.name = tgt; c.data.name = tgt; del c['review_of']; del c['target_coll']; c['detail'] = TAG
            c.hide_render = False; c.hide_viewport = False
        elif len(c.data.polygons) == 0:                                    # replaced part: retired (kept in the file, not exported)
            o.hide_render = True; o.hide_viewport = True; o['wf_retired'] = TAG
            me = c.data; D.objects.remove(c, do_unlink=True); D.meshes.remove(me)
        else:                                                              # edited copy: mesh swap
            old = o.data; keep = old.name; old.name = keep + '_pre_wf'; old.use_fake_user = True
            o.data = c.data; o.data.name = keep; D.objects.remove(c, do_unlink=True)
    if not coll.objects: D.collections.remove(coll)
    D.objects['CKPT_Liner']['wf_applied'] = TAG
    RV['applied'] = True
else:
    for n in RV['made']:
        o = D.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
