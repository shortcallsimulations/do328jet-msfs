# DO328JET v1.11 - which object is under given pixels of a _v111_items_view render (same import, pose and cameras).
#   usage: blender -b --factory-startup --python _v111_pick.py -- <gltf> <out.json> <view> x,y [x,y ...]
import bpy, sys, os, math, re, json
from mathutils import Vector
from bpy_extras.view3d_utils import region_2d_to_vector_3d
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT, VIEW = a[0], a[1], a[2]; PIX = [tuple(map(float, s.split(','))) for s in a[3:]]
REF = Vector((0.0, 9.887, 2.50))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=GL)
sc = bpy.context.scene
TRACKS = [(o, t, t.strips[0]) for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks if len(t.strips)]
CTRL = re.compile(r'^(rudder|elevator|aileron_[lr]|elev_trim_tab|wing_flex_[lr])$')
BASE = 400.0
def pose(over=None):
    over = over or {}
    for o, t, s in TRACKS:
        loc = over.get(t.name, 50.0 if CTRL.match(t.name) else 0.0)
        t.mute = False; s.mute = False; s.frame_start_ui = BASE - loc
    sc.frame_set(int(BASE)); bpy.context.view_layer.update()
VIEWS = {
    'belly_gear_up': ((3.5, 9.0, -6.0), (0.3, 10.2, 1.6), 40, 0),
    'belly_gear_dn': ((3.5, 9.0, -6.0), (0.3, 10.2, 1.6), 40, 60),
    'shadow_top': ((0.0, 13.0, 40.0), (0.0, 13.0, 0.0), 40, 60),
    'dorsal_side_r': ((-12.0, 16.0, 4.5), (0.0, 16.5, 4.2), 30, 60),
    'tail_behind': ((1.2, 27.5, 2.2), (0.0, 22.2, 3.1), 30, 0),
    'tail_below': ((-1.5, 25.5, 0.6), (0.0, 22.0, 3.0), 32, 0),
    'tail_close': ((0.6, 24.2, 2.6), (0.0, 22.35, 3.12), 22, 0),
}
C, T, f, gf = VIEWS[VIEW]
pose({'gear_nose': gf, 'gear_left': gf, 'gear_right': gf})
cl = Vector(C) - REF; d = (Vector(T) - Vector(C)).normalized()
q = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y'); Rm = q.to_matrix()
W, H = 1600, 1000; tanh = math.tan(math.radians(f) / 2)        # sensor fit AUTO: the angle spans the longer side (width)
dg = bpy.context.evaluated_depsgraph_get(); out = []
for (px, py) in PIX:
    xn = (px - W / 2) / (W / 2) * tanh; yn = -(py - H / 2) / (W / 2) * tanh
    ray = (Rm @ Vector((xn, yn, -1.0))).normalized()
    hit, loc, nor, idx, ob, mx = sc.ray_cast(dg, cl, ray)
    rec = {'px': [px, py], 'hit': bool(hit)}
    if hit:
        w = loc + REF; rec.update({'obj': ob.name, 'parent': ob.parent.name if ob.parent else None, 'world_orig': [round(w.x, 3), round(w.y, 3), round(w.z, 3)],
                                   'mat': (ob.material_slots[ob.data.polygons[idx].material_index].name if ob.type == 'MESH' and ob.material_slots and idx < len(ob.data.polygons) else None)})
    out.append(rec)
json.dump(out, open(OUT, 'w'), indent=1); print('PICK_DONE')
