# DO328JET - TRIAL (not in the pipeline): exterior "clean quad" skin, LH fuselage STA Y0-Y1 above WL ZB (main door + window L01).
# Texture plan (the author 2026-10-11): "Rebuild the fuselage, wing and tail as clean quad surfaces".  Today FUS_Body is a dense ring grid
# (537 rings x 81 points per half, 12.5 mm x ~20 mm cells) mirrored, solidified 20 mm and cut by 5 boolean modifiers: every opening
# ends in one big n-gon (up to 322 sides) with slivers round it.  Trial = the same surface (sampled from FUS_Body's base grid, so the
# shape is unchanged) re-meshed as a coarser structured quad grid whose lines run along the openings' edges + margin; each opening's
# block of cells is replaced by a quad frame (block outline -> mid loop -> the cutter's outline), then Solidify 20 mm with rims = the
# reveals.  Builds into collection TRIAL_ExtQuad (render-only, nothing existing is changed): TRIAL_FusQuad_L (+ solidify),
# TRIAL_FusCur_L (the current evaluated outer skin cropped to the same region, for comparison) and wire twins *_Wire.
# exec() with optional REMOVE=True.
import bpy, bmesh, math, json
from mathutils import Vector
import numpy as np
TC = "TRIAL_ExtQuad"
Y0, Y1, ZB = 4.950, 7.050, 1.600
STEP = 0.060                                  # max cell size along STA and along the girth
OPEN = [('CUT_DOOR_Main_L', 0.030), ('CUT_Win_L01', 0.025)]
R = {}
def kill_trial():
    c = bpy.data.collections.get(TC)
    if c:
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)
kill_trial()
if globals().get('REMOVE'):
    result = {'removed': True}
