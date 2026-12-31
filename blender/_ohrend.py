# DO328JET - overhead pass check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
from mathutils import Vector, Euler
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
SHOTS = globals().get('SHOTS', ['side', 'eye', 'face', 'up'])
scn = bpy.context.scene; done = []; cam = g['cam']
scn.frame_set(0)
def hide_set(names_pred, val):
    out = []
    for o in bpy.data.objects:
        if names_pred(o.name): out.append((o, o.hide_render)); o.hide_render = val
    return out
if 'side' in SHOTS:      # section view at the centre line from the left (cut at BL +0.02)
    hs = hide_set(lambda n: n.startswith(("FUS_", "EXT", "NOSE_", "WING", "ENG", "CKPT_Seat", "CKPT_Rack", "CKPT_Observer")), True)
    done.append(g['ortho']("oh_side", (1.5, 3.65, 3.05), (90, 0, 90), 1.4, res=(1600, 1200), clip=1.48))
    for o, h in hs: o.hide_render = h
if 'side2' in SHOTS:     # section at BL +0.25
    hs = hide_set(lambda n: n.startswith(("FUS_", "EXT", "NOSE_", "WING", "ENG", "CKPT_Seat", "CKPT_Rack", "CKPT_Observer")), True)
    done.append(g['ortho']("oh_side_bl25", (1.5, 3.65, 3.05), (90, 0, 90), 1.4, res=(1600, 1200), clip=1.25))
    for o, h in hs: o.hide_render = h
if 'eye' in SHOTS:       # captain's eye looking up-forward-inboard
    done.append(g['look']("oh_eye_L", (0.50, 3.94, 3.08), (0.0, 3.55, 3.30), 18, clip=0.05))
if 'up' in SHOTS:        # from between the seats looking up (as 'overhead panel.jpg')
    done.append(g['look']("oh_up", (0.0, 4.35, 2.55), (0.0, 3.60, 3.35), 22, clip=0.05))
if 'efb' in SHOTS:       # observer-seat view as 'cockpit_efb_mounts'
    done.append(g['look']("oh_efb_obs", (0.0, 4.75, 3.05), (0.0, 3.10, 2.55), 16, clip=0.05))
    done.append(g['look']("oh_efb_L", (0.30, 4.15, 2.95), (0.90, 3.60, 2.75), 30, clip=0.05))
    done.append(g['look']("oh_efb_pilot", (0.50, 3.94, 3.08), (0.90, 3.55, 2.80), 40, clip=0.05))
    done.append(g['look']("oh_efb_fo", (-0.50, 3.94, 3.08), (-0.90, 3.55, 2.80), 40, clip=0.05))
if 'face' in SHOTS:      # straight at the aft face
    a = bpy.data.objects["OH_ELEC_Panel"]; n = a.matrix_world.to_3x3() @ Vector((0, 0, 1)); c = Vector((0.0, 3.76, 3.33))
    loc = c+n*1.2; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.78; cam.location = loc
    cam.rotation_mode = 'XYZ'; cam.rotation_euler = (-n).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_start = 0.5
    scn.render.resolution_x, scn.render.resolution_y = 1100, 1600
    import os; scn.render.filepath = os.path.join(g['OUT'], "oh_face.png"); bpy.ops.render.render(write_still=True); done.append(scn.render.filepath)
result = {"done": done}
