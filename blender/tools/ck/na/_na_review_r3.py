# Normals pass A - REVIEW build (background job on the saved main file; the main file is never saved).
# Applies _na_lib.fix_object to the TARGETS, records before / after strain, renders the survey views (same cameras as fs_v091a), saves a
# review copy.  Run: blender -b <main.blend> --python _na_review.py -- <views.json> <outdir>
import bpy, sys, os, json, math, time
argv = sys.argv[sys.argv.index('--') + 1:]
VJ, OUT = argv[0], argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _na_lib_r2 as L
from mathutils import Vector, Matrix
os.makedirs(OUT, exist_ok=True)
T0 = time.time(); rep = {'before': {}, 'fix': {}, 'after': {}}
cfg = json.load(open(VJ)); sc = bpy.context.scene
cam_data = bpy.data.cameras.new('NA_Cam'); cam = bpy.data.objects.new('NA_Cam', cam_data); sc.collection.objects.link(cam)
sc.camera = cam; cam_data.sensor_fit = 'HORIZONTAL'; cam_data.clip_start = 0.01
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.show_specular_highlight = True; sh.show_cavity = False; sh.show_object_outline = False
sc.render.image_settings.file_format = 'PNG'
def render_all(sfx):
    for v in cfg['views']:
        eye = cfg['eye']; at = v['at']
        f = (Vector(at) - Vector(eye)).normalized(); r = f.cross(Vector((0, 0, 1)))
        if r.length < 1e-6: r = Vector((1, 0, 0))
        r.normalize(); u = r.cross(f).normalized()
        cam.matrix_world = Matrix(((r.x, u.x, -f.x, eye[0]), (r.y, u.y, -f.y, eye[1]), (r.z, u.z, -f.z, eye[2]), (0, 0, 0, 1)))
        cam_data.angle = math.radians(v['hfov'])
        sc.render.resolution_x = 1600; sc.render.resolution_y = int(round(1600 / v['aspect'])); sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(OUT, v['name'] + '_' + sfx + '.png')
        bpy.ops.render.render(write_still=True)
render_all('before')
for n in L.TARGETS:
    ob = bpy.data.objects.get(n)
    if not ob: rep['fix'][n] = 'missing'; continue
    rep['before'][n] = L.strain_stats(ob)
    try:
        rep['fix'][n] = L.fix_object(ob)
    except Exception as ex:
        rep['fix'][n] = 'ERROR ' + repr(ex); continue
    rep['after'][n] = L.strain_stats(ob)
json.dump(rep, open(os.path.join(OUT, 'na_report.json'), 'w'), indent=1)
render_all('after')
bpy.data.objects.remove(cam, do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_na.blend'), copy=True)
rep['sec'] = round(time.time() - T0, 1)
json.dump(rep, open(os.path.join(OUT, 'na_report.json'), 'w'), indent=1)
open(os.path.join(OUT, 'done.txt'), 'w').write('ok')
