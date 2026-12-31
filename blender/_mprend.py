# DO328JET - main panel v2 / glareshield v4 check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
cam = g['cam']; scn = bpy.context.scene
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
P0 = Vector(KG['PANEL_P0']); TL = math.radians(KG['PANEL_TILT'])
EX = Vector((1, 0, 0)); PV = Vector((0, -math.sin(TL), math.cos(TL))); PN = Vector((0, math.cos(TL), math.sin(TL)))
def pp(u, v, d=0.0): return P0+u*EX+v*PV+d*PN
SHOTS = globals().get('SHOTS', ['front'])
HIDE = globals().get('HIDE', ("CKPT_Yoke", "CKPT_Column"))
saved = []
for o in bpy.data.objects:
    if o.name.startswith(tuple(HIDE)): saved.append((o, o.hide_render)); o.hide_render = True
def panel_cam(name, u, v, w_m, res, dist=1.2, persp=None, clip=None):
    loc = pp(u, v, dist); fwd = -PN; up = PV; rt = fwd.cross(up)
    R = Matrix((rt, up, -fwd)).transposed()
    if persp:
        cam.data.type = 'PERSP'; cam.data.lens = persp; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    else:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = w_m
    cam.data.clip_start = clip if clip else max(0.05, dist-0.42); cam.data.clip_end = 50; cam.location = loc; cam.rotation_mode = 'XYZ'; cam.rotation_euler = R.to_euler()
    return g['_go'](name, res)
done = []
K = 0.8481
if 'front' in SHOTS:      # same framing as rect_panel.png (u_A +-0.70, v_A -0.30..0.22 at 2.5 px/mm) -> half size
    done.append(panel_cam("mp_front", 0.0, (0.22-0.30)/2*K, 1.40*K, (1750, 650), dist=1.5))
if 'wings' in SHOTS:
    done.append(g['look']("mp_wing_L", (-0.10, 4.25, 2.66), (0.62, 3.25, 2.56), 30, clip=0.05))
if 'view' in SHOTS:       # roughly the UHQ viewpoint
    done.append(g['look']("mp_view", (0.0, 4.35, 2.72), (0.0, 3.20, 2.60), 14, res=(1800, 1180), clip=0.05))
if 'gear' in SHOTS:
    done.append(panel_cam("mp_gear", -0.139, 0.0, 0.30, (1000, 1000), dist=0.6))
if 'du' in SHOTS:
    done.append(panel_cam("mp_du", 0.20, 0.0, 0.42, (1400, 1000), dist=0.6))
if 'glare' in SHOTS:
    done.append(g['look']("mp_glare", (0.0, 4.05, 2.70), (0.0, 3.35, 2.76), 24, res=(1800, 900), clip=0.05))
if 'chrono' in SHOTS:
    done.append(g['look']("mp_chrono", (0.18, 3.75, 2.74), (0.30, 3.39, 2.77), 35, res=(1400, 900), clip=0.05))
if 'doc' in SHOTS:        # UHQ-like view of the LH wall: document niche + tiller
    done.append(g['look']("mp_doc", (0.05, 4.30, 2.78), (0.92, 3.62, 2.42), 34, res=(1400, 1000), clip=0.05))
if 'tiller' in SHOTS:
    done.append(g['look']("mp_tiller", (0.55, 3.95, 2.70), (0.88, 3.48, 2.43), 32, res=(1200, 1000), clip=0.05))
if 'side' in SHOTS:       # section at BL 0.30 from the left: glareshield / panel / yoke relation
    done.append(g['ortho']("mp_side", (1.5, 3.30, 2.65), (90, 0, 90), 0.9, res=(1400, 1000), clip=1.20))
for o, h in saved: o.hide_render = h
result = {"done": done}
