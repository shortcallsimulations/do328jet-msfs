"""DO328JET side framing on the flat panel - step 1 'fit' analysis (2026-11-01; analysis + review copy, NOT deployed).
the author: "use all references and our past discussions and drawings for the side framing".  Plan r0 (claude/side_framing_plan_r0.md):
A sill shelf on the wing's top corner, B side wall starting just behind the wing's outer edge, C navy ledge, D window post trim.
Before building anything new: bring the approved side pieces back (they were only hidden for the panel review) on the flat-panel build
(panel3 r2 on v1.51b main) and measure exactly where they conflict with the new flat panel:
  - unhide: CKPT_WinMould (window moulding r7n: side-window ring + A-post + windshield sill / shelf + header + centre post),
    CKPT_StowWall_<s>, CKPT_StowDoor_<s>, CKPT_StowDoorClip_<s>, CKPT_AccessCover_<s>, CKPT_AccessCoverScrews_<s>, CKPT_Liner_SideFwd_<s>
    (PanelFill / GSEnd8_PanelPatch stay hidden - the flat panel replaces them)
  - occlusion: from eye points (LH / RH pilot, jump seat) cast rays at a grid on each wing face; record what is hit first
    (= which side piece covers the wing from the seat, and which of its faces)
  - penetration: BVH overlaps of every side piece with CKPT_Panel / CKPT_PanelWing_<s>
Usage: blender -b <p3r2.blend> --factory-startup --python fit_r1.py -- <out.blend|-> <report.json>
"""
import bpy, sys, json, math, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = argv[0], argv[1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0)
c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
P0 = Vector((0.0, 3.167, 2.540)); UU = Vector((1, 0, 0)); VV = Vector((0, -s8, c8)); DD = Vector((0, c8, s8))
DF, DTOP, VB, VT, VK, UE = 0.1476, 0.1536, -0.0443, 0.2829, 0.2333, 0.5745
def W(u, v, d): return P0 + u * UU + v * VV + d * DD
def dface(v): return DF if v <= VK else DF + (DTOP - DF) * (v - VK) / (VT - VK)
R = {'unhidden': [], 'warn': []}
SIDE = ['CKPT_StowWall_%s', 'CKPT_StowDoor_%s', 'CKPT_StowDoorClip_%s', 'CKPT_AccessCover_%s', 'CKPT_AccessCoverScrews_%s', 'CKPT_Liner_SideFwd_%s']
names = ['CKPT_WinMould'] + [n % s for n in SIDE for s in ('L', 'R')]
for n in names:
    o = D.objects.get(n)
    if o is None: R['warn'].append('missing ' + n); continue
    o.hide_render = False; o.hide_viewport = False
    try: o.hide_set(False)
    except Exception: pass
    R['unhidden'].append(n)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
# penetration
PAN = {k: D.objects[k] for k in ('CKPT_Panel', 'CKPT_PanelWing_L', 'CKPT_PanelWing_R') if k in D.objects}
TP = {k: tree(o) for k, o in PAN.items()}
pen = {}
for n in R['unhidden']:
    t = tree(D.objects[n])
    for k, tp in TP.items():
        c = len(t.overlap(tp))
        if c: pen.setdefault(n, {})[k] = c
R['penetration_pairs'] = pen
# occlusion from eye points
EYES = {'LH_pilot': Vector((0.47, 4.20, 3.05)), 'RH_pilot': Vector((-0.47, 4.20, 3.05)), 'jump': Vector((0.0, 4.65, 3.02))}
occ = {}
hidden_ok = set(o.name for o in D.objects if o.hide_render)
for side, sg in (('L', 1.0), ('R', -1.0)):
    wing = D.objects['CKPT_PanelWing_%s' % side]; tw = tree(wing)
    pts = []
    for iu in range(36):
        for iv in range(34):
            u = sg * (0.580 + iu * 0.0095); v = VB + 0.004 + iv * ((VT - VB - 0.008) / 33)
            p = W(u, v, dface(v) + 0.0004)
            h = tw.ray_cast(p + DD * 0.01, -DD, 0.03)
            if h[0] is not None: pts.append((h[0], u, v))
    for en, E in EYES.items():
        cnt = {}; faces = {}
        for p, u, v in pts:
            d = (p - E); L_ = d.length; d.normalize(); o_ = E.copy(); first = None
            for _ in range(30):
                hit, loc, nrm, fi, ob, _m = sc.ray_cast(dg, o_, d, distance=L_ + 0.01 - (o_ - E).length)
                if not hit: break
                if ob.hide_render or ob.name.startswith(('GLASS', 'CUT', 'REF_', 'INT_EnvOccluder')) or ob.type != 'MESH':
                    o_ = loc + d * 1e-4; continue
                first = ob.name; ff = fi; break
            key = 'wing' if first in (wing.name, None) or first.startswith('CKPT_PanelWing') else first
            cnt[key] = cnt.get(key, 0) + 1
            if key != 'wing': faces.setdefault(key, []).append([round(u, 3), round(v, 3)])
        occ['%s_%s' % (side, en)] = {'n': len(pts), 'first_hit': cnt, 'covered_uv_sample': {k: v[:12] for k, v in faces.items()}}
R['occlusion'] = occ
if OUT != '-':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R)[:3000])
