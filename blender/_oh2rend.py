# DO328JET - overhead v2 check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
from mathutils import Vector, Euler
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
SHOTS = globals().get('SHOTS', ['side'])
scn = bpy.context.scene; done = []; cam = g['cam']
scn.frame_set(0)
def hide_set(pred, val):
    out = []
    for o in bpy.data.objects:
        if pred(o.name): out.append((o, o.hide_render)); o.hide_render = val
    return out
SEC = lambda n: n.startswith(("FUS_", "EXT", "NOSE_", "WING", "ENG", "CKPT_Seat", "CKPT_Rack", "CKPT_Observer", "CAB_"))
def frame_of(n):
    o = bpy.data.objects[n]; M = o.matrix_world; return M.translation.copy(), M.to_3x3() @ Vector((1, 0, 0)), M.to_3x3() @ Vector((0, 1, 0)), M.to_3x3() @ Vector((0, 0, 1))
def close(name, panel, dx=0.0, dy=0.0, dist=0.30, ox=0.0, oy=-0.10, lens=50, res=(1600, 1000)):
    """camera on the panel's out-normal, image up = up-panel (aft), as the pilots read it"""
    c, X, Y, Z = frame_of(panel); tgt = c+X*dx+Y*dy
    loc = tgt+Z*dist+X*ox+Y*oy
    fwd = (tgt-loc).normalized(); up = (Y-fwd*Y.dot(fwd)).normalized(); rt = fwd.cross(up)
    from mathutils import Matrix
    R = Matrix((rt, up, -fwd)).transposed()
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start = 0.01; cam.data.clip_end = 200; cam.location = loc; cam.rotation_mode = 'XYZ'
    cam.rotation_euler = R.to_euler(); return g['_go'](name, res)
POSE = globals().get('POSE', {})
_saved = {}
for n, (prop, val) in POSE.items():
    o = bpy.data.objects.get(n)
    if o is None: continue
    _saved[n] = (o.location.copy(), o.rotation_euler.copy())
    if prop == 'lz': o.location = o.location+(o.matrix_basis.to_3x3() @ Vector((0, 0, val)))
    elif prop in ('rx', 'ry', 'rz'):
        e = o.rotation_euler.copy(); e['xyz'.index(prop[1])] += math.radians(val); o.rotation_euler = e
bpy.context.view_layer.update()
if 'side' in SHOTS:      # centre-line section from the left
    hs = hide_set(SEC, True)
    done.append(g['ortho']("oh2_side", (1.5, 3.75, 3.30), (90, 0, 90), 1.25, res=(1600, 1000), clip=1.48))
    for o, h in hs: o.hide_render = h
if 'side_edge' in SHOTS: # section at BL +0.285 (just inside the LH console wall)
    hs = hide_set(SEC, True)
    done.append(g['ortho']("oh2_side_edge", (1.5, 3.75, 3.30), (90, 0, 90), 1.25, res=(1600, 1000), clip=1.215))
    for o, h in hs: o.hide_render = h
if 'door' in SHOTS:      # standing at the cockpit door (as 'sitting sideways in cockpit')
    done.append(g['look']("oh2_door", (0.12, 5.05, 2.90), (0.0, 3.45, 3.12), 28, clip=0.05))
if 'pilot' in SHOTS:     # captain's eye
    done.append(g['look']("oh2_pilot", (0.50, 3.95, 2.98), (0.0, 3.55, 3.28), 20, clip=0.05))
if 'up' in SHOTS:        # from below between the seats (as 'overhead panel.jpg')
    done.append(g['look']("oh2_up", (0.0, 3.98, 2.62), (0.0, 3.66, 3.36), 16, clip=0.05))
if 'mx' in SHOTS:        # low from the cockpit entrance (as 'cockpit mx')
    done.append(g['look']("oh2_mx", (-0.02, 5.25, 2.15), (0.0, 3.40, 3.05), 30, clip=0.05))
if 'fire' in SHOTS:
    done.append(close("oh2_c_fire", "OH_FIRE_Panel", dist=0.26, oy=-0.12, ox=0.05, lens=40))
if 'fwd' in SHOTS:
    done.append(close("oh2_c_fwd", "OH_ENGLT_Panel", dist=0.30, oy=-0.10, lens=32))
if 'press' in SHOTS:
    done.append(close("oh2_c_press", "OH_PRESS_Panel", dx=0.03, dist=0.25, oy=-0.10, ox=0.06, lens=40))
if 'oxy' in SHOTS:
    done.append(close("oh2_c_oxy", "OH_OXYECS_Panel", dy=0.06, dist=0.30, oy=-0.12, ox=-0.05, lens=40))
if 'elec' in SHOTS:
    done.append(close("oh2_c_elec", "OH_ELEC_Panel", dist=0.30, oy=-0.12, ox=0.05, lens=40))
if 'dim' in SHOTS:
    done.append(close("oh2_c_ldim", "OH_LDIM_Panel", dx=-0.02, dy=-0.06, dist=0.22, oy=-0.10, ox=0.08, lens=40))
if 'pose_fire' in SHOTS:
    done.append(close("oh2_pose_fire", "OH_FIRE_Panel", dx=0.10, dist=0.24, oy=-0.10, ox=0.10, lens=40))
if 'pose_oxy' in SHOTS:
    done.append(close("oh2_pose_oxy", "OH_OXYECS_Panel", dy=0.11, dist=0.20, oy=-0.10, ox=-0.08, lens=40))
if 'pose_fwd' in SHOTS:
    done.append(close("oh2_pose_fwd", "OH_ENGLT_Panel", dist=0.22, oy=-0.12, ox=0.10, lens=36))
if 'pose_dim' in SHOTS:
    done.append(close("oh2_pose_dim", "OH_LDIM_Panel", dx=-0.02, dy=0.0, dist=0.18, oy=-0.10, ox=0.06, lens=36))
for n, (loc, rot) in _saved.items():
    o = bpy.data.objects[n]; o.location = loc; o.rotation_euler = rot
bpy.context.view_layer.update()
result = {"done": done, "posed": list(_saved)}
