# background check of the stby v3 patch: mesh hygiene + clearances for the 7 standby objects.  Never saves.
import bpy, bmesh, sys, json, math
from mathutils import kdtree
A = json.loads(open(sys.argv[sys.argv.index('--')+1], encoding='utf-8').read()); out = {}
g = {'__name__': '__stby_check__', 'ARGS': {}}; exec(compile(open(A['patch'], encoding='utf-8').read(), A['patch'], 'exec'), g); out['patch'] = g.get('RESULT')
NAMES = ('CKPT_StbyADI', 'CKPT_StbyADI_Dial', 'CKPT_StbyADI_KNOB', 'CKPT_StbyADI_Flag', 'CKPT_StbyAlt', 'CKPT_StbyAlt_Dial', 'CKPT_StbyAlt_KNOB')
for nm in NAMES:
    o = bpy.data.objects.get(nm)
    if o is None: out[nm] = 'MISSING'; continue
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    kd = kdtree.KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(v.co, v.index)
    kd.balance(); dup = 0
    for v in me.vertices:
        if len([1 for _ in kd.find_range(v.co, 1e-6)]) > 1: dup += 1
    tris = sum(len(p.vertices)-2 for p in me.polygons)
    out[nm] = dict(parent=o.parent.name if o.parent else None, verts=len(me.vertices), faces=len(me.polygons), tris=tris,
                   zero=sum(1 for p in me.polygons if p.area < 1e-11), loose=sum(1 for v in bm.verts if not v.link_faces),
                   dup_verts=dup, mats=[m.name if m else None for m in me.materials], uv=[l.name for l in me.uv_layers],
                   bbox_mm=[[round(min(v.co[i] for v in me.vertices)*1000, 2), round(max(v.co[i] for v in me.vertices)*1000, 2)] for i in range(3)] if me.vertices else None,
                   props={k: (o[k] if isinstance(o[k], (int, float, str)) else list(o[k])) for k in o.keys() if k not in ('_RNA_UI',)})
    bm.free()
# clearances (body-local mm): ball apex vs airplane / flag; flag vs ball surface along its length
adi = bpy.data.objects['CKPT_StbyADI']; Wi = adi.matrix_world.inverted()
def loc(o): return [Wi @ (o.matrix_world @ v.co) for v in o.data.vertices]
ball = loc(bpy.data.objects['CKPT_StbyADI_Dial']); flag = loc(bpy.data.objects['CKPT_StbyADI_Flag'])
body = bpy.data.objects['CKPT_StbyADI']; mi = {m.name: i for i, m in enumerate(body.data.materials) if m}
plane_z = [ (body.matrix_world @ body.data.vertices[v].co) for p in body.data.polygons if p.material_index in (mi.get('M_STBY_Plane'), mi.get('M_STBY_PlaneK')) for v in p.vertices]
plane_z = [ (Wi @ p).z*1000 for p in plane_z]
out['ball_apex_z'] = round(max(v.z for v in ball)*1000, 2); out['plane_min_z'] = round(min(plane_z), 2) if plane_z else None
def ball_z(r): return -22.1+math.sqrt(max(30.1**2-r*r, 0.0))
fl_in = [v for v in flag if math.hypot(v.x*1000, v.y*1000) < 24.6]
out['flag_over_ball_min_gap'] = round(min(v.z*1000-ball_z(math.hypot(v.x*1000, v.y*1000)) for v in fl_in), 2) if fl_in else None
out['flag_min_r_inview'] = round(min(math.hypot(v.x*1000, v.y*1000) for v in flag), 2)
# retracted pose (75 deg about the hinge, local Z)
fo = bpy.data.objects['CKPT_StbyADI_Flag']; h = fo.matrix_basis.translation*1000
rr = []
for v in fo.data.vertices:
    x, y = v.co.x*1000, v.co.y*1000; c, s = math.cos(math.radians(75)), math.sin(math.radians(75))
    rr.append(math.hypot(h.x+x*c-y*s, h.y+x*s+y*c))
out['flag_min_r_retracted'] = round(min(rr), 2); out['hinge_mm'] = [round(h.x, 2), round(h.y, 2), round(h.z, 2)]
json.dump(out, open(A['out'], 'w'), indent=1, default=str)
