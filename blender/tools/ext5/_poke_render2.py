# DO328JET - interior-through-skin render test, pass 2 (read-only, background, 2026-10-21): the skin-only pass A also covered window /
# door openings where the FAR wall's inner faces face the camera. Pass O renders only the OUTER faces of FUS_Fuselage (face-normal ray
# leaves the aircraft) from the same cameras (meta.json of pass 1) -> alpha = outer skin coverage; openings stay transparent.
#   usage: blender -b <main.blend> --python _poke_render2.py -- <out_dir with meta.json>
import bpy, bmesh, json, os, sys, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--')+1]; t0 = time.time()
meta = json.load(open(os.path.join(OUT, 'meta.json')))
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
fu = bpy.data.objects['FUS_Fuselage']; ev = fu.evaluated_get(dg); me = ev.to_mesh(); M = fu.matrix_world; R3 = M.to_3x3()
FV = [M @ v.co for v in me.vertices]; FP = [list(p.vertices) for p in me.polygons]
TF = BVHTree.FromPolygons(FV, FP, all_triangles=False)
keep = []
# R3: a face is OUTER if its normal points away from the local section centre (0, y, zc(y)) - zc = middle of the skin's height in a 5 cm
# STA bin. (R1: escaping normal ray - also true for inner faces seen through openings; R2: + 45 deg cone - dropped the concave skin at the
# windshield base.) Inner faces opposite an opening point toward the centre -> excluded; jamb faces (tangential) excluded by the 0.1 margin.
import math
zb = {}
for v in FV:
    k = int(math.floor(v.y/0.05)); a = zb.setdefault(k, [9e9, -9e9]); a[0] = min(a[0], v.z); a[1] = max(a[1], v.z)
def zc(y):
    k = int(math.floor(y/0.05)); a = zb.get(k) or zb.get(k-1) or zb.get(k+1); return 0.5*(a[0]+a[1])
for p in me.polygons:
    c = M @ p.center; n = (R3 @ p.normal).normalized(); r = c - Vector((0.0, c.y, zc(c.y)))
    if r.length > 1e-6 and n.dot(r.normalized()) > 0.1: keep.append(list(p.vertices))
ev.to_mesh_clear()
m2 = bpy.data.meshes.new('pk_outer'); m2.from_pydata([tuple(v) for v in FV], [], keep); m2.update()
o2 = bpy.data.objects.new('pk_outer', m2); sc.collection.objects.link(o2); o2.color = (1, 1, 1, 1)
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVE', 'FONT', 'SURFACE', 'META', 'VOLUME', 'POINTCLOUD', 'CURVES'): o.hide_render = (o.name != 'pk_outer')
s = sc; s.render.engine = 'BLENDER_WORKBENCH'; s.display.render_aa = 'OFF'
sh = s.display.shading; sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_backface_culling = True
sh.show_shadows = False; sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = False
s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
s.render.film_transparent = True; s.render.resolution_percentage = 100
cd = bpy.data.cameras.new('pkcam2'); cam = bpy.data.objects.new('pkcam2', cd); s.collection.objects.link(cam); s.camera = cam
for v in meta['views']:
    cam.matrix_world = Matrix(v['cam']); cd.type = v['type']; cd.clip_start = 0.05; cd.clip_end = 200
    if v['type'] == 'ORTHO': cd.ortho_scale = v['size']
    else: cd.lens = v['size']; cd.sensor_width = 36
    s.render.resolution_x = v['W']; s.render.resolution_y = v['H']
    s.render.filepath = os.path.join(OUT, 'O3_%s.png' % v['name']); bpy.ops.render.render(write_still=True)
json.dump({'outer_faces': len(keep), 'faces': len(FP), 'sec': round(time.time()-t0, 1)}, open(os.path.join(OUT, 'meta4.json'), 'w'))
print('POKE_RENDER2 R3 done', round(time.time()-t0, 1))
