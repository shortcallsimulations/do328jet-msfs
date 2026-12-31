# DO328JET - pass-4 check renders (tail junction / horn heaters / HT tip boots / landing lights / bay doors / fan)
import bpy, math
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
g = {'__name__': '__main__', 'SHOTS': []}; exec(open(SCR+"\\xd_render.py", encoding="utf-8").read(), g)
scn = bpy.context.scene; scn.frame_set(0); done = []
SHOTS = globals().get('SHOTS', ['tail', 'tip', 'horn', 'land', 'bays', 'fan'])
if 'tail' in SHOTS:
    done.append(g['look']("p4_dorsal_34L", (1.6, 16.6, 5.3), (0.0, 18.5, 4.55), 40, res=(1400, 1000)))
    done.append(g['ortho']("p4_dorsal_side", (6.0, 18.3, 4.6), (90, 0, 90), 1.6, res=(1400, 1000)))
if 'tip' in SHOTS:
    done.append(g['look']("p4_httip_front", (3.9, 19.6, 7.25), (3.1, 21.6, 7.08), 40, res=(1400, 1000)))
    done.append(g['look']("p4_httip_below", (3.6, 20.9, 6.3), (3.1, 21.6, 7.08), 40, res=(1400, 1000)))
    done.append(g['ortho']("p4_httip_top", (2.9, 21.7, 12.0), (0, 0, 0), 1.6, res=(1400, 1000)))
if 'horn' in SHOTS:
    done.append(g['look']("p4_rudderhorn", (1.4, 20.6, 8.1), (0.0, 21.85, 7.62), 40, res=(1400, 1000)))
if 'land' in SHOTS:
    done.append(g['look']("p4_land_L34", (2.6, 6.2, 1.25), (1.05, 8.75, 1.56), 30, res=(1400, 1000)))
    done.append(g['look']("p4_land_Lbeam", (1.30, 6.5, 1.25), (1.10, 8.75, 1.55), 25, res=(1400, 1000)))
    done.append(g['look']("p4_land_R34", (-2.6, 6.2, 1.25), (-1.05, 8.75, 1.56), 30, res=(1400, 1000)))
if 'bays' in SHOTS:
    done.append(g['look']("p4_hydA", (2.6, 11.5, 0.9), (1.2, 11.5, 1.52), 30, res=(1200, 1000)))
    done.append(g['look']("p4_belly", (0.0, 11.5, -1.2), (0.0, 11.5, 1.0), 40, res=(1400, 1000)))
if 'fan' in SHOTS:
    done.append(g['look']("p4_fan_L", (3.556, 5.0, 2.95), (3.556, 7.8, 2.9), 30, res=(1200, 1000)))
result = {"done": done}
