# DO328JET cockpit rebuild (2026-10-17) step 1 - LIFT the cockpit interior +DZ2 against the airframe (REVIEW, live session only; undo = revert
# to the saved file).  Evidence (wc/, claude/window_corner_check_status.md): in 5 views of 4 photos the side-window bottom-front corner and the
# document door sit ~4.6-4.9 cm too high against the panel / console; the floor, pedals and console heights were measured in the same panel
# frame (v0.63, v0.57), so the whole interior moves: panel group + glareshield + pedestal (+ everything registered), consoles, floor, seats,
# pedals, column boots, footwells.  Airframe-tied parts stay: lining, window frames, reveals / seals, WSFrame (on the glass), side-wall
# furnishing (doc door, cup holder, CB panel, stowage door, console lights), visor rails, ceiling pads, compass, overhead, EFB, observer seat.
# Racks and the walkway risers are stretched (bottom / top follows the floor).  Tags every moved object with ['cr_dz'].
import bpy, json
from mathutils import Matrix, Vector
D = bpy.data
DZ2 = float(globals().get('DZ2', 0.048))
COLLS = ('INT_MainPanel', 'INT_Glareshield', 'INT_Pedestal')
FLOOR = ['CKPT_Floor', 'CKPT_FloorAft', 'CKPT_FloorSide_L', 'CKPT_FloorSide_R', 'CKPT_SeatTracks_L', 'CKPT_SeatTracks_R', 'CKPT_Seat_L', 'CKPT_Seat_R',
         'CKPT_SeatFleece_L', 'CKPT_SeatFleece_R', 'CKPT_SeatArm_L_In', 'CKPT_SeatArm_L_Out', 'CKPT_SeatArm_R_In', 'CKPT_SeatArm_R_Out',
         'CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R', 'CKPT_FootwellWall_L', 'CKPT_FootwellWall_R', 'CKPT_FootwellFill_L', 'CKPT_FootwellFill_R',
         'CKPT_ConsoleTrim_L', 'CKPT_ConsoleTrim_R', 'CKPT_StowUnit_L', 'CKPT_StowUnit_R', 'CKPT_DocPocket']
FLOOR += [o.name for o in D.objects if o.name.startswith(('CKPT_Pedal',))]
STRETCH = {'CKPT_Rack_L': ('below', 2.10), 'CKPT_Rack_R': ('below', 2.10), 'CKPT_WalkwayRisers': ('above', 1.95)}
KEEP = {'CKPT_WSFrame_L', 'CKPT_WSFrame_R'}          # on the glass
R = {'moved': [], 'stretched': {}, 'skipped': []}
S = set()
for cn in COLLS:
    c = D.collections.get(cn)
    if c:
        for o in c.all_objects: S.add(o.name)
for o in D.objects:
    if o.get('reg_dz') is not None and o.name.startswith(('CKPT', 'GS_', 'PED')): S.add(o.name)
S |= {n for n in FLOOR if D.objects.get(n)}
S -= KEEP
for n in sorted(S):
    o = D.objects[n]
    if o.get('cr_dz') is not None: R['skipped'].append(n); continue
    p = o.parent; anc_moved = False
    while p is not None:
        if p.name in S: anc_moved = True; break
        p = p.parent
    if not anc_moved:
        o.matrix_world = Matrix.Translation((0, 0, DZ2)) @ o.matrix_world
        R['moved'].append(n)
    o['cr_dz'] = DZ2
for n, (mode, thr) in STRETCH.items():
    o = D.objects.get(n)
    if o is None or o.get('cr_dz') is not None: continue
    me = o.data
    if me.users > 1: o.data = me = me.copy()
    M = o.matrix_world; Mi = M.inverted(); dl = Mi.to_3x3() @ Vector((0, 0, DZ2)); k = 0
    for v in me.vertices:
        z = (M @ v.co).z
        if (mode == 'below' and z < thr) or (mode == 'above' and z > thr): v.co += dl; k += 1
    me.update(); o['cr_dz'] = DZ2; R['stretched'][n] = k
bpy.context.view_layer.update()
R['n_moved'] = len(R['moved']); R['n_set'] = len(S)
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\_cr_lift.json", 'w'))
result = {k: (v if not isinstance(v, list) or len(v) < 30 else len(v)) for k, v in R.items()}
