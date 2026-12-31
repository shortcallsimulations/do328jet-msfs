# DO328JET - v0.57 night check (the author: 'Can I see a night render? To make sure we didn't break the lights').  Night renders through
# _nightrend.py with the cockpit lights at their sim lightdefs, plus a numeric check that the glareshield flood lightdefs
# (msfs/positions.py, systems.cfg lightdef.13-16) still sit on the lamps the scene has now.
# Interactive:  exec with TAG ('n57') -> timer.   Background (the pre-glareshield-v7 backup .blend, 'before'):
#   blender -b <file> --python _night57.py -- TAG=n56          (renders directly, no timer)
# Frame: the panel group's registration offset is read from the scene (CKPT_Panel['reg_dz'], 0 in files from before _register.py);
# the cameras follow the panel (CAM_DZ = reg_dz - 0.115) so both versions are framed alike relative to the panel, as the v0.57
# cameras.cfg keeps the crew views relative to it.
import bpy, json, math, os, sys
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []) if '=' in a)
TAG = globals().get('TAG', ARGS.get('TAG', 'n57'))
pan = bpy.data.objects.get('CKPT_Panel'); REG = float(pan.get('reg_dz', 0.0)) if pan else 0.0
CAM_DZ = REG-0.115
def look(C, T, f, W, H, name):
    C = Vector(C)+Vector((0, 0, CAM_DZ)); T = Vector(T)+Vector((0, 0, CAM_DZ))
    z = (T-C).normalized(); x = z.cross(Vector((0, 0, 1))).normalized(); y = z.cross(x)
    return {'name': name, 'R': [list(x), list(y), list(z)], 'C': list(C), 'f': f, 'W': W, 'H': H}
# registered (v0.57) frame; LH = +x
CAMS = [look((0.0, 4.30, 3.02), (0.0, 3.20, 2.66), 900, 1600, 1000, TAG+'_panel'),
        look((0.0, 4.80, 3.17), (0.0, 3.30, 2.62), 760, 1600, 1000, TAG+'_wide'),
        look((-0.436, 4.15, 3.115), (-0.62, 3.28, 2.74), 1000, 1600, 1000, TAG+'_foend'),
        look((0.436, 4.15, 3.115), (0.62, 3.28, 2.74), 1000, 1600, 1000, TAG+'_cptend')]
def rot_dir(rot):
    pt, _, hd = [math.radians(float(v)) for v in rot.split(',')]
    return Vector((math.sin(hd)*math.cos(pt), -math.cos(hd)*math.cos(pt), math.sin(pt)))
WARM = (1.0, 0.78, 0.50)
# glareshield floods: at this scene's lamps (GS_UnderLights lens islands), aimed as build_ckptlights does (targets in the panel frame
# + the registration) - i.e. what positions.py / systems.cfg were generated from in each version
SPOTS = []; FL = {}
gl = bpy.data.objects.get('GS_UnderLights')
if gl:
    Mg = gl.matrix_world; isl = {}
    for p in gl.data.polygons:
        if gl.data.materials[p.material_index].name != 'M_GS_FloodLens': continue
        c = Mg @ p.center; isl.setdefault((1 if c.x > 0 else -1, abs(c.x) > 0.3), []).append(c)
    for (s, outer), cs in sorted(isl.items()):
        c = sum(cs, Vector())/len(cs)+Vector((0, 0, -0.006))
        tgt = (Vector((s*0.56, 3.16, 2.40)) if outer else Vector((s*0.13, 3.17, 2.42)))+Vector((0, 0, REG))
        FL[('L' if s > 0 else 'R')+('o' if outer else 'i')] = (c, tgt)
        SPOTS.append({'p': tuple(c), 'aim': tuple(tgt), 'w': 2.5, 'col': WARM, 'size': 100, 'blend': 0.8})
# overhead / sidewall lights are airframe parts (not registered): straight from positions.py
for p, rot, w, size in (((-0.004, 3.693, 3.316), '-76,0,179', 8.0, 70), ((0.981, 3.566, 2.593), '-52,0,-177', 3.0, 110),
                        ((-0.981, 3.566, 2.593), '-52,0,177', 3.0, 110)):
    P = Vector(p); SPOTS.append({'p': p, 'aim': tuple(P+rot_dir(rot)), 'w': w, 'col': WARM, 'size': size, 'blend': 0.7})
# check against the deployed v0.57 lightdefs (positions.py p = STA, BL, WL; rot pitch,0,heading)
CFG57 = {'Lo': ((3.350, 0.390, 2.825), '-51,0,42'), 'Ro': ((3.350, -0.390, 2.825), '-51,0,-42'),
         'Li': ((3.221, 0.152, 2.803), '-78,0,-23'), 'Ri': ((3.221, -0.152, 2.803), '-78,0,23')}
CHK = {'reg_dz': REG, 'floods': {}}
for k, (c, tgt) in FL.items():
    q, rot = CFG57[k]; P = Vector((q[1], q[0], q[2])); d = (tgt-c).normalized()
    CHK['floods'][k] = {'lamp': [round(v, 3) for v in c], 'cfg57_mm': round((P-c).length*1000, 1),
                        'aim_vs_cfg57_deg': round(math.degrees(d.angle(rot_dir(rot))), 1)}
lit = bpy.data.objects.get('GS_FloodLens_Lit')
if lit and gl:
    a = sum((lit.matrix_world @ v.co for v in lit.data.vertices), Vector())/max(1, len(lit.data.vertices))
    b = [Mg @ p.center for p in gl.data.polygons if gl.data.materials[p.material_index].name == 'M_GS_FloodLens']
    CHK['lit_twin_offset_mm'] = round((a-sum(b, Vector())/len(b)).length*1000, 1) if b else None
    CHK['lit_twin_reg_dz'] = lit.get('reg_dz'); CHK['lens_reg_dz'] = gl.get('reg_dz')
json.dump(CHK, open(SCR+r"\_night57_%s.json" % TAG, 'w'))
LIT = ['GS_FloodLens_Lit', 'OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit', 'CKPT_ConsLt_L_Lit', 'CKPT_ConsLt_R_Lit']
g = {'CAMS': CAMS, 'SPOTS': SPOTS, 'LIT_KEEP': LIT, 'EXPOSURE': globals().get('EXPOSURE', ARGS.get('EXPOSURE', 0.0))}
g['EXPOSURE'] = float(g['EXPOSURE'])
src = open(SCR+r"\_nightrend.py", encoding='utf-8').read().replace('bpy.app.timers.register(_run, first_interval=0.3)', '')
src = src.replace(r'OUT = SCR+r"\_nightrend_result.json"', r'OUT = SCR+r"\_nightrend_%s.json"' % TAG)
exec(src, g)
if bpy.app.background: g['_run']()
else: bpy.app.timers.register(g['_run'], first_interval=0.3)