else:
    C_T = bpy.data.collections.new(TC); bpy.context.scene.collection.children.link(C_T)
    FB = bpy.data.objects['FUS_Body']; M = FB.matrix_world
    co = np.array([(M @ v.co)[:] for v in FB.data.vertices[:537*81]]).reshape(537, 81, 3)   # [ring, u] ; u 0 crown -> 80 keel
    RY = co[:, 0, 1]
    def ring_at(y):
        k = int(np.clip(np.searchsorted(RY, y)-1, 0, 535)); t = (y-RY[k])/(RY[k+1]-RY[k]); return co[k]*(1-t)+co[k+1]*t
    def x_at(y, z):                                               # LH surface x at (STA y, WL z)
        r = ring_at(y); zz = r[:, 2]; xx = r[:, 0]
        return float(np.interp(-z, -zz, xx))                     # z decreasing with u
    def u_at(y, z):
        r = ring_at(y); return float(np.interp(-z, -r[:, 2], np.arange(81)))
    def p_u(y, u):                                                # point at fractional u
        r = ring_at(y); u = min(max(u, 0.0), 80.0); j = int(min(u, 79)); t = u-j; q = r[j]*(1-t)+r[j+1]*t; return Vector((q[0], y, q[2]))
    def p_z(y, z): return Vector((x_at(y, z), y, z))
    # openings: cutter outline in (y, z) (prism along x), CCW, centre, block (bbox + margin)
    OPS = []
    for n, m in OPEN:
        o = bpy.data.objects[n]; Mw = o.matrix_world; P = [Mw @ v.co for v in o.data.vertices]
        xm = max(p.x for p in P); ol = [(p.y, p.z) for p in P if abs(p.x-xm) < 1e-4]
        cy = sum(a for a, b in ol)/len(ol); cz = sum(b for a, b in ol)/len(ol)
        ol.sort(key=lambda q: math.atan2(q[1]-cz, q[0]-cy))
        ys_ = [a for a, b in ol]; zs_ = [b for a, b in ol]
        OPS.append(dict(name=n, ol=ol, c=(cy, cz), y=(min(ys_)-m, max(ys_)+m), z=(min(zs_)-m, max(zs_)+m)))
    # grid lines: STA rings and WL lines through every block edge, filled to <= STEP
    def fill(vals, lo, hi, step):
        v = sorted(set([lo, hi]+[x for x in vals if lo < x < hi])); out = [v[0]]
        for a, b in zip(v[:-1], v[1:]):
            n = max(1, int(math.ceil((b-a)/step-1e-9))); out += [a+(b-a)*k/n for k in range(1, n+1)]
        return out
    YL = fill([e for op in OPS for e in op['y']], Y0, Y1, STEP)
    ZHI = max(op['z'][1] for op in OPS)                           # topmost constrained WL line
    ZL = fill([e for op in OPS for e in op['z']], ZB, ZHI, STEP)[::-1]   # descending
    # upper columns (crown -> ZHI) by girth: number from the arc length at mid STA
    ym = (Y0+Y1)/2; uh = u_at(ym, ZHI); arc = sum((p_u(ym, uh*k/40)-p_u(ym, uh*(k+1)/40)).length for k in range(40))
    NT = max(2, int(math.ceil(arc/STEP)))
    COLS = [('u', k/NT) for k in range(NT)]+[('z', z) for z in ZL]       # j = 0 crown ... last = ZB
    def P(i, j):
        y = YL[i]; kind, val = COLS[j]
        return p_u(y, val*u_at(y, ZHI)) if kind == 'u' else p_z(y, val)
    ni, nj = len(YL), len(COLS)
    bm = bmesh.new(); V = {}
    def vert(i, j):
        if (i, j) not in V: V[(i, j)] = bm.verts.new(P(i, j))
        return V[(i, j)]
    def idx(vals, x): return min(range(len(vals)), key=lambda k: abs(vals[k]-x))
    blocks = []
    for op in OPS:
        i0, i1 = idx(YL, op['y'][0]), idx(YL, op['y'][1])
        j0 = min(j for j in range(nj) if COLS[j][0] == 'z' and abs(COLS[j][1]-op['z'][1]) < 1e-9)
        j1 = min(j for j in range(nj) if COLS[j][0] == 'z' and abs(COLS[j][1]-op['z'][0]) < 1e-9)
        blocks.append((i0, i1, j0, j1, op))
    def in_block(i, j): return any(b[0] <= i < b[1] and b[2] <= j < b[3] for b in blocks)
    nf = 0
    for i in range(ni-1):
        for j in range(nj-1):
            if in_block(i, j): continue
            bm.faces.new([vert(i, j), vert(i+1, j), vert(i+1, j+1), vert(i, j+1)]); nf += 1
    # opening frames: block boundary loop -> mid loop -> cutter outline (rays from the opening centre)
    def ray_hit(poly, c, d):
        best = None
        for k in range(len(poly)):
            a = Vector(poly[k]); b = Vector(poly[(k+1) % len(poly)]); e = b-a
            den = d.x*(-e.y)-d.y*(-e.x)
            if abs(den) < 1e-12: continue
            w = a-c; t = (w.x*(-e.y)-w.y*(-e.x))/den; s = (d.x*w.y-d.y*w.x)/den
            if t > 0 and -1e-9 <= s <= 1+1e-9 and (best is None or t < best): best = t
        return c+d*best
    for i0, i1, j0, j1, op in blocks:
        loop = [(i, j0) for i in range(i0, i1)]+[(i1, j) for j in range(j0, j1)]+[(i, j1) for i in range(i1, i0, -1)]+[(i0, j) for j in range(j1, j0, -1)]
        c = Vector(op['c']); outer = []; inner = []; mid = []
        for (i, j) in loop:
            q = P(i, j); d = Vector((q.y-c.x, q.z-c.y)).normalized()
            h = ray_hit(op['ol'], c, d); outer.append(vert(i, j))
            inner.append(bm.verts.new(p_z(h.x, h.y)))
            mm = (Vector((q.y, q.z))+h)/2; mid.append(bm.verts.new(p_z(mm.x, mm.y)))
        n = len(loop)
        for k in range(n):
            a, b = k, (k+1) % n
            bm.faces.new([outer[a], outer[b], mid[b], mid[a]]); bm.faces.new([mid[a], mid[b], inner[b], inner[a]]); nf += 2
        op['loop_n'] = n
    bm.normal_update()
    out_ = sum(1 for f in bm.faces if f.normal.x > 0)
    if out_ < len(bm.faces)/2:
        for f in bm.faces: f.normal_flip()
    me = bpy.data.meshes.new("TRIAL_FusQuad_L"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(FB.data.materials[0])
    ob = bpy.data.objects.new("TRIAL_FusQuad_L", me); C_T.objects.link(ob)
    sm = ob.modifiers.new("Skin", 'SOLIDIFY'); sm.thickness = 0.020; sm.offset = -1.0; sm.use_rim = True; sm.use_even_offset = True
    # current skin cropped to the same region (outer faces only)
    dg = bpy.context.evaluated_depsgraph_get(); oe = FB.evaluated_get(dg); m2 = oe.to_mesh()
    bc = bmesh.new(); bc.from_mesh(m2); oe.to_mesh_clear(); bc.transform(FB.matrix_world)
    kill = []
    for f in bc.faces:
        cc = f.calc_center_median()
        if not (Y0 <= cc.y <= Y1 and cc.x > 0.02 and cc.z >= ZB): kill.append(f); continue
        sx = x_at(cc.y, cc.z) if cc.z > ZB else 0
        if abs(cc.x-sx) > 0.004: kill.append(f)                  # inner (solidify) faces and cut walls
    bmesh.ops.delete(bc, geom=kill, context='FACES')
    from collections import Counter
    cnt = Counter(min(len(f.verts), 9) for f in bc.faces); mx = max((len(f.verts) for f in bc.faces), default=0)
    m3 = bpy.data.meshes.new("TRIAL_FusCur_L"); bc.to_mesh(m3); bc.free()
    m3.materials.append(FB.data.materials[0])
    oc = bpy.data.objects.new("TRIAL_FusCur_L", m3); C_T.objects.link(oc)
    # wire twins for the topology renders
    mw = bpy.data.materials.get('M_TrialWire') or bpy.data.materials.new('M_TrialWire'); mw.diffuse_color = (0.02, 0.02, 0.025, 1)
    for src in (ob, oc):
        w = bpy.data.objects.new(src.name+"_Wire", src.data.copy()); C_T.objects.link(w)
        w.data.materials.clear(); w.data.materials.append(mw)
        wm = w.modifiers.new("W", 'WIREFRAME'); wm.thickness = 0.0025; wm.use_replace = True; wm.offset = 1.0
    bpy.context.view_layer.update()
    qc = Counter(len(p.vertices) for p in me.polygons)
    R.update(rings=ni, cols=nj, upper_cols=NT, faces_trial=len(me.polygons), verts_trial=len(me.vertices), trial_types=dict(qc),
             faces_current=sum(cnt.values()), current_types={str(k): v for k, v in cnt.items()}, current_max_ngon=mx,
             openings={op['name']: dict(y=[round(v, 3) for v in op['y']], z=[round(v, 3) for v in op['z']], loop=op.get('loop_n')) for op in OPS})
    result = R
