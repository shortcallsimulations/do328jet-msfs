# DO328JET v1.30 step A - re-register the cockpit interior against the airframe from the D-CIRJ cube panorama (2026-10-26, the author: "Go for A").
# Camera from the airframe (side-window openings + 10 cabin windows, STA 4.215 / 4.212): in that frame the DU bezels need dSTA +0.134 /
# dWL -0.056 (rms 8 px), pedestal RMUs +0.158 / -0.038, yokes / CDU match the panel frame; side consoles + tiller, side-wall furnishing,
# overhead box and roof hatch match the airframe fore-aft; the tiller / console sit ~6 cm high.  So:
#   VERT : every ['cr_dz'] object (the v0.81 lift set) -> dWL = DZ (undo the +0.048 lift and 0.8 cm more); racks / walkway risers re-stretched
#   FWD  : panel block (INT_MainPanel / INT_Glareshield / INT_Pedestal, columns + yokes + boots, CKPT_Glareshield, doc pocket, GS flood lens)
#          -> dSTA = DY as well.  Consoles, tiller, mic, floor, seats, pedals, footwells: vertical only.  Overhead, linings, frames: unchanged.
# Each moved object gets ['v130_reg'] = [0, dy, dz] (world).  Idempotent: refuses if any object already has the tag.
#   blender -b <main.blend> --factory-startup --python _v130_reg.py -- <out.blend> <report.json> [DY DZ]
import bpy, sys, json, re
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
DY = float(a[2]) if len(a) > 2 else 0.134; DZ = float(a[3]) if len(a) > 3 else -0.056
D = bpy.data; R = {'DY': DY, 'DZ': DZ, 'moved': {}, 'stretched': {}, 'errors': []}
if any(o.get('v130_reg') is not None for o in D.objects): raise RuntimeError('already registered')
VERT = {o.name for o in D.objects if o.get('cr_dz') is not None}
FWD = set()
for cn in ('INT_MainPanel', 'INT_Glareshield', 'INT_Pedestal'):
    for o in D.collections[cn].all_objects: FWD.add(o.name)
for o in D.objects:
    if re.match(r'CKPT_(Column|Yoke|YK|ColumnBoot)_', o.name) or o.name in ('CKPT_Glareshield', 'CKPT_DocPocket', 'GS_FloodLens_Lit'): FWD.add(o.name)
STRETCH = {'CKPT_Rack_L': ('below', 2.10), 'CKPT_Rack_R': ('below', 2.10), 'CKPT_WalkwayRisers': ('above', 1.95)}
def want(n):
    if n in STRETCH: return Vector((0, 0, 0))
    return Vector((0, DY if n in FWD else 0.0, DZ if n in VERT else 0.0))
orig = {o.name: o.matrix_world.copy() for o in D.objects}
def depth(o):
    d = 0
    while o.parent is not None: o = o.parent; d += 1
    return d
objs = sorted(D.objects, key=depth)
lvl = None
for o in objs:
    dl = depth(o)
    if dl != lvl: bpy.context.view_layer.update(); lvl = dl
    t = want(o.name); par_moved = False; p = o.parent
    while p is not None:
        if want(p.name).length > 0: par_moved = True; break
        p = p.parent
    if t.length == 0 and not par_moved: continue
    o.matrix_world = Matrix.Translation(t) @ orig[o.name]
    if t.length > 0: o['v130_reg'] = [0.0, t.y, t.z]; R['moved'][o.name] = [round(t.y, 4), round(t.z, 4)]
bpy.context.view_layer.update()
for n, (mode, thr) in STRETCH.items():
    o = D.objects.get(n)
    if o is None: continue
    me = o.data
    if me.users > 1: o.data = me = me.copy()
    M = o.matrix_world; Mi = M.inverted(); dl = Mi.to_3x3() @ Vector((0, 0, DZ)); k = 0
    for v in me.vertices:
        z = (M @ v.co).z
        if (mode == 'below' and z < thr) or (mode == 'above' and z > thr): v.co += dl; k += 1
    me.update(); o['v130_reg'] = [0.0, 0.0, DZ]; R['stretched'][n] = k
# check: max world error for every object vs wanted
err = 0.0
for o in D.objects:
    if o.name in STRETCH: continue
    e = (o.matrix_world.translation - (orig[o.name].translation + want(o.name))).length; err = max(err, e)
R['max_err'] = err; R['n_moved'] = len(R['moved']); R['n_fwd'] = sum(1 for v in R['moved'].values() if v[0] != 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=0); print('V130REG', R['n_moved'], R['n_fwd'], err)
