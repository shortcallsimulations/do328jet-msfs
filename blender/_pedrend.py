# DO328JET - centre pedestal v2 check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
cam = g['cam']; scn = bpy.context.scene
SHOTS = globals().get('SHOTS', ['view'])
HIDE = globals().get('HIDE', ("CKPT_Yoke", "CKPT_Column", "CKPT_Seat"))
saved = []
for o in bpy.data.objects:
    if o.name.startswith(tuple(HIDE)): saved.append((o, o.hide_render)); o.hide_render = True
done = []
if 'view' in SHOTS:       # captain-ish eye point, whole pedestal
    done.append(g['look']("ped_view", (0.25, 4.10, 2.95), (0.0, 3.55, 2.25), 24, res=(1500, 1500), clip=0.05))
if 'quad' in SHOTS:       # quadrant close-up from above / aft
    done.append(g['look']("ped_quad", (0.0, 3.95, 2.62), (0.0, 3.52, 2.24), 30, res=(1600, 1200), clip=0.05))
if 'front' in SHOTS:      # face-on to the 35.8 deg front face
    a = math.radians(35.75); c = Vector((0.0, 3.19+0.15*math.cos(a), 2.41-0.15*math.sin(a))); n = Vector((0.0, math.sin(a), math.cos(a)))
    done.append(g['look']("ped_front", tuple(c+n*0.9), tuple(c), 30, res=(1600, 1200), clip=0.3))
if 'aft' in SHOTS:        # aft panels from above
    done.append(g['look']("ped_aft", (0.0, 4.05, 2.62), (0.0, 3.76, 2.13), 30, res=(1400, 1200), clip=0.05))
if 'side' in SHOTS:       # LH side, only BL < 0.26 (pedestal profile against the panel, hump and floor)
    done.append(g['ortho']("ped_side", (1.5, 3.55, 2.30), (90, 0, 90), 1.10, res=(1600, 1000), clip=1.24))
if 'levers' in SHOTS:     # power levers / gust lock / flap from the RH side, low
    done.append(g['look']("ped_levers", (-0.45, 3.75, 2.40), (0.0, 3.52, 2.27), 32, res=(1600, 1100), clip=0.05))
for o, h in saved: o.hide_render = h
result = {"done": done}
