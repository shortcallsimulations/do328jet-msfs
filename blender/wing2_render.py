# DO328JET - wing pass (v12) check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g); look, ortho = g['look'], g['ortho']
SHOTS = globals().get('SHOTS', []); done = []; vl = bpy.context.view_layer
door = bpy.data.objects.get("DOOR_Refuel_R")
def door_set(f):
    if door: door.rotation_euler.x = door["rest_rot_x"]+math.radians(door["open_deg"])*f; vl.update()
if 'ref_closed' in SHOTS: done.append(look("w2_refuel_closed", (-5.75, 8.55, 3.05), (-6.46, 9.60, 3.78), 55, clip=0.01))
if 'ref_open' in SHOTS:
    door_set(1.0); done.append(look("w2_refuel_open", (-5.75, 8.55, 3.05), (-6.46, 9.60, 3.78), 55, clip=0.01)); door_set(0.0)
if 'ref_wide' in SHOTS: done.append(look("w2_refuel_wide", (-9.6, 7.0, 2.2), (-6.6, 9.7, 3.75), 35, clip=0.01))
if 'ref_open2' in SHOTS:
    door_set(1.0); done.append(look("w2_refuel_open2", (-7.3, 9.15, 3.05), (-6.59, 9.62, 3.74), 50, clip=0.005)); door_set(0.0)
if 'ail_R' in SHOTS: done.append(look("w2_ail_R", (-6.2, 12.2, 2.7), (-7.1, 10.95, 3.72), 40, clip=0.01))
if 'ail_L' in SHOTS: done.append(look("w2_ail_L", (6.2, 12.2, 2.7), (7.1, 10.95, 3.72), 40, clip=0.01))
if 'ail_defl' in SHOTS:
    a = bpy.data.objects.get("WING_Aileron_R"); r0 = a.rotation_euler.copy()
    for deg, nm in ((30.0, "up"), (-25.0, "dn")):
        a.rotation_euler = r0; a.rotation_euler.rotate_axis('X', math.radians(deg)); vl.update()
        done.append(look("w2_ail_R_"+nm, (-5.6, 11.4, 3.35), (-7.1, 10.95, 3.72), 45, clip=0.01))
    a.rotation_euler = r0; vl.update()
if 'front_below' in SHOTS: done.append(look("w2_front_below", (0.6, -38.0, -6.5), (0.0, 10.6, 3.6), 120, res=(1919, 1091)))
result = {"done": done}
