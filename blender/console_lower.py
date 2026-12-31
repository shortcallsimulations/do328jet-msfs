# DO328JET - side consoles lowered to the photo height (v3.0 final panel pass, 2026-10-09).  One-shot, guarded (custom prop 'top_wl'
# on CKPT_SideConsole_<s>): exec() once after build_cockpit2.py / build_docdoor.py, before build_mainpanel.py section 1b + build_handmic.py.
# Evidence (cockpit2_geom.py CONSOLE note): console top WL 2.29 on three photos (the 'NO STORAGE AREA' placard triangulated at WL 2.289,
# the AIRFLOW face under the wing ~0.115 m tall, the blue wide photo's console top below the seat cushion) - the model had WL 2.400.
# Console meshes: z' = FL + (z - FL) * K (K = (2.290 - FL) / (2.400 - FL)) so the stowage tray / document box floors and walls scale with
# the top; parts lying on the top (lid, tiller + knob, steering placard) move down by (2.290 - 2.400); parts on the console sides
# (flashlight, document-box dividers) are remapped vertex by vertex like the console.
import bpy
from mathutils import Vector
FL = 2.040; OLD_TOP = 2.400; NEW_TOP = 2.290; K = (NEW_TOP-FL)/(OLD_TOP-FL); DZ = NEW_TOP-OLD_TOP
REMAP = ['CKPT_SideConsole_L', 'CKPT_SideConsole_R', 'CKPT_DocBoxDividers_L', 'CKPT_DocBoxDividers_R', 'CKPT_Flashlight_L', 'CKPT_Flashlight_R']
SHIFT = ['CKPT_StowageLid_L', 'CKPT_StowageLid_R', 'CKPT_Tiller', 'CKPT_TillerPlacard']
def _remap(o):
    me = o.data; M = o.matrix_world; Mi = M.inverted(); n = 0
    for v in me.vertices:
        w = M @ v.co
        if w.z > FL+1e-4:
            w.z = FL+(w.z-FL)*K; v.co = Mi @ w; n += 1
    me.update(); return n
def lower():
    guard = bpy.data.objects.get('CKPT_SideConsole_L')
    if guard is None: return {'err': 'no CKPT_SideConsole_L'}
    if abs(guard.get('top_wl', OLD_TOP)-NEW_TOP) < 1e-4: return {'skipped': 'already lowered (top_wl %.3f)' % guard['top_wl']}
    out = {'K': round(K, 4), 'dz': DZ, 'remap': {}, 'shift': {}}
    for n in REMAP:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        if o.data.users > 1: o.data = o.data.copy()
        out['remap'][n] = _remap(o)
    for n in SHIFT:
        o = bpy.data.objects.get(n)
        if o is None: continue
        if o.parent is not None: continue                   # children (the tiller knob) ride with their parent
        o.location.z += DZ
        out['shift'][n] = round(o.location.z, 4)
    for n in ('CKPT_SideConsole_L', 'CKPT_SideConsole_R'):
        o = bpy.data.objects.get(n)
        if o: o['top_wl'] = NEW_TOP; o['detail'] = (o.get('detail', '')+' | v3.0: top lowered WL 2.400 -> 2.290 (photos; console_lower.py)')
    zs = [(guard.matrix_world @ v.co).z for v in guard.data.vertices]; out['console_L_z'] = [round(min(zs), 4), round(max(zs), 4)]
    return out
CONSOLE_LOWER = lower()
