# DO328JET - fuselage pass 2 check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math, os
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g); look, ortho = g['look'], g['ortho']
glass = [o for o in bpy.data.objects if o.name.startswith("BAY_") and o.name.endswith(("_Glass", "SightGlass"))]
for o in glass: o.hide_render = True
SHOTS = globals().get('SHOTS', []); done = []
pan = bpy.data.objects.get("PANEL_BrakeBay")
if 'belly_L' in SHOTS: done.append(ortho("f2_belly_L", (6.0, 10.85, 1.55), (90, 0, 90), 6.8, res=(1900, 800)))
if 'belly_R' in SHOTS: done.append(ortho("f2_belly_R", (-6.0, 10.85, 1.55), (90, 0, -90), 6.8, res=(1900, 800)))
if 'belly_B' in SHOTS: done.append(ortho("f2_belly_B", (0.0, 10.85, -4.0), (180, 0, 180), 7.0, res=(1900, 1000)))
if 'brake_closed' in SHOTS: done.append(look("f2_brake_closed", (-0.55, 12.15, 0.25), (0.0, 11.45, 1.10), 24))
if 'brake_open' in SHOTS:
    if pan: pan.hide_render = True
    done.append(look("f2_brake_open", (-0.55, 12.15, 0.25), (0.0, 11.45, 1.10), 24))
    if pan: pan.hide_render = False
if 'acl' in SHOTS: done.append(look("f2_acl", (0.35, 10.75, 0.55), (0.0, 11.22, 1.0), 38, clip=0.005))
if 'ecs_L' in SHOTS: done.append(look("f2_ecs_L", (1.65, 7.55, 3.95), (0.76, 8.12, 3.77), 45, clip=0.005))
if 'ecs_R' in SHOTS: done.append(look("f2_ecs_R", (-1.65, 7.55, 3.95), (-0.76, 8.12, 3.77), 45, clip=0.005))
if 'top_L34' in SHOTS: done.append(look("f2_top_L34", (4.2, 2.8, 5.6), (0.0, 6.6, 3.8), 30))
if 'top_side' in SHOTS: done.append(ortho("f2_top_side", (6.0, 6.6, 3.6), (90, 0, 90), 6.0, res=(1900, 700)))
if 'mlg_roof' in SHOTS: done.append(look("f2_mlg_roof", (1.05, 9.6, 0.55), (0.75, 10.6, 1.45), 22, clip=0.01))
if 'panels_L' in SHOTS: done.append(look("f2_panels_L", (2.2, 9.0, 0.9), (1.05, 9.5, 1.55), 30, clip=0.005))
if 'mlg_stowed' in SHOTS:                                         # gear up (shock extended), doors left open to see in
    vl = bpy.context.view_layer; leg = bpy.data.objects['MLG_Leg_L']; ta = bpy.data.objects['MLG_TrailingArm_L']
    r0 = leg.rotation_euler.copy(); t0 = ta.rotation_euler.copy()
    ta.rotation_euler.x = t0.x-math.radians(18.0); leg.rotation_euler.y = r0.y+math.radians(90.0); vl.update()
    done.append(look("f2_mlg_stowed", (1.75, 9.45, 0.70), (0.55, 10.70, 1.50), 24, clip=0.01))
    done.append(look("f2_mlg_stowed_aft", (1.55, 11.60, 0.85), (0.50, 10.65, 1.52), 24, clip=0.01))
    leg.rotation_euler = r0; ta.rotation_euler = t0; vl.update()
for o in glass: o.hide_render = False
result = {"done": done}
