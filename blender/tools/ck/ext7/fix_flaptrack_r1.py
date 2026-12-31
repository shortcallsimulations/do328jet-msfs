"""DO328JET ext7 r1 (2026-10-29): inboard flap track at the fuselage (squawk #3, the author: "The flap track should be on the fuselage not the
canoe", circled on the walkaround photo 'fairing flap track' (RH): the black curved bar under the flap's inboard end next to the fuselage).
Photo (camera cam_ft, fitted to R05-R09 + the service door), bar centreline back-projected on the plane BL -1.20:
  (11.092, 3.835) where it enters the flap cove -> (11.130, 3.818) -> (11.178, 3.792) -> (11.230, 3.770) rounded lower end; ~35-50 mm thick.
  Its points lie on arcs about the flap hinge axis (y 10.901, z 3.4833, r 0.40-0.44), i.e. a curved track concentric with the hinge.
Built: WING_FlapTrackRoot_L/R, a curved black bar (rounded-rectangle section 30 mm wide (BL) x 36 mm deep, 3 mm corner radius) along a
Catmull-Rom curve through those points, extended 35 mm up into the flap (buried end), half-round cap at the lower end; material
M_FlapTrack (new, 0.025 grey, rough 0.45).  It is a CHILD OF WING_Flap_L/R (moves with the flap): our flap runs in to BL 0.99, so a
fixed rail at BL 1.2 would be cut by the flap as it comes down (checked: the lowered flap covers this whole bar).  Frame 0, world space.
Usage: blender -b <in.blend> --factory-startup --python fix_flaptrack.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
BL = 1.20; WID, DEP, RC = 0.030, 0.036, 0.003
PTS = [(11.092, 3.835), (11.130, 3.818), (11.178, 3.792), (11.230, 3.770)]
R = {'mode': MODE, 'sides': {}}
def catmull(P, n=10):
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out
def profile():
    # rounded rectangle in (w = along BL, d = normal to the curve in the side plane), counter-clockwise
    pts = []
    hw, hd = WID / 2 - RC, DEP / 2 - RC
    for cx, cy, a0 in ((hw, hd, 0), (-hw, hd, 90), (-hw, -hd, 180), (hw, -hd, 270)):
        for k in range(4):
            a = math.radians(a0 + 30 * k); pts.append((cx + RC * math.cos(a), cy + RC * math.sin(a)))
    return pts
def build(side):
    sg = 1 if side == 'L' else -1
    flap = bpy.data.objects['WING_Flap_' + side]
    P2 = [Vector(p) for p in PTS]
    top_dir = (P2[0] - P2[1]).normalized(); P2 = [P2[0] + top_dir * 0.035] + P2
    C = catmull(P2, 8)
    prof = profile(); npf = len(prof)
    bm = bmesh.new(); rings = []
    for i, c in enumerate(C):
        t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.y, t.x))                       # in-plane normal (y, z)
        ring = []
        for w, d in prof:
            y = c.x + nrm.x * d; z = c.y + nrm.y * d
            ring.append(bm.verts.new((sg * BL + w, y, z)))
        rings.append(ring)
    for a in range(len(rings) - 1):
        for j in range(npf):
            jn = (j + 1) % npf
            bm.faces.new([rings[a][j], rings[a][jn], rings[a + 1][jn], rings[a + 1][j]])
    bm.faces.new(list(reversed(rings[0])))           # buried top end (flat)
    # rounded lower end: three shrinking rings + centre
    cE = C[-1]; tE = (C[-1] - C[-2]).normalized(); nE = Vector((-tE.y, tE.x)); prev = rings[-1]
    for s, adv in ((0.75, 0.007), (0.45, 0.012), (0.18, 0.0155)):
        ring = []
        for w, d in prof:
            y = cE.x + nE.x * d * s + tE.x * adv; z = cE.y + nE.y * d * s + tE.y * adv
            ring.append(bm.verts.new((sg * BL + w * s, y, z)))
        for j in range(npf):
            jn = (j + 1) % npf
            bm.faces.new([prev[j], prev[jn], ring[jn], ring[j]])
        prev = ring
    tip = bm.verts.new((sg * BL, cE.x + tE.x * 0.017, cE.y + tE.y * 0.017))
    for j in range(npf):
        bm.faces.new([prev[j], prev[(j + 1) % npf], tip])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    nonman = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    vol = bm.calc_volume(signed=True)
    # clearance to the flap (retracted) and to the canoe / wing: nearest distance of the visible (below 3.83) part
    rep = {'verts': len(bm.verts), 'faces': len(bm.faces), 'nonmanifold': nonman, 'signed_volume_cm3': round(vol * 1e6, 1), 'bl': sg * BL,
           'sta': [round(min(v.co.y for v in bm.verts), 3), round(max(v.co.y for v in bm.verts), 3)],
           'wl': [round(min(v.co.z for v in bm.verts), 3), round(max(v.co.z for v in bm.verts), 3)]}
    if MODE == 'save':
        me = bpy.data.meshes.new('WING_FlapTrackRoot_' + side); bm.to_mesh(me)
        uv = me.uv_layers.new(name='UV_TEX')
        mt = bpy.data.materials.get('M_FlapTrack')
        if mt is None:
            mt = bpy.data.materials.new('M_FlapTrack'); mt.diffuse_color = (0.025, 0.025, 0.03, 1.0); mt.roughness = 0.45; mt.metallic = 0.0
            mt['tex_keep'] = 1
        me.materials.append(mt)
        ob = bpy.data.objects.new('WING_FlapTrackRoot_' + side, me)
        for c in flap.users_collection: c.objects.link(ob)
        ob.parent = flap; ob.matrix_parent_inverse = flap.matrix_world.inverted()
        ob['tag'] = 'ext7_flaptrack_r1'; ob['detail'] = 'Inboard flap track at the fuselage (photo fairing flap track), rides with the flap'
        rep['collection'] = [c.name for c in flap.users_collection]
    bm.free()
    return rep
for side in ('R', 'L'):
    R['sides'][side] = build(side)
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
