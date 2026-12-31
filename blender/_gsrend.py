# DO328JET - glareshield / pillars / compass check renders (Workbench).  exec() with SHOTS = [...]
import bpy, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
SHOTS = globals().get('SHOTS', ['front'])
PFX = globals().get('PFX', 'gs')
scn = bpy.context.scene; done = []; cam = g['cam']; scn.frame_set(0)
def lk(name, loc, tgt, lens, up=(0, 0, 1), res=(1600, 1000)):
    loc = Vector(loc); tgt = Vector(tgt); fwd = (tgt-loc).normalized(); U = Vector(up)
    upv = (U-fwd*U.dot(fwd)).normalized(); rt = fwd.cross(upv)
    R = Matrix((rt, upv, -fwd)).transposed()
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start = 0.01; cam.data.clip_end = 200; cam.location = loc; cam.rotation_mode = 'XYZ'; cam.rotation_euler = R.to_euler()
    return g['_go'](PFX+"_"+name, res)
hidden = []
def hide(pred):
    for o in bpy.data.objects:
        if pred(o.name) and not o.hide_render: o.hide_render = True; hidden.append(o)
if 'front' in SHOTS:     # straight on, between the seats (as 'panel.jpg')
    hide(lambda n: n.startswith(("CKPT_Seat", "CKPT_Yoke", "CKPT_Column")))
    done.append(lk("front", (0.0, 4.25, 2.95), (0.0, 3.25, 2.85), 30))
if 'gs' in SHOTS:        # glareshield close
    done.append(lk("glare", (0.0, 3.75, 3.02), (0.0, 3.20, 2.84), 30))
if 'gsL' in SHOTS:
    done.append(lk("glareL", (0.10, 3.62, 2.98), (0.40, 3.28, 2.84), 30))
if 'tipL' in SHOTS:       # LH glareshield end from low between the seats (as the left edge of 'panel.jpg')
    done.append(lk("tipL", (0.15, 4.05, 2.68), (0.62, 3.36, 2.78), 30))
if 'compass' in SHOTS:
    done.append(lk("compass", (0.10, 3.62, 3.00), (0.0, 3.29, 3.17), 32))
if 'pillarL' in SHOTS:   # captain's eye towards the LH A-post
    done.append(lk("pillarL", (0.50, 3.95, 2.98), (0.80, 3.30, 2.95), 26))
if 'pilot' in SHOTS:
    done.append(lk("pilot", (0.50, 3.95, 2.98), (0.05, 3.20, 2.95), 22))
if 'out' in SHOTS:       # from outside through the windshield (pillars from the front)
    hide(lambda n: n.startswith(("GLASS_", "FUS_Wiper")))
    done.append(lk("outside", (0.0, 2.20, 3.30), (0.0, 3.40, 3.00), 24))
if 'fgp' in SHOTS:
    done.append(lk("fgp", (0.02, 3.52, 2.92), (0.0, 3.17, 2.825), 34))
if 'lc60' in SHOTS:
    done.append(lk("lc60", (0.25, 3.40, 2.86), (0.356, 3.255, 2.819), 40))
if 'compass2' in SHOTS:
    done.append(lk("compass2", (0.06, 3.52, 3.10), (0.0, 3.27, 3.17), 40))
if 'efbL' in SHOTS:
    done.append(lk("efbL", (0.40, 3.80, 2.98), (0.92, 3.58, 2.82), 30))
if 'efbL2' in SHOTS:
    done.append(lk("efbL2", (0.62, 3.90, 2.80), (0.98, 3.60, 2.86), 34))
if 'brow' in SHOTS:       # captain's seat, close, as the author's rim photo
    done.append(lk("brow", (0.47, 3.70, 2.86), (0.20, 3.28, 2.80), 26))
if 'side' in SHOTS:       # section-ish side view of the glareshield profile at BL 0.10
    done.append(lk("gside", (1.00, 3.30, 2.86), (0.10, 3.30, 2.84), 30))
for o in hidden: o.hide_render = False
result = {"done": done}
