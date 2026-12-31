# DO328JET - service-bay check renders (Workbench). exec() with SHOTS = [...] ; uses xd_render.look/ortho; poses via bays_pose.py
import bpy, math, os
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g); look, ortho = g['look'], g['ortho']
def pose(**kw):
    exec(open(SCR+r"\bays_pose.py", encoding="utf-8").read(), {'POSE': kw})
glass = [o for o in bpy.data.objects if o.name.startswith("BAY_") and o.name.endswith(("_Glass", "SightGlass"))]
for o in glass: o.hide_render = True
def look_obj(name, out, dist, lens, off=(0, 0, 0), res=(1200, 900)):
    o = bpy.data.objects[name]; M = o.matrix_world; c = M.translation; n = M.col[2].xyz.normalized()
    return look(out, c+n*dist+Vector(off), c, lens, res=res, clip=0.005)
SHOTS = globals().get('SHOTS', []); done = []
ALL = dict(hyd_a=1, hyd_b=1, o2_bottle=1, o2_service=1, lp_air=1); NONE = {k: 0 for k in ALL}
if any(s.endswith('_open') or s.startswith('g_') for s in SHOTS): pose(**ALL)
if 'hydA_open' in SHOTS: done.append(look("bay_hydA_open", (2.35, 11.30, 1.42), (1.10, 11.50, 1.52), 26))
if 'hydB_open' in SHOTS: done.append(look("bay_hydB_open", (-2.35, 11.70, 1.42), (-1.10, 11.50, 1.52), 26))
if 'o2_open' in SHOTS: done.append(look("bay_o2_open", (-2.10, 12.05, 1.45), (-1.00, 12.45, 1.62), 26))
if 'svc_open' in SHOTS: done.append(look("bay_svc_open", (-1.70, 13.10, 1.60), (-1.02, 12.88, 1.64), 38))
if 'lp_open' in SHOTS: done.append(look("bay_lp_open", (-1.45, 8.95, 0.45), (-0.70, 9.36, 1.20), 26))
if 'hyd_top_open' in SHOTS: done.append(look("bay_hyd_top_open", (2.6, 11.9, 2.9), (1.2, 11.5, 1.6), 26))
if 'g_accA' in SHOTS: done.append(look_obj("BAY_HydA_GaugeA_Dial", "bay_g_accA", 0.16, 50))
if 'g_accB' in SHOTS: done.append(look_obj("BAY_HydB_GaugeB_Dial", "bay_g_accB", 0.22, 40, off=(0, 0.0, 0.0)))
if 'g_eyeA' in SHOTS: done.append(look_obj("BAY_HydA_SightEye", "bay_g_eyeA", 0.20, 50))
if 'g_o2' in SHOTS: done.append(look_obj("BAY_O2_Gauge1_Dial", "bay_g_o2", 0.18, 45, off=(0, -0.02, 0)))
if any(s.endswith('_closed') for s in SHOTS): pose(**NONE)
if 'L_closed' in SHOTS: done.append(ortho("bay_L_closed", (6.0, 11.4, 1.50), (90, 0, 90), 3.6, res=(1600, 900)))
if 'R_closed' in SHOTS: done.append(ortho("bay_R_closed", (-6.0, 11.9, 1.55), (90, 0, -90), 3.6, res=(1600, 900)))
if 'R34_closed' in SHOTS: done.append(look("bay_R34_closed", (-2.6, 13.6, 1.0), (-1.1, 12.0, 1.55), 26))
if 'B_closed' in SHOTS: done.append(look("bay_B_closed", (-1.2, 8.6, 0.0), (-0.70, 9.36, 1.10), 30))
for o in glass: o.hide_render = False
result = {"done": done}
