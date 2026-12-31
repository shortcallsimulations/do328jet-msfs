"""DO328JET side framing on the flat panel - r2 'rest on the panel' (2026-11-01; review copy, NOT deployed).
fit r1 (side pieces back on the flat-panel build) showed: the approved window moulding (CKPT_WinMould r7n), stow wall and forward side
lining still cover the upper part of the enlarged wing (and the moulding's light wedge covers the main panel's top outer corner), so
from the seat the panel looks as before.  the author: the wing must reach the main panel's height (his green line) and the side framing
"would eventually rest on" the flat panel; plan r0: A (sill shelf) sits on the wing's top corner, B (side wall) starts at the wing's
outer edge.
r2: every side piece is cut back to the panel outline as seen along the panel normal: a prism whose cross-section is the panel area the
framing must not cover (main panel outboard of |BL| 0.38 up to its top edge + the whole wing up to its hypotenuse), from 4 mm behind
the wing face to 0.8 m aft, is subtracted (EXACT boolean, hole tolerant) from CKPT_WinMould, CKPT_StowWall_<s>, CKPT_StowDoor_<s>,
CKPT_StowDoorClip_<s>, CKPT_AccessCover_<s>, CKPT_AccessCoverScrews_<s>, CKPT_Liner_SideFwd_<s>.  The cut leaves a clean return face on
the framing along the hypotenuse that ends on the wing (the 'rests on the panel' edge); above the apex the sill / shelf (A) stays and
meets the wing's top corner.  Nothing is added or moved.
Usage: blender -b <fit_r1.blend> --factory-startup --python fit_r2.py -- <out.blend|-> <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = argv[0], argv[1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
P0 = Vector((0.0, 3.167, 2.540)); UU = Vector((1, 0, 0)); VV = Vector((0, -s8, c8)); DD = Vector((0, c8, s8))
DF, DTOP, VB, VT, VK, UE = 0.1476, 0.1536, -0.0443, 0.2829, 0.2333, 0.5745
U_IN, D0, D1 = 0.38, DF - 0.004, DF + 0.80
def W(u, v, d): return P0 + u * UU + v * VV + d * DD
def L(p): q = p - P0; return (q.dot(UU), q.dot(VV), q.dot(DD))
R = {'warn': [], 'cut': {}}
dg = bpy.context.evaluated_depsgraph_get()
def wing_hyp(side):
    """the wing's outer (hypotenuse) boundary in (|u|, v), apex first, from the wing's front-face outline"""
    o = D.objects['CKPT_PanelWing_%s' % side]; M = o.matrix_world; N = M.inverted().transposed().to_3x3()
    bm = bmesh.new(); bm.from_mesh(o.data)
    front = [f for f in bm.faces if (N @ f.normal).normalized().dot(DD) > 0.95 and L(M @ f.calc_center_median())[2] > DF - 0.003]
    fs = set(front); edges = [e for f in front for e in f.edges if sum(1 for g in e.link_faces if g in fs) == 1]
    pts = set()
    for e in edges:
        for v in e.verts:
            u, vv, d = L(M @ v.co); pts.add((round(abs(u), 5), round(vv, 5)))
    bm.free()
    hyp = sorted([p for p in pts if p[0] > UE + 0.002 and p[1] > VB + 0.002], key=lambda p: -p[1])
    return hyp
def prism(side, sg):
    hyp = wing_hyp(side)
    if len(hyp) < 4: R['warn'].append(side + ': wing outline not found'); return None
    poly = [(U_IN, VT + 0.001), (UE + 0.0005, VT + 0.001)] + hyp + [(hyp[-1][0] + 0.012, VB - 0.012), (U_IN, VB - 0.012)]
    R.setdefault('outline', {})[side] = {'n': len(poly), 'apex': hyp[0], 'outer_bottom': hyp[-1]}
    bm = bmesh.new()
    if sg < 0: poly = poly[::-1]
    lo = [bm.verts.new(W(sg * u, v, D0)) for u, v in poly]; hi = [bm.verts.new(W(sg * u, v, D1)) for u, v in poly]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    n = len(poly)
    for i in range(n): bm.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('SF_CUT_%s' % side); bm.to_mesh(me); bm.free()
    ob = D.objects.new(me.name, me); sc.collection.objects.link(ob); ob.hide_render = True
    return ob
CUT = {s: prism(s, sg) for s, sg in (('L', 1.0), ('R', -1.0))}
TARGETS = ['CKPT_WinMould'] + ['%s_%s' % (n, s) for n in ('CKPT_StowWall', 'CKPT_StowDoor', 'CKPT_StowDoorClip', 'CKPT_AccessCover', 'CKPT_AccessCoverScrews', 'CKPT_Liner_SideFwd') for s in ('L', 'R')]
for tn in TARGETS:
    o = D.objects.get(tn)
    if o is None: R['warn'].append('missing ' + tn); continue
    if o.data.users > 1: o.data = o.data.copy()
    f0 = len(o.data.polygons); t0 = time.time()
    sides = ['L', 'R'] if tn == 'CKPT_WinMould' else [tn[-1]]
    for s in sides:
        if CUT[s] is None: continue
        md = o.modifiers.new('SF_cut_' + s, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = CUT[s]
        try: md.use_hole_tolerant = True
        except Exception: pass
        try: md.use_self = False
        except Exception: pass
        bpy.context.view_layer.objects.active = o
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=md.name)
    R['cut'][tn] = {'faces_before': f0, 'faces_after': len(o.data.polygons), 's': round(time.time() - t0, 1)}
for s in ('L', 'R'):
    if CUT[s] is not None: me = CUT[s].data; D.objects.remove(CUT[s]); D.meshes.remove(me)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
TP = {k: tree(D.objects[k]) for k in ('CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R')}
pen = {}
for tn in TARGETS:
    o = D.objects.get(tn)
    if o is None: continue
    t = tree(o)
    for k, tp in TP.items():
        c = len(t.overlap(tp))
        if c: pen.setdefault(tn, {})[k] = c
R['penetration_after'] = pen
# where the wings still touch glass / seal / glareshield underside (for the next step)
gl = {}
for s in ('L', 'R'):
    tw = tree(D.objects['CKPT_PanelWing_%s' % s])
    for k in ('GLASS_Cockpit', 'CKPT_Seal_Windshield_%s' % s, 'CKPT_GSUnder10', 'CKPT_WinMould'):
        o = D.objects.get(k)
        if o is None: continue
        pairs = tw.overlap(tree(o))
        if pairs:
            ow = D.objects['CKPT_PanelWing_%s' % s]; oe = ow.evaluated_get(dg); me = oe.to_mesh(); M = ow.matrix_world
            uv = [L(M @ me.polygons[a].center) for a, b in pairs]; oe.to_mesh_clear()
            gl['%s_%s' % (s, k)] = {'pairs': len(pairs), 'u': [round(min(abs(x[0]) for x in uv), 3), round(max(abs(x[0]) for x in uv), 3)],
                                    'v': [round(min(x[1] for x in uv), 3), round(max(x[1] for x in uv), 3)]}
R['wing_contacts'] = gl
if OUT != '-':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R)[:3000])
