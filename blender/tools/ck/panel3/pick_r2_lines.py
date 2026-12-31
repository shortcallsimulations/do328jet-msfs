# DO328JET panel3 r2: identify surfaces under given pixels of the corner views (background Blender on panel3_r2.blend).
# args after --: views.json out.json
import bpy, sys, json, math
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--')+1:]; VJ, OUT = a[0], a[1]
V = json.load(open(VJ)); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
PX = {'corner_lh': [(60, 140), (200, 145), (330, 150), (420, 152), (200, 120), (200, 170), (100, 300), (100, 600)],
      'corner_rh': [(1000, 150), (1150, 145), (1300, 140), (1380, 138), (1150, 120), (1150, 170), (1300, 400), (1300, 700)]}
cd = bpy.data.cameras.new('PK'); cam = bpy.data.objects.new('PK', cd); sc.collection.objects.link(cam)
res = []
for vn, pts in PX.items():
    C, T, fov, _ = V[vn][:4]; W, H = V[vn][5] if len(V[vn]) > 5 else (1600, 1000)
    cam.location = C; cam.rotation_euler = (Vector(T)-Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    M = cam.matrix_world; R = M.to_3x3(); f = (W/2)/math.tan(math.radians(fov)/2)
    for x, y in pts:
        d = (R @ Vector(((x-W/2)/f, -(y-H/2)/f, -1.0))).normalized(); o = Vector(C); hits = []
        for _ in range(12):
            h, loc, nrm, fi, ob, _m = sc.ray_cast(dg, o, d, distance=6.0)
            if not h: break
            vis = not (ob.hide_render or ob.hide_get())
            mat = None
            try:
                me = ob.evaluated_get(dg).data; mi = me.polygons[fi].material_index; mm = me.materials[mi] if mi < len(me.materials) else None; mat = mm.name if mm else None
            except Exception as e: mat = 'ERR'
            hits.append(dict(ob=ob.name, vis=vis, p=[round(c, 4) for c in loc], n=[round(c, 3) for c in nrm], mat=mat))
            o = loc+d*1e-4
            if vis and len([hh for hh in hits if hh['vis']]) >= 2: break
        res.append(dict(view=vn, px=[x, y], hits=hits))
json.dump(res, open(OUT, 'w'), indent=1); print('PICK_DONE')
