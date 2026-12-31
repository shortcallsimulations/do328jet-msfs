# Cabin batch B2 (seats) r1 candidate build (background Blender on the main, never saved over it):
#   blender -b <main> --python b2_build.py -- <out blend> <log json>
# For each seat mesh datablock (ME_SeatSingle / Double / SingleBox / Single_L11 / Double_LH / Double_R01): side bars -> solid "spoon"
# side plates, headrest roll on the backrest front, hard box pocket -> soft pouch.  Geometry from b2_seat.py.  Tray kept (operator choice).
import bpy, bmesh, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_seat as S
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath, 'meshes': {}}
done = set()
for o in sorted([o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('CAB_Seat_') and o.data.name.startswith('ME_Seat')], key=lambda o: o.name):
    me = o.data
    if me.name in done: continue
    done.add(me.name)
    mats = [m.name if m else None for m in me.materials]
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); V = co.reshape(-1, 3)
    nr = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', nr); N = nr.reshape(-1, 3)
    F = [list(p.vertices) for p in me.polygons]; FM = [p.material_index for p in me.polygons]
    isl = S.classify(V, F, FM, mats)
    rep = {'v_before': len(V), 'f_before': len(F)}
    # 2. headrest roll (move in place)
    V2 = V.copy(); nroll = 0
    for it in isl:
        if it['mat'] == 'M_SeatLeather' and it['n'] == 1362:
            Vn = S.headrest_roll(V2, N, it['v']); nroll += int((np.abs(Vn - V2).sum(1) > 1e-7).sum()); V2 = Vn
    rep['roll_verts'] = nroll
    # parts to replace
    bars = []
    for it in isl:
        if it['mat'] != 'M_SeatFrame': continue
        dx = it['mx'][0] - it['mn'][0]
        if it['n'] == 440 and dx < 0.02 and it['mx'][2] > 0.55: bars.append((it, 'J'))
        elif it['n'] == 200 and dx < 0.02 and abs(it['mn'][2] - 0.258) < 0.004 and it['mx'][2] < 0.34: bars.append((it, 'S'))
    pockets = [it for it in isl if it['mat'] == 'M_SeatPocket']
    rep['bars'] = [(k, round(float(it['mn'][0]), 3), round(float(it['mx'][0]), 3)) for it, k in bars]; rep['pockets'] = len(pockets)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    for i, v in enumerate(bm.verts): v.co = V2[i]
    mi_frame = mats.index('M_SeatFrame'); mi_poc = mats.index('M_SeatPocket')
    kill = set()
    for it, k in bars: kill |= set(it['v'])
    for it in pockets: kill |= set(it['v'])
    newfaces = []
    # plates
    for it, k in bars:
        PV, PF = S.plate_mesh(float(it['mn'][0]), float(it['mx'][0]), k)
        vs = [bm.verts.new(tuple(p)) for p in PV]; n = len(PV) // 2
        fl = []
        for fi, f in enumerate(PF):
            try:
                face = bm.faces.new([vs[i] for i in f]); face.material_index = mi_frame
                face.smooth = fi >= len(PF) - n                                      # rim walls smooth, side caps flat
                fl.append(face)
            except ValueError: pass
        bmesh.ops.recalc_face_normals(bm, faces=fl); newfaces += fl
    # pouches
    for it in pockets:
        PV, PF = S.pouch_mesh(V2[it['v']], N[it['v']])
        vs = [bm.verts.new(tuple(p)) for p in PV]
        for f in PF:
            face = bm.faces.new([vs[i] for i in f]); face.material_index = mi_poc; face.smooth = True
            face.normal_update()
            if face.normal.y < 0: face.normal_flip()
            newfaces.append(face)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in sorted(kill)], context='VERTS')
    bm.to_mesh(me); bm.free(); me.validate(); me.update()
    rep.update(v_after=len(me.vertices), f_after=len(me.polygons), users=me.users)
    log['meshes'][me.name] = rep
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('CAB_Seat_') and o.data.name in done:
        o['b2'] = 'cab_b2 r1 2026-11-19 (spoon side plates, headrest roll, soft pouch; tray kept)'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT
json.dump(log, open(LOG, 'w'), indent=1, default=str)
print('B2_BUILD_DONE')
