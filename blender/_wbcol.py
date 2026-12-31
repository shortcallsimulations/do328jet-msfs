# DO328JET - object-colour diagnostic renders around the RH glareshield end (exec with TAG, CAMSEL); restores object colours.
import json, bpy
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"; COLOR = globals().get('COLOR', 'OBJECT'); WORLD = globals().get('WORLD', (0.0, 1.0, 0.0)); TAG = globals().get('TAG', 'wb'); CAMSEL = globals().get('CAMSEL', ['front', 'uhq', 'low'])
COL = {'CKPT_GSEar_R': (1, 0.1, 0.1, 1), 'CKPT_GSEar_L': (1, 0.1, 0.1, 1), 'CKPT_Liner': (0.75, 0.7, 0.45, 1), 'CKPT_PanelWing_R': (0.2, 0.4, 1, 1),
       'CKPT_PanelWing_R_Fairing': (0.1, 0.9, 0.9, 1), 'CKPT_Panel': (0.3, 0.3, 0.8, 1), 'CKPT_GS_Soffit': (1, 0.6, 0, 1), 'CKPT_Glareshield': (0.25, 0.25, 0.3, 1),
       'GS_UnderLights': (1, 1, 0, 1), 'CKPT_Reveal_Windshield_R': (0.8, 0.2, 0.8, 1), 'CKPT_Reveal_SideWin_R': (0.5, 0.1, 0.6, 1), 'CKPT_WingLower_R': (0.1, 0.6, 0.2, 1),
       'CKPT_ConsoleFwd_R': (0.2, 0.8, 0.2, 1), 'CKPT_SideConsole_R': (0.4, 0.8, 0.4, 1), 'FUS_Body': (0.0, 0.0, 0.0, 1)}
def look(C_, T, f, W, H, name):
    C_ = Vector(C_); z = (Vector(T)-C_).normalized(); x = z.cross(Vector((0, 0, 1))).normalized(); y = z.cross(x)
    return {'name': name, 'R': [list(x), list(y), list(z)], 'C': list(C_), 'f': f, 'W': W, 'H': H}
ALL = {}
for c in json.load(open(SCR+r"\cams_reg.json")):
    c2 = dict(c); k = c['name'].replace('reg_', ''); c2['name'] = TAG+'_'+k; c2['C'] = [c['C'][0], c['C'][1], c['C'][2]+0.115]; ALL[k] = c2
ALL['close'] = look((-0.40, 3.62, 2.86), (-0.66, 3.30, 2.76), 900, 1400, 900, TAG+'_close')
ALL['fo'] = look((-0.436, 4.15, 3.115), (-0.62, 3.35, 2.76), 1100, 1400, 900, TAG+'_fo')
ALL['low'] = look((-0.30, 3.70, 2.62), (-0.70, 3.30, 2.78), 900, 1400, 900, TAG+'_low')
for k in ('front', 'uhq'):
    c2 = dict(ALL[k]); c2['name'] = TAG+'_'+k+'L'; ALL[k+'L'] = c2                      # the LH end, same photo cameras
BOR = {TAG+'_front': (0.60, 0.534, 1.0, 0.793), TAG+'_uhq': (0.636, 0.45, 1.0, 0.71),
       TAG+'_frontL': (0.0, 0.534, 0.40, 0.793), TAG+'_uhqL': (0.0, 0.45, 0.364, 0.71)}
keep = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and COLOR == 'OBJECT': keep[o.name] = tuple(o.color); o.color = COL.get(o.name, (0.85, 0.85, 0.85, 1))
# the sim culls the closed exterior skin from inside: hide it, and show real holes in bright green (world colour)
SKIN_HIDE = globals().get('SKIN_HIDE', True); hid_ = []; wcol = None; W_ = bpy.context.scene.world
if SKIN_HIDE:
    for n in ('FUS_Body', 'FUS_Dorsal'):
        o = bpy.data.objects.get(n)
        if o and not o.hide_render: o.hide_render = True; hid_.append(o)
    if W_: wcol = tuple(W_.color); W_.color = WORLD
try:
    g = {'CAMS': [ALL[k] for k in CAMSEL], 'BORDER': BOR, 'COLOR': COLOR}
    exec(open(SCR+r"\_wbrend.py", encoding='utf-8').read(), g); g['_go']()
finally:
    for n, c in keep.items(): bpy.data.objects[n].color = c
    for o in hid_: o.hide_render = False
    if W_ is not None and wcol is not None: W_.color = wcol
result = json.load(open(SCR+r"\_wb_result.json"))
