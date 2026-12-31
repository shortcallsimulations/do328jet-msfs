# DO328JET - pose / animate the belly-fairing service-bay doors built by build_bays.py (step 17).
#   exec() with POSE = {'hyd_a': f, 'hyd_b': f, 'o2_bottle': f, 'o2_service': f, 'lp_air': f}   (f = 0 closed .. 1 open), and/or
#   BAKE = True  -> keys every door + its gas strut 0..100 (frame 0 = closed, 100 = open), one action per object named
#   '<anim>_<object>' (MSFS: one animation per door).  Doors rotate about their LOCAL X (rotation_euler.x = rest + angle:
#   XYZ Euler applies X first, so this is a pure hinge rotation).  Gas struts are re-aimed from the door fitting.
#   NEEDLES = {'BAY_HydA_GaugeA_Needle': value, ...} sets gauge needles from a value (law in the needle's custom props).
import bpy, math
from mathutils import Vector, Matrix
DOORS = {'hyd_a': ("DOOR_HydA_L", "BAY_HydA_"), 'hyd_b': ("DOOR_HydB_R", "BAY_HydB_"), 'o2_bottle': ("DOOR_O2Bottle_R", None),
         'o2_service': ("DOOR_O2Service_R", None), 'lp_air': ("DOOR_LPAir_R", None)}
def _track(P, Q, up=Vector((0, 1, 0))):
    z = (Q-P).normalized(); x = up.cross(z)
    if x.length < 1e-6: x = Vector((1, 0, 0))
    x.normalize(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = P; return M
def set_door(key, f):
    dn, pre = DOORS[key]; d = bpy.data.objects.get(dn)
    if d is None: return None
    d.rotation_mode = 'XYZ'; d.rotation_euler.x = d.get("rest_rot_x", d.rotation_euler.x)+math.radians(d.get("open_deg", 90.0))*f
    bpy.context.view_layer.update()
    if pre and "strut_attach_local" in d:
        body = bpy.data.objects.get(pre+"StrutBody"); rod = bpy.data.objects.get(pre+"StrutRod")
        if body and rod:
            if "pivot" not in body: body["pivot"] = list(body.matrix_world.translation)
            low = Vector(body["pivot"]); att = d.matrix_world @ Vector(d["strut_attach_local"])
            body.rotation_mode = 'QUATERNION'; rod.rotation_mode = 'QUATERNION'
            body.matrix_world = _track(low, att); rod.matrix_world = _track(att, low)
            return (att-low).length
    return None
def set_needle(name, v):
    n = bpy.data.objects.get(name)
    if n is None: return
    a0, a1, v0, v1 = n["rotz_deg_at_vmin"], n["rotz_deg_at_vmax"], n["vmin"], n["vmax"]
    n.rotation_mode = 'XYZ'; n.rotation_euler.z = math.radians(a0+(min(max(v, v0), v1)-v0)/(v1-v0)*(a1-a0))
def bake(f0=0, f1=100, step=2):
    out = {}
    for key, (dn, pre) in DOORS.items():
        d = bpy.data.objects.get(dn)
        if d is None: continue
        objs = [d]+([bpy.data.objects.get(pre+"StrutBody"), bpy.data.objects.get(pre+"StrutRod")] if pre else [])
        objs = [o for o in objs if o]
        for o in objs:
            if o.animation_data: o.animation_data_clear()
        for fr in range(f0, f1+1, step):
            t = (fr-f0)/(f1-f0); e = 0.5-0.5*math.cos(math.pi*t)          # eased swing
            L = set_door(key, e)
            for o in objs:
                o.keyframe_insert('rotation_euler' if o is d else 'rotation_quaternion', frame=fr)
                if o is not d: o.keyframe_insert('location', frame=fr)
            if fr == f1: out[key] = round(L, 3) if L else None
        for o in objs:
            if o.animation_data and o.animation_data.action:
                nm = "%s_%s" % (d.get("anim", key), o.name); old = bpy.data.actions.get(nm)
                if old and old != o.animation_data.action: bpy.data.actions.remove(old)   # no ".001" suffixes on re-bake
                o.animation_data.action.name = nm
        set_door(key, 0.0)
    return out
res = {}
if globals().get('BAKE'): res['strut_len_open'] = bake()
for k, f in (globals().get('POSE') or {}).items():
    L = set_door(k, f); res['strut_len_'+k] = round(L, 3) if L else None
for n, v in (globals().get('NEEDLES') or {}).items(): set_needle(n, v)
bpy.context.view_layer.update()
result = res
