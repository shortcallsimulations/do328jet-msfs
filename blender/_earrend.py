# DO328JET - glareshield ear pass: diagnostic / comparison renders (exec'd from execute_blender_code; schedules _camrend on a timer).
# VIEWS: list of (name, C, target, f, W, H) in the REGISTERED airframe frame, plus the two photo cameras (panel frame, lifted by reg_dz).
import bpy, json, math
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
TAG = globals().get('TAG', 'e0'); PHOTOS = globals().get('PHOTOS', True); VIEWS = globals().get('VIEWS', [])
def look(C, T, f, W, H, name):
    C = Vector(C); z = (Vector(T)-C).normalized(); x = z.cross(Vector((0, 0, 1))).normalized(); y = z.cross(x)
    return {'name': name, 'R': [list(x), list(y), list(z)], 'C': list(C), 'f': f, 'W': W, 'H': H}
CAMS = [look(*v[1:], v[0].replace('%', TAG)) for v in VIEWS]
if PHOTOS:
    for c in json.load(open(SCR+r"\cams_reg.json")):
        c2 = dict(c); c2['name'] = c['name'].replace('reg_', TAG+'_'); c2['C'] = [c['C'][0], c['C'][1], c['C'][2]+0.115]; CAMS.append(c2)
def _go():
    g = {'CAMS': CAMS, 'EXPOSURE': globals().get('EXPOSURE', -1.3)}; exec(open(SCR+r"\_camrend.py", encoding='utf-8').read(), g); g['_run'](); return None
bpy.app.timers.register(_go, first_interval=0.3)
