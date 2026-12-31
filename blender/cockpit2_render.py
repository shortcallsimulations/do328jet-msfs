# DO328JET - cockpit pass 2 check renders (Workbench).  exec() after build_cockpit2.py; SHOTS = [...] picks presets.
import bpy, math
from mathutils import Euler
SCR = r"C:\dev\do328jet\blender"
g = {'SHOTS': []}; exec(open(SCR+r"\xd_render.py", encoding="utf-8").read(), g); look = g['look']; cam = g['cam']
scn = bpy.context.scene; SHOTS = globals().get('SHOTS', []); done = []
def at(f): scn.frame_set(f); bpy.context.view_layer.update()
_h = {}
for n in ("GLASS_Cockpit",):
    o = bpy.data.objects.get(n)
    if o: _h[n] = o.hide_render; o.hide_render = True
def persp(name, loc, rot_deg, lens, res=(1600, 1000), clip=0.01):
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start = clip; cam.data.clip_end = 100
    cam.location = loc; cam.rotation_mode = 'XYZ'; cam.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    return g['_go'](name, res)
at(0)
if 'entrance' in SHOTS:
    done.append(look("ck2_entrance", (-0.02, 4.90, 3.22), (0.0, 3.40, 2.45), 16, clip=0.01))
if 'sides' in SHOTS:
    done.append(look("ck2_side_L", (-0.28, 4.25, 2.98), (0.95, 3.95, 2.50), 18, clip=0.01))
    done.append(look("ck2_side_R", (0.28, 4.25, 2.98), (-0.95, 3.95, 2.50), 18, clip=0.01))
    done.append(look("ck2_tiller", (0.52, 3.78, 2.78), (0.88, 3.46, 2.45), 28, clip=0.01))
if 'seats' in SHOTS:
    done.append(look("ck2_seats_aft", (0.0, 4.70, 3.18), (0.0, 3.80, 2.40), 20, clip=0.01))
    done.append(look("ck2_seat_L34", (-0.15, 3.30, 2.80), (0.50, 3.85, 2.55), 24, clip=0.01))
if 'observer' in SHOTS:
    for f in (0, 50, 100):
        at(f); done.append(look("ck2_obs_%03d" % f, (-0.12, 5.55, 2.95), (0.10, 4.70, 2.25), 22, clip=0.01))
    at(0)
if 'step' in SHOTS:
    at(0); done.append(look("ck2_step_000", (-0.05, 5.05, 2.50), (0.0, 4.20, 1.90), 24, clip=0.01))
    at(100); done.append(look("ck2_step_100", (-0.22, 4.80, 2.40), (0.0, 4.25, 1.82), 22, clip=0.01))   # camera inside the passage
    at(0)
if 'overhead' in SHOTS:
    done.append(look("ck2_ovh_aft", (0.0, 3.65, 2.95), (0.0, 4.05, 3.55), 18, clip=0.01))
    done.append(look("ck2_post", (0.0, 3.80, 2.98), (0.0, 3.20, 3.12), 28, clip=0.01))
if 'photo' in SHOTS:   # camera solved on "cockpit.jpg" (see ck_render.py)
    done.append(persp("ck2_photo1", (0.0, 4.553, 3.259), (90-31.1, 0, 180), 630/1220*36, res=(1220, 806)))
if 'svcdoor' in SHOTS:
    for f in (0, 100):
        at(f); done.append(look("ck2_svcdoor_%03d" % f, (0.05, 14.45, 3.20), (-0.95, 14.10, 2.55), 22, clip=0.01))
    at(0); done.append(look("ck2_svclining", (-0.30, 14.30, 2.75), (-1.10, 14.08, 2.55), 20, clip=0.01))
    done.append(look("ck2_svcphoto", (0.10, 14.45, 3.26), (-0.50, 13.70, 2.76), 16, clip=0.02))   # = c2_ph_galley (the author's photo)
    at(100); done.append(look("ck2_svc_open_out", (-3.2, 15.6, 2.9), (-1.2, 14.45, 2.5), 30, clip=0.05)); at(0)
if 'visor' in SHOTS:
    done.append(look("ck2_visor_L", (0.40, 3.92, 3.00), (0.66, 3.58, 3.07), 26, clip=0.01))
    done.append(look("ck2_visor_C", (0.40, 3.92, 3.00), (0.10, 3.20, 3.12), 26, clip=0.01))
    done.append(look("ck2_visor_R", (-0.40, 3.92, 3.00), (-0.66, 3.58, 3.07), 26, clip=0.01))
    done.append(look("ck2_pilotview", (0.45, 3.95, 3.00), (0.30, 2.90, 2.80), 18, clip=0.01))   # ~ photo 'cockpit pilot view'
if 'console' in SHOTS:
    done.append(look("ck2_console_fwd", (0.62, 3.80, 2.75), (0.92, 3.40, 2.42), 24, clip=0.01))
for n, v in _h.items(): bpy.data.objects[n].hide_render = v
at(0)
result = {"done": done}
