"""DO328JET main instrument panel in 3 clean flat parts - panel3 r4 'seam in the gap' (2026-11-02; proposal on a copy of main, NOT deployed).
r4 (the author: "One thing I'd like to check is the location of the 'seam' and the gap in between the pfd and the placard"): on the blue front
photo (solved camera) the main panel / wing joint is a straight vertical line in the navy gap between the PFD bezel and the SPEED
LIMITATIONS placard, ~58 %% of the way from the bezel (RH clearly; LH matches on the phone zoom): bezel |BL| 0.551, joint ~0.5585,
placard 0.564.  r2/r3 had the joint at 0.5745, under the placard's inboard edge.  So: main panel cut back to |BL| 0.558 (after the r2
corner squaring), wing inner edge 0.559 (1 mm joint kept); the wing's apex moves up the photo edge to where it meets 0.559.  The placard
is now wholly on the wing (3-4 mm in from the joint).  Everything else as r3.
r3 notes:
r3 (the author 2026-11-02: "I think if you built the corrected panel now it would help. It's ok if we can see the fuselage skin as it'd just be
temporary"): same as r2 (side framing hidden, main panel corners squared) but the wings' outer edge is the wing / side-wall edge traced on
the blue front photo (solved camera, renders line up with it), LH and RH averaged and smoothed:
    u_edge(v) = -3.19772 v^3 -2.34708 v^2 -0.82446 v +0.86628   (|BL| from v; rms 4 mm to the trace)
from the wing bottom up to where it meets the wing's inner edge (|BL| 0.5755) at v ~0.203 - just under where the sill band will sit.  The
r2 wing (r1 green curve, apex at the main panel top) was up to 15 cm wider at the top than the real aircraft.  Wing is flat (all below the
lip fold).  Placards / registration / vent on the wings stay >= 4 cm inside the new edge.
r2 notes:
r2 (the author on the r1 sheet: "hide everything on the side wall (grey paneling) the wing of the blue instrument panel should end up being the
same height as the main panel" + his green line from the wing's outer bottom corner to the main panel's top corner):
  - wing hypotenuse scaled up about the bottom edge so it ends at the main panel's top corner (v 0.2829); above v 0.2333 the wing front
    follows the main panel's top lip (leans to d 0.1536), so the two parts meet flush along the whole joint;
  - hidden as well: CKPT_StowWall_L/R, CKPT_StowDoor_L/R, CKPT_AccessCover_L/R (+ screws), and the forward side-wall part of CKPT_Liner
    (faces with |BL| > 0.55, STA 3.0-3.8, WL 2.25-3.05) split off into CKPT_Liner_SideFwd_L/R (hidden).
r1:
the author (Blender screenshots + sketch on the blue front photo): "hide the window framing and rebuild the main instrument panel into 3 clean
parts. The left placard and vent panel, the main instrument panel, and the right placard and vent panel ... build the panel flat with no
cutouts like in the real aircraft and then the side framing would eventually rest on that" + "there *should* be a faint line in between
those panels".
Panel frame (mainpanel_geom / this script): P0 = (BL 0, STA 3.167, WL 2.540), 8 deg top-forward; u = BL (+ LH), v = up the face,
d = out of the face (aft).  Main face plane d = 0.1476 (fit of the 295-gon front, resid < 0.1 mm away from the corners); top lip from
v 0.2333 to the top edge v 0.2829 leans to d 0.1536 (kept).  Panel bottom v -0.0443.  Joint u = +-0.5745 (PANEL_CREASE_U).
Found: CKPT_Panel's outboard edges slant in from u 0.5745 (bottom) to 0.553 (v 0.184) and its top corners are cut away diagonally to
(0.466, 0.233) / (0.455, 0.283) [RH (-0.437, 0.283)] - room for the side framing; the gap is closed by CKPT_PanelFill_<s> (navy block
above the wing) and CKPT_GSEnd8_PanelPatch_<s> (navy patch from the wing up to the glareshield); the wings' inner edge follows the slant
and their face tilts back 4 mm toward the apex.
1. Hidden (hide_render + viewport; the exporter skips hide_render objects): CKPT_WinMould (window framing), CKPT_PanelFill_L/R,
   CKPT_GSEnd8_PanelPatch_L/R.
2. CKPT_Panel: boolean UNION (exact) with an L-shaped corner block per side (outline (0.5745, -0.0443) - (0.5745, 0.2829) - (0.452,
   0.2829) - (0.452, 0.1935) - (0.5525, 0.1935) - (0.5525, -0.0443), front on the panel face incl. the top lip, back d 0.10) -> straight
   outboard edges at u +-0.5745 and square top corners; the PFD pockets (rim u <= 0.551, v <= 0.192) are not touched.
3. CKPT_PanelWing_L/R rebuilt as clean flat slabs (50 mm, front d 0.1476): inner edge u +-0.5755 (1 mm joint = the faint line), bottom
   v -0.0443, outer edge = the existing photo-fitted hypotenuse (v2.5 / UHQ), apex where it meets u 0.5755; front outline bevel weight 1
   (TEX_Bevel 2.5 mm, as before).  The hidden 0.3 mm handle-recess box inside the old wing is dropped.
4. Items on the wings (placards, RADIO CALL registration, eyeball vents) moved with the face: by the local change of the face depth.
Usage: blender -b <in.blend> --factory-startup --python panel3_build_r4.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
P0 = Vector((0.0, 3.167, 2.540)); UU = Vector((1, 0, 0)); VV = Vector((0, -s8, c8)); DD = Vector((0, c8, s8))
def W(u, v, d): return P0 + float(u) * UU + float(v) * VV + float(d) * DD
def uvd(p):
    q = p - P0; return (q.x, q.dot(VV), q.dot(DD))
DF, DTOP, VB, VT, VK, UE, GAP = 0.1476, 0.1536, -0.0443, 0.2829, 0.2333, 0.558, 0.001      # r4: joint at |BL| 0.558 / 0.559 (was 0.5745)
def dface(v): return DF if v <= VK else DF + (DTOP - DF) * (v - VK) / (VT - VK)
dg = bpy.context.evaluated_depsgraph_get()
def tree_of(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
# ------------------------------------------------------------------ 1. hide
HIDE = ['CKPT_WinMould', 'CKPT_PanelFill_L', 'CKPT_PanelFill_R', 'CKPT_GSEnd8_PanelPatch_L', 'CKPT_GSEnd8_PanelPatch_R',
        'CKPT_StowWall_L', 'CKPT_StowWall_R', 'CKPT_StowDoor_L', 'CKPT_StowDoor_R', 'CKPT_AccessCover_L', 'CKPT_AccessCover_R',
        'CKPT_AccessCoverScrews_L', 'CKPT_AccessCoverScrews_R']
R['hidden'] = []
for n in HIDE:
    o = D.objects.get(n)
    if o is None: R['warn'].append('missing ' + n); continue
    o.hide_render = True; o.hide_viewport = True; o['panel3_hidden'] = 'r1 2026-10-29: hidden for the 3-part panel rebuild (the author)'
    R['hidden'].append(n)
# liner: split off the forward side-wall faces (both sides) into hidden objects
lin = D.objects['CKPT_Liner']
if lin.data.users > 1: lin.data = lin.data.copy()
LM = lin.matrix_world
R['liner_split'] = {}
for side, sg in (('L', 1), ('R', -1)):
    bm = bmesh.new(); bm.from_mesh(lin.data)
    sel = [f for f in bm.faces if (lambda c: sg * c.x > 0.55 and 3.0 < c.y < 3.8 and 2.25 < c.z < 3.05)(LM @ f.calc_center_median())]
    R['liner_split'][side] = len(sel)
    if not sel: bm.free(); continue
    bm.faces.index_update(); selset = set(f.index for f in sel)
    bm2 = bm.copy(); bm2.faces.index_update()
    bmesh.ops.delete(bm, geom=sel, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm2.faces.ensure_lookup_table()
    bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in selset], context='FACES')
    bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if not v.link_faces], context='VERTS')
    me2 = D.meshes.new('CKPT_Liner_SideFwd_' + side); bm2.to_mesh(me2); bm2.free()
    for mt in lin.data.materials: me2.materials.append(mt)
    o2 = D.objects.new('CKPT_Liner_SideFwd_' + side, me2)
    for c in lin.users_collection: c.objects.link(o2)
    o2.matrix_world = LM.copy(); o2.hide_render = True; o2.hide_viewport = True
    o2['panel3_hidden'] = 'r2 2026-10-30: forward side-wall part of CKPT_Liner, hidden for the panel rebuild (the author)'
    bm.to_mesh(lin.data); bm.free()
    R['hidden'].append(o2.name)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ 2. main panel corners
pan = D.objects['CKPT_Panel']; Mi = pan.matrix_world.inverted()
if pan.data.users > 1: pan.data = pan.data.copy()
R['panel_faces_before'] = len(pan.data.polygons)
def corner_block(sg, u_in):
    O = [(UE + 0.002, VB), (UE + 0.002, VK), (UE + 0.002, VT), (u_in, VT), (u_in, VK), (u_in, 0.1935), (0.5525, 0.1935), (0.5525, VB)]
    O = [(sg * u, v) for u, v in O]
    bm = bmesh.new()
    F = [bm.verts.new(Mi @ W(u, v, dface(v))) for u, v in O]; B = [bm.verts.new(Mi @ W(u, v, 0.10)) for u, v in O]
    lo = [F[0], F[1], F[4], F[5], F[6], F[7]]; up = [F[1], F[2], F[3], F[4]]
    for poly in (lo, up):
        f = bm.faces.new(poly)
    bm.faces.new(list(reversed(B)))
    n = len(O)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((F[i], B[i], B[j], F[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm
bmL = corner_block(1, 0.452); bmR = corner_block(-1, 0.434)
me_c = D.meshes.new('P3_CornerBlocks'); bmx = bmesh.new()
for b in (bmL, bmR):
    tmp = D.meshes.new('tmp'); b.to_mesh(tmp); b.free(); bmx.from_mesh(tmp); D.meshes.remove(tmp)
bmx.to_mesh(me_c); bmx.free()
oc = D.objects.new('P3_CornerBlocks', me_c); sc.collection.objects.link(oc); oc.matrix_world = pan.matrix_world.copy()
mod = pan.modifiers.new('P3_Union', 'BOOLEAN'); mod.operation = 'UNION'; mod.solver = 'EXACT'; mod.object = oc
try: mod.use_hole_tolerant = True
except Exception: pass
with bpy.context.temp_override(object=pan, active_object=pan, selected_objects=[pan], selected_editable_objects=[pan]):
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
D.objects.remove(oc); D.meshes.remove(me_c)
# r4: trim the panel back to the new joint |BL| <= UE (the original panel ran out to 0.5745 at the bottom): bisect + clear outboard,
# then close the cut with a cap face per closed loop
bm = bmesh.new(); bm.from_mesh(pan.data); Mp = pan.matrix_world; Mpi = Mp.inverted(); Nl = Mp.to_3x3().transposed()
R['trim'] = {}
for sg in (1, -1):
    co = Mpi @ W(sg * UE, 0.1, DF); no = (Nl @ (sg * UU)).normalized()
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True, dist=1e-6)
    cut_edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    nf0 = len(bm.faces)
    if cut_edges:
        try: bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
        except Exception as ex: R['warn'].append('cap fill %d: %s' % (sg, ex))
    R['trim'][sg] = {'cut_boundary_edges': len(cut_edges), 'cap_faces': len(bm.faces) - nf0}
bm.normal_update(); bm.to_mesh(pan.data); bm.free(); pan.data.update()
R['panel_faces_after'] = len(pan.data.polygons)
assert len(pan.data.polygons) > 0.8 * R['panel_faces_before'], 'trim removed too much of CKPT_Panel'
_xs = [abs(uvd(pan.matrix_world @ v.co)[0]) for v in pan.data.vertices]; R['panel_max_abs_u'] = round(max(_xs), 4)
# new outer edges: bevel weight 1 on edges lying on u = +-0.5745 / v = 0.2829 at the front (keeps the 2.5 mm round of the old edges)
bwa = pan.data.attributes.get('bevel_weight_edge') or pan.data.attributes.new('bevel_weight_edge', 'FLOAT', 'EDGE')
M = pan.matrix_world; nbw = 0
for e in pan.data.edges:
    a = uvd(M @ pan.data.vertices[e.vertices[0]].co); b = uvd(M @ pan.data.vertices[e.vertices[1]].co)
    on_side = abs(abs(a[0]) - UE) < 2e-4 and abs(abs(b[0]) - UE) < 2e-4
    on_top = abs(a[1] - VT) < 2e-4 and abs(b[1] - VT) < 2e-4 and abs(a[0]) > 0.43 and abs(b[0]) > 0.43
    front = a[2] > DF - 0.002 and b[2] > DF - 0.002
    if (on_side or on_top) and front: bwa.data[e.index].value = 1.0; nbw += 1
R['panel_new_bevel_edges'] = nbw
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ 3. wings
M_PAN = D.materials['M_CkPanel']
def old_wing_front(o):
    M = o.matrix_world; best = None
    for p in o.data.polygons:
        n = (M.to_3x3() @ p.normal).normalized()
        if n.dot(DD) > 0.9 and (best is None or len(p.vertices) > len(best.vertices)): best = p
    return [uvd(M @ o.data.vertices[i].co) for i in best.vertices]
R['wings'] = {}
OLDPLANE = {}
for side, sg in (('L', 1), ('R', -1)):
    o = D.objects['CKPT_PanelWing_' + side]
    fr = old_wing_front(o)
    # old face plane d = a + b*|u| + c*v (for moving the items on it)
    import numpy as np
    A = np.array([[1.0, abs(p[0]), p[1]] for p in fr]); y = np.array([p[2] for p in fr])
    OLDPLANE[side] = np.linalg.lstsq(A, y, rcond=None)[0]
    hyp = [(abs(p[0]), p[1]) for p in fr if abs(p[0]) >= UE + GAP + 0.0015 and p[1] > VB + 1e-4]
    hyp.sort(key=lambda q: -q[1])                      # top -> bottom
    ub = max(abs(p[0]) for p in fr if abs(p[1] - VB) < 2e-4)  # outer bottom corner
    # r3: outer edge = photo-traced wing / side-wall edge; bottom 20 mm blended into the existing outer bottom corner
    EP = [-3.197721, -2.34708, -0.824463, 0.866278]
    ue = lambda v: float(np.polyval(EP, v))
    lo_v, hi_v = 0.0, 0.26
    for _ in range(60):
        mid = 0.5 * (lo_v + hi_v)
        if ue(mid) > UE + GAP: lo_v = mid
        else: hi_v = mid
    va = 0.5 * (lo_v + hi_v)
    vs = list(np.linspace(VB, va, 46))[:-1]
    def ub_blend(v):
        t = min(1.0, max(0.0, (v - VB) / 0.020)); return (1 - t) * ub + t * ue(v)
    hyp = [(ub_blend(v), float(v)) for v in vs]
    kv = None
    outline = [(UE + GAP, VB)] + hyp + [(UE + GAP, va)]
    # insert the crossings of v = VK (the lip fold) so the front can fold there
    ol = []
    for i in range(len(outline)):
        a = outline[i]; b = outline[(i + 1) % len(outline)]; ol.append(a)
        if (a[1] - VK) * (b[1] - VK) < 0:
            t = (VK - a[1]) / (b[1] - a[1]); ol.append((a[0] + t * (b[0] - a[0]), VK))
    outline = ol
    # drop near-duplicates
    cl = []
    for q in outline:
        if not cl or math.hypot(q[0] - cl[-1][0], q[1] - cl[-1][1]) > 2e-4: cl.append(q)
    outline = cl
    Mw = o.matrix_world; Mwi = Mw.inverted()
    bm = bmesh.new(); bwl = bm.edges.layers.float.new('bevel_weight_edge')
    F = [bm.verts.new(Mwi @ W(sg * u, v, dface(v))) for u, v in outline]; Bk = [bm.verts.new(Mwi @ W(sg * u, v, DF - 0.050)) for u, v in outline]
    lo_i = [i for i, (u, v) in enumerate(outline) if v <= VK + 1e-9]; hi_i = [i for i, (u, v) in enumerate(outline) if v >= VK - 1e-9]
    ff = bm.faces.new([F[i] for i in lo_i]); fu = bm.faces.new([F[i] for i in hi_i]) if len(hi_i) >= 3 else None; fb = bm.faces.new(list(reversed(Bk)))
    n = len(F)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((F[i], Bk[i], Bk[j], F[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    # front face must face the crew (+d)
    if (Mw.to_3x3() @ ff.normal).dot(DD) < 0:
        for f in bm.faces: f.normal_flip()
    fold = (set(e for e in ff.edges) & set(e for e in fu.edges)) if fu else set()
    for e in list(ff.edges) + (list(fu.edges) if fu else []):
        if e not in fold: e[bwl] = 1.0
    me = D.meshes.new('CKPT_PanelWing_%s_p3' % side); bm.to_mesh(me); bm.free()
    me.materials.append(M_PAN)
    old = o.data; o.data = me
    if old.users == 0: D.meshes.remove(old)
    o['panel3'] = 'r4 2026-11-02: clean flat wing, inner edge |BL| 0.559 (1 mm joint in the PFD-placard gap), outer edge traced on the blue front photo'
    R['wings'][side] = {'n_outline': len(outline), 'apex_v': round(va, 4), 'outer_bottom_u': round(ub, 4), 'edge_u_at_v0': round(ue(0.0), 4), 'old_plane': [round(float(x), 5) for x in OLDPLANE[side]]}
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ 4. items on the wings follow the face
def dold(side, u, v):
    a, b, c = OLDPLANE[side]; return float(a + b * abs(u) + c * v)
moved = {}
for n in ('CKPT_PanelPlacards', 'CKPT_RadioCallReg_L', 'CKPT_RadioCallReg_R'):
    o = D.objects.get(n)
    if o is None: continue
    if o.data.users > 1: o.data = o.data.copy()
    M = o.matrix_world; Mi2 = M.inverted(); k = 0
    for v_ in o.data.vertices:
        p = M @ v_.co; u, v, d = uvd(p)
        if abs(u) > UE + 0.0005 and VB - 0.01 < v < 0.20:
            side = 'L' if u > 0 else 'R'; d0 = dold(side, u, v)
            if -0.002 < d - d0 < 0.006:
                v_.co = Mi2 @ (p + (DF - d0) * DD); k += 1
    moved[n] = k
for side in ('L', 'R'):
    o = D.objects.get('CKPT_PanelWing_%s_Vent' % side)
    if o is None: continue
    c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8; u, v, d = uvd(c)
    sh = DF - dold(side, u, v); o.matrix_world.translation += sh * DD; moved[o.name] = round(sh * 1000, 2)
R['items_moved'] = moved
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ checks
TP = tree_of(pan); res = {}
for side in ('L', 'R'):
    TW = tree_of(D.objects['CKPT_PanelWing_' + side]); res['wing_%s_vs_panel' % side] = len(TW.overlap(TP))
# front coverage: rays from the crew side onto the new corner / joint region
def first_hit(u, v):
    o_ = W(u, v, 0.6); dirn = -DD; best = None
    for n in ('CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R'):
        h = tree_of(D.objects[n]).ray_cast(o_, dirn, 1.0) if False else None
    return best
TT = {n: tree_of(D.objects[n]) for n in ('CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R')}
cov = {}
for side, sg in (('L', 1), ('R', -1)):
    miss = []; hits = 0
    for u in (0.553, 0.5555, 0.5575, 0.50, 0.46):
        for v in (-0.04, 0.0, 0.08, 0.16, 0.19, 0.20, 0.22, 0.25, 0.28):
            if u < 0.552 and v < 0.195: continue
            o_ = W(sg * u, v, 0.6); best = None
            for n, t in TT.items():
                h = t.ray_cast(o_, -DD, 1.0)
                if h[0] is not None and (best is None or h[3] < best[1]): best = (n, h[3], uvd(h[0])[2])
            if best and best[0] == 'CKPT_Panel' and abs(best[2] - dface(v)) < 0.002: hits += 1
            else: miss.append((u, v, best[0] if best else None, round(best[2], 4) if best else None))
    cov[side] = {'ok': hits, 'miss': miss[:8]}
res['corner_coverage'] = cov
# anything new intersecting the panel corners / wings
def near_hits(o):
    out = {}; me = o.evaluated_get(dg).to_mesh(); Q = [o.matrix_world @ v.co for v in me.vertices]; o.evaluated_get(dg).to_mesh_clear()
    lo = [min(q[i] for q in Q) - 0.005 for i in range(3)]; hi = [max(q[i] for q in Q) + 0.005 for i in range(3)]; to = tree_of(o)
    for x in D.objects:
        if x.type != 'MESH' or x == o or x.hide_render: continue
        bb = [x.matrix_world @ Vector(c) for c in x.bound_box]
        if all(max(p[i] for p in bb) >= lo[i] and min(p[i] for p in bb) <= hi[i] for i in range(3)):
            k = len(to.overlap(tree_of(x)))
            if k: out[x.name] = k
    return out
res['overlaps'] = {n: near_hits(D.objects[n]) for n in ('CKPT_PanelWing_L', 'CKPT_PanelWing_R')}
R['checks'] = res
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:4000])
