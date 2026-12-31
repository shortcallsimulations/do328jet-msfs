import bpy, bmesh, json, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
bpy.context.scene.frame_set(0)
R = {}
for n in ('DOOR_HydA_L', 'DOOR_HydB_R'):
    o = bpy.data.objects[n]; mw = o.matrix_world; mats = [s.material.name if s.material else None for s in o.material_slots]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
    cnt = {}; boxes = {}
    for f in bm.faces:
        c = f.calc_center_median()
        if 11.45 <= c.y <= 11.70 and 1.25 <= c.z <= 1.45:
            m = mats[f.material_index]
            if m == 'M_Blockout': continue
            cnt[m] = cnt.get(m, 0) + 1
            b = boxes.setdefault(m, [9, 9, 9, -9, -9, -9])
            for i in range(3): b[i] = min(b[i], c[i]); b[i + 3] = max(b[i + 3], c[i])
    # also all M_HatchDark faces groups by STA/WL
    hd = [f.calc_center_median() for f in bm.faces if mats[f.material_index] in ('M_HatchDark', 'M_Dark')]
    R[n] = {'near_vent': cnt, 'boxes': {k: [round(x, 3) for x in v] for k, v in boxes.items()}, 'n_dark': len(hd),
            'dark_sta_wl': sorted({(round(c.y, 2), round(c.z, 2)) for c in hd})[:60]}
    bm.free()
json.dump(R, open(REP, 'w'), indent=1)
