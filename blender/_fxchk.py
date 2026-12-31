# DO328JET - FA seat v1.1 / stair v1.2 check: seat (folded + deployed) vs the main door at every 10 frames, clearances, renders.
import bpy, bmesh, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
scn = bpy.context.scene; vl = bpy.context.view_layer
SEAT = ["CAB_FASeatUnit", "CAB_FASeatCushions", "CAB_FASeatPan", "CAB_FASeatPanel"]
DOOR = ["DOOR_Main_L", "DOOR_MainStructure_L", "DOOR_MainStairs_L", "DOOR_MainStepLights_L", "DOOR_MainFlipStep_L",
        "DOOR_MainRails_L", "DOOR_MainRailsStowed_L", "DOOR_MainHandle_L", "DOOR_MainHandleLever_L", "FUS_DoorFrameMain_L"]
def wb(n):
    o = bpy.data.objects[n]; dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg)
    me = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(oe.matrix_world)
    t = BVHTree.FromBMesh(bm); V = [v.co.copy() for v in bm.verts]; bm.free(); oe.to_mesh_clear(); return t, V
def mind(ta, Vb):
    best = (9.0, None)
    for v in Vb:
        r = ta.find_nearest(v)
        if r[0] is not None and r[3] < best[0]: best = (r[3], v)
    return best
pan = bpy.data.objects["CAB_FASeatPan"]; stow = pan.get("stow_deg", 90.0)
R = {"overlaps": {}, "clear": {}}
for pose, ang in (("folded", stow), ("deployed", 0.0)):
    pan.rotation_euler = (math.radians(ang), 0, 0)
    for f in range(0, 101, 10):
        scn.frame_set(f); vl.update()
        TS = {n: wb(n) for n in SEAT}
        for d in DOOR:
            o = bpy.data.objects.get(d)
            if o is None or o.hide_render or o.hide_viewport: continue
            td, Vd = wb(d)
            for s, (ts, Vs) in TS.items():
                k = len(ts.overlap(td))
                if k: R["overlaps"]["%s f%d %s|%s" % (pose, f, s[11:], d[4:])] = k
            if f in (0, 100):
                dm, p = (9, None)
                for s, (ts, Vs) in TS.items():
                    a = mind(ts, Vd)
                    if a[0] < dm: dm, p = a[0], (s, a[1])
                if dm < 0.10:
                    R["clear"]["%s f%d %s" % (pose, f, d[4:])] = (round(dm, 4), p[0][11:], [round(c, 3) for c in p[1]])
pan.rotation_euler = (math.radians(stow), 0, 0); scn.frame_set(0); vl.update()
# door parts vs the fuselage / frame / cabin through the swing (every 4 frames from 16)
FIX = [n for n in ("FUS_Body", "FUS_DoorFrameMain_L", "CAB_Liner", "CAB_Floor", "CAB_PartitionFwd") if bpy.data.objects.get(n)]
TF = {n: wb(n) for n in FIX}; R["swing"] = {}
for f in list(range(16, 101, 4))+[100]:
    scn.frame_set(f); vl.update()
    for d in ("DOOR_MainRails_L", "DOOR_MainRailsStowed_L", "DOOR_MainStairs_L", "DOOR_MainFlipStep_L"):
        o = bpy.data.objects[d]
        if min(o.matrix_world.to_scale()) < 0.01: continue
        td, Vd = wb(d)
        for n, (tf, Vf) in TF.items():
            ov = td.overlap(tf); k = len(ov)
            if k:
                pts = [Vd[0]]
                try:
                    o_ = bpy.data.objects[d]; dg = bpy.context.evaluated_depsgraph_get(); oe = o_.evaluated_get(dg); me = oe.to_mesh()
                    P_ = [oe.matrix_world @ me.polygons[i].center for i, j in ov[:200]]; oe.to_mesh_clear()
                    c = sum(P_, Vector())/len(P_); pts = [c]
                except Exception: pass
                R["swing"]["f%d %s|%s" % (f, d[4:], n)] = (k, [round(v, 3) for v in pts[0]])
scn.frame_set(0); vl.update()
R["swap_frame"] = bpy.data.objects["DOOR_Main_L"].get("rail_swap_deg")
# stowed-rail line (closed): BL at seat heights
rs = bpy.data.objects["DOOR_MainRailsStowed_L"]; tr, Vr = wb("DOOR_MainRailsStowed_L")
prof = {}
for wl in (2.0, 2.1, 2.2, 2.4, 2.8, 3.1):
    sel = [v for v in Vr if abs(v.z-wl) < 0.03 and v.y < 5.40]
    if sel: prof[wl] = [round(min(v.x for v in sel), 3), round(min(v.y for v in sel), 3)]
R["fwd_stowed_rail_minBL_minSTA_by_WL"] = prof
ts, Vs = wb("DOOR_MainStairs_L"); R["stairs_closed_bb"] = [[round(min(v[i] for v in Vs), 3) for i in range(3)], [round(max(v[i] for v in Vs), 3) for i in range(3)]]
for n in SEAT:
    t, V = wb(n); R[n+"_bb"] = [[round(min(v[i] for v in V), 3) for i in range(3)], [round(max(v[i] for v in V), 3) for i in range(3)]]
# renders
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
hide = [o for o in bpy.data.objects if o.name.startswith("CAB_Seat") or o.name in ("CAB_Bin_L",)]
hs = [(o, o.hide_render) for o in hide]
for o in hide: o.hide_render = True
done = []
for pose, ang in (("folded", stow), ("deployed", 0.0)):
    pan.rotation_euler = (math.radians(ang), 0, 0); vl.update()
    done.append(g['look']("fa11_%s_cabin" % pose, (0.10, 7.2, 3.05), (0.55, 5.05, 2.35), 24, clip=0.05))
    done.append(g['look']("fa11_%s_34" % pose, (-0.25, 6.1, 2.75), (0.55, 5.05, 2.25), 20, clip=0.05))
    # plan section looking down from WL 2.25 (cuts above the deployed pan)
    done.append(g['ortho']("fa11_%s_plan" % pose, (0.55, 5.35, 2.30), (0, 0, 0), 1.3, res=(1300, 1300), clip=0.02))
pan.rotation_euler = (math.radians(stow), 0, 0)
scn.frame_set(100); vl.update()
done.append(g['look']("fa11_open_from_door", (2.6, 5.9, 2.4), (0.6, 5.2, 2.2), 26, clip=0.05))
done.append(g['look']("fa11_open_cabin", (0.10, 7.2, 3.05), (0.70, 5.10, 2.30), 24, clip=0.05))
scn.frame_set(0); vl.update()
for o, h in hs: o.hide_render = h
R["renders"] = done
result = R
