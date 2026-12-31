# DO328JET - N1 fan animation (2026-10-07).  Pipeline step 21b (after door_anim.py).
#   ENG_Fan_L / ENG_Fan_R (spinner + hub + 22 blades, origin on the engine axis - eng_core.py): one action each, frames 0 -> 100 =
#   one full turn, clockwise seen from the rear (negative about local +Y, eng_core.py), LINEAR.  Action names 'fan_l_ENG_Fan_L' /
#   'fan_r_ENG_Fan_R' -> glTF clips fan_l / fan_r.  In the sim the clip is driven by an N1-proportional accumulator (make_cfg.py:
#   L:DO328_FANn_POS += N1 x rate x dt, wrapped 0..100).
import bpy, math
res = {}
for sd in ('L', 'R'):
    o = bpy.data.objects["ENG_Fan_"+sd]; name = "fan_%s_%s" % (sd.lower(), o.name)
    o.rotation_mode = 'XYZ'
    r0 = o.get("rest_rot", list(o.rotation_euler)); o["rest_rot"] = list(r0)
    o.rotation_euler = r0
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    if not o.animation_data: o.animation_data_create()
    act = bpy.data.actions.new(name); o.animation_data.action = act
    for f, ang in ((0, 0.0), (100, -2*math.pi)):
        o.rotation_euler = (r0[0], r0[1]+ang, r0[2]); o.keyframe_insert('rotation_euler', frame=f)
    for fc in (act.fcurves if hasattr(act, 'fcurves') else []):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    try:                                                 # Blender 5 layered actions: f-curves live in the channelbag
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    except AttributeError: pass
    o.rotation_euler = r0
    o["anim"] = "fan_%s" % sd.lower(); o["anim_note"] = "one turn per 100 frames; sim rate set in make_cfg.py (FAN_REV_S)"
    bpy.context.scene.frame_set(25); a25 = round(math.degrees(o.matrix_world.to_euler().y), 2)
    bpy.context.scene.frame_set(0)
    res[sd] = dict(action=act.name, rot_at_25=a25)
bpy.ops.wm.save_mainfile()
result = res
