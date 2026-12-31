# background survey for floor option B (nothing saved): gear-up envelope near the floor, bay roof / fittings / plumbing above 2.0,
# NLG hump box, pedestal forward lower body, footwell, floor plates.   blender -b <main> --python _floorB_survey.py -- <out.json>
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
D = bpy.data
g = {'__name__': '__nlg__'}; p = r"C:\dev\do328jet\blender\nlg_pose.py"; exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
g['nlg_pose'](98.0, 0.0, 0.0)
dg = bpy.context.evaluated_depsgraph_get(); R = {}
def W(o):
    oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world; P = [mw @ v.co for v in m.vertices]; oe.to_mesh_clear(); return P
def bb(P): return [[round(min(q[i] for q in P), 4) for i in range(3)], [round(max(q[i] for q in P), 4) for i in range(3)]] if P else None
# 1 gear up: points above 1.98 per object
gu = {}
for o in D.objects:
    if 'nlg_part' not in o.keys() or o.type != 'MESH': continue
    P = [q for q in W(o) if q.z > 1.98]
    if P: gu[o.name] = dict(n=len(P), bb=bb(P))
R['gear_up_above_1.98'] = gu
# 2 bay objects above 1.98, split fore / aft of 2.85
for nm in ('NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing'):
    o = D.objects.get(nm)
    if not o: continue
    P = W(o); R[nm] = dict(bb=bb(P), fwd=bb([q for q in P if q.z > 1.98 and q.y < 2.85]), aft=bb([q for q in P if q.z > 1.98 and q.y >= 2.85]),
                           mats=[m.name for m in o.data.materials])
    # roof profile aft: max z of verts with |x|<0.33 per 0.05 STA
    prof = {}
    for q in P:
        if abs(q.x) < 0.33 and q.y >= 2.8:
            b = round(int(q.y * 20) / 20.0, 2); prof[b] = max(prof.get(b, -9), q.z)
    R[nm]['aft_maxz_profile'] = {str(k): round(v, 4) for k, v in sorted(prof.items())}
# 3 cockpit objects
for nm in ('CKPT_NLGHump', 'CKPT_Floor', 'CKPT_FloorAft', 'CKPT_FootwellWall_L', 'CKPT_ColumnBoot_L', 'CKPT_PedalBox_L', 'CKPT_PedalArm_L1',
           'CKPT_PedalChannel_L1', 'CKPT_WingLower_L', 'CKPT_PedestalTrim', 'CKPT_PED_TQHump', 'CKPT_DocPocket'):
    o = D.objects.get(nm)
    if o and o.type == 'MESH':
        P = W(o); R[nm] = dict(bb=bb(P), nv=len(P), mats=[m.name for m in o.data.materials], hr=o.hide_render)
# pedestal sections: half-width and z range per 0.1 STA
po = D.objects['CKPT_Pedestal']; P = W(po); sec = {}
for q in P:
    b = round(int(q.y * 10) / 10.0, 1); s = sec.setdefault(b, [0, 9, -9]); s[0] = max(s[0], abs(q.x)); s[1] = min(s[1], q.z); s[2] = max(s[2], q.z)
R['pedestal_sections'] = {str(k): [round(x, 4) for x in v] for k, v in sorted(sec.items())}
# hump vertices (all, rounded)
o = D.objects.get('CKPT_NLGHump')
if o: R['hump_verts'] = sorted({(round(q.x, 3), round(q.y, 3), round(q.z, 3)) for q in W(o)})[:400]
# what is visible from the two eyes at floor level forward: sample rays to points on a grid under the panel
sc = bpy.context.scene; hits = {}
for eye in ((0.466, 4.15, 3.163), (0.466, 4.30, 2.95)):
    E = Vector(eye)
    for x in (0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65):
        for y in (2.6, 2.75, 2.9, 3.05, 3.2, 3.4, 3.6):
            for z in (2.06, 2.15, 2.25):
                d = (Vector((x, y, z)) - E).normalized(); p = E.copy(); nm = None
                for _ in range(12):
                    ok, loc, nor, idx, ob, mx = sc.ray_cast(dg, p, d)
                    if not ok: break
                    if ob.name.startswith(('CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK', 'CKPT_EFB', 'CKPT_Observer', 'CKPT_CrewSeat', 'CKPT_Pilot')) or ob.name.endswith('_Click') or ob.hide_render:
                        p = loc + d * 1e-4; continue
                    nm = ob.name; break
                if nm and (nm.startswith(('NLG', 'FUS_')) or 'Hump' in nm): hits.setdefault(nm, []).append([eye[1], x, y, z])
R['visible_bay_or_skin'] = {k: v[:30] for k, v in hits.items()}
json.dump(R, open(out, 'w'), indent=1)
