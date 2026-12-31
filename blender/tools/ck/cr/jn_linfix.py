# DO328JET v0.82 (2026-10-18) - glareshield-end lining fix (review h7, approved by the author: "Happy with both go ahead and deploy").
# v0.81's jn_cut deleted 426 CKPT_Liner faces in front of the closeout / lifted panel wings; from the pilot eyes many of those holes showed the
# white fuselage skin (sim: white shards / staircases, display sliver).  This restores the intact lining from DO328JET_Exterior_pre_cr.blend and
# SINKS every lining face that sits in front of the closeout / panel wing / panel (from 24 photo eyes + a 3x3x3 head box per seat + lean / high
# eyes) onto the fuselage inner wall (GAP 3 mm inside it), with a smooth 5-ring falloff; the panel wings' outboard edges are pulled 9 mm inside
# the wall first.  No faces deleted.  Run on the session (timer job / background); does not save.
import bpy, bmesh, json, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); R = {'iters': []}
_before = {k: set(getattr(bpy.data, k).keys()) for k in ('materials', 'images', 'node_groups', 'textures')}
PRE = r"C:\dev\do328jet_model\DO328JET_Exterior_pre_cr.blend"
GAP = 0.003; REACH = 0.10
TGT = ('CKPT_GSCloseout_L', 'CKPT_GSCloseout_R', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R', 'CKPT_Panel')
with bpy.data.libraries.load(PRE, link=False) as (src, dst):
    dst.meshes = [n for n in src.meshes if n == bpy.data.objects['CKPT_Liner'].data.name]
pre = dst.meshes[0]
o = bpy.data.objects['CKPT_Liner']; cur = o.data
for i, m in enumerate(cur.materials):
    if i < len(pre.materials): pre.materials[i] = m
old = o.data; o.data = pre; old.name = 'CKPT_Liner_v081cut'; pre.name = 'CKPT_Liner'
if old.users == 0: bpy.data.meshes.remove(old)
M = o.matrix_world; Mi = M.inverted()
dg = bpy.context.evaluated_depsgraph_get()
fo = bpy.data.objects['FUS_Fuselage'].evaluated_get(dg); fm = fo.to_mesh(); FM = fo.matrix_world
fus = BVHTree.FromPolygons([FM @ v.co for v in fm.vertices], [list(p.vertices) for p in fm.polygons]); fo.to_mesh_clear()

# h4: lifted panel parts that reach within CLIPW of the fuselage inner wall are pulled radially inward to CLIPW (the sunk lining fits behind)
F = json.load(open(r"C:\dev\do328jet\blender\tools\ck\cr\_ns4b_field.json")); YF = F['Y']; ZCF = F['ZC']
def zc(y):
    if y <= YF[0]: return ZCF[0]
    for k in range(len(YF)-1):
        if YF[k] <= y <= YF[k+1]: t = (y-YF[k])/(YF[k+1]-YF[k]); return ZCF[k]*(1-t)+ZCF[k+1]*t
    return ZCF[-1]
CLIPW = 0.009; R['clip'] = {}
for n in ('CKPT_PanelWing_L', 'CKPT_PanelWing_R'):
    ob = bpy.data.objects.get(n)
    if ob is None: continue
    me = ob.data
    if me.users > 1: ob.data = me = me.copy()
    MW = ob.matrix_world; MWi = MW.inverted(); k = 0; mx = 0.0
    for v in me.vertices:
        P = MW @ v.co
        if not (0.30 <= abs(P.x) and 2.9 <= P.y <= 3.8): continue
        ax = Vector((0.0, P.y, zc(P.y))); d = P - ax; d.y = 0.0
        if d.length < 1e-6: continue
        d.normalize()
        loc, nn, idx, t = fus.ray_cast(P, d, 0.3)
        if idx is None: continue
        if nn.dot(d) < 0: need = CLIPW - t                      # in the cabin, t from the inner wall
        else:
            l2, n2, i2, s2 = fus.ray_cast(P, -d, 0.3)          # inside the wall material: distance back to the inner shell
            if i2 is None: continue
            need = s2 + CLIPW
        if need > 0:
            v.co = MWi @ (P - d*need); k += 1; mx = max(mx, need)
    me.update(); R['clip'][n] = [k, round(mx*1000, 1)]
tv = []; tf = []
for n in TGT:
    ob = bpy.data.objects[n].evaluated_get(dg); me = ob.to_mesh(); MW = ob.matrix_world
    b = len(tv); tv += [MW @ v.co for v in me.vertices]; tf += [[b + i for i in p.vertices] for p in me.polygons]; ob.to_mesh_clear()
tgt = BVHTree.FromPolygons(tv, tf)
eyes = json.load(open(r"C:\dev\do328jet\blender\tools\ck\cr\_jn_eyes.json"))
for sx in (1, -1):
    for x in (0.30, 0.436, 0.55):
        for y in (3.75, 3.94, 4.10):
            for z in (2.98, 3.128, 3.22):
                eyes.append([sx*x, y, z])
eyes += [[0.40, 3.75, 3.10], [-0.40, 3.75, 3.10], [0.40, 3.75, 3.05], [-0.40, 3.75, 3.05], [0.50, 4.05, 3.22], [-0.50, 4.05, 3.22]]
eyes = [Vector(e) for e in eyes]
def inzone(P): return 0.40 <= abs(P.x) <= 1.0 and 2.95 <= P.y <= 3.70 and 2.45 <= P.z <= 3.02
sunk = set()
for it in range(12):
    me = o.data; V = [M @ v.co for v in me.vertices]
    lb = BVHTree.FromPolygons(V, [list(p.vertices) for p in me.polygons])
    add = set()
    for p in me.polygons:
        pts = [V[i] for i in p.vertices]; c = sum(pts, Vector()) / len(pts)
        if not inzone(c): continue
        if all(i in sunk for i in p.vertices): continue
        samples = [c] + [c + 0.9*(q - c) for q in pts] + [c + 0.6*(q - c) for q in pts] + [0.5*(pts[k] + pts[(k+1) % len(pts)])*0.9 + c*0.1 for k in range(len(pts))]
        nrm = (M.to_3x3() @ p.normal).normalized()
        poke = False
        for E in eyes:
            if (E - c).dot(nrm) <= 0: continue                    # face turned away from this eye (culled)
            for S in samples:
                d = S - E; L = d.length; d.normalize()
                loc, n2, idx, dist = lb.ray_cast(E, d, L + 0.01)
                if idx != p.index: continue                        # another lining face in front -> not this one
                l2, n3, i3, d3 = tgt.ray_cast(S + d*0.001, d, REACH)
                if i3 is not None and n3.dot(d) < 0: poke = True; break
            if poke: break
        if poke: add.update(i for i in p.vertices if i not in sunk)
    for i in add:
        P = M @ me.vertices[i].co
        q, n, idx, dd = fus.find_nearest(P)
        if q is None: continue
        din = P - q
        if din.length < 1e-6: continue
        din.normalize(); me.vertices[i].co = Mi @ (q + din*GAP)
    me.update(); sunk |= add; R['iters'].append(len(add))
    if not add: break

# h6: smooth falloff - lining vertices next to the sunk ones follow part of the way (0.72 per ring), so the lining curves smoothly behind the
# closeout / panel wing instead of folding (bright facets)
me = o.data; nb = {}
for e in me.edges:
    a, b = e.vertices; nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
D = {i: 1.0 for i in sunk}
front = set(sunk)
for ring in range(5):
    new = {}
    for i in front:
        for j in nb.get(i, []):
            if j in D: continue
            P = M @ me.vertices[j].co
            if not (0.30 <= abs(P.x) <= 1.15 and 2.85 <= P.y <= 3.85 and 2.30 <= P.z <= 3.10): continue
            vals = [D[k] for k in nb[j] if k in D]
            new[j] = 0.72 * sum(vals) / len(vals)
    D.update(new); front = set(new)
    if not front: break
nfall = 0
for i, w in D.items():
    if i in sunk or w <= 0.02: continue
    P = M @ me.vertices[i].co
    q, n, idx, dd = fus.find_nearest(P)
    if q is None: continue
    din = P - q
    if din.length < 1e-6: continue
    din.normalize(); T = q + din*GAP
    ws = w*w*(3 - 2*w)
    me.vertices[i].co = Mi @ (P + (T - P)*ws); nfall += 1
me.update(); R['falloff'] = nfall
o['jn_fix'] = 'v0.82 lining fix: lining intact, %d verts sunk onto the wall behind the closeout / panel wing' % len(sunk)
R['sunk'] = len(sunk)
R['t'] = round(time.time() - T0, 1)
# drop datablocks the append pulled in that are now unused (the pre_cr lining's own material copies)
R['orphans_removed'] = []
for k in ('materials', 'node_groups', 'images', 'textures'):
    coll = getattr(bpy.data, k)
    for n in sorted(set(coll.keys()) - _before[k]):
        d = coll.get(n)
        if d is not None and d.users == 0: coll.remove(d); R['orphans_removed'].append(k + ':' + n)
result = R
