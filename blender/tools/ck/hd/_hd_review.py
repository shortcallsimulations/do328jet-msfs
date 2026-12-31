# DO328JET v0.91 step D (roof hatch, cabin side) - REVIEW build (background on the saved main file; the main file is never saved).
# Renders the views 'before', applies _hd_lib.apply_all, renders 'after', saves a review copy + hd_report.json.
#   usage: blender -b <main.blend> --python _hd_review.py -- <views.json> <outdir>
import bpy, sys, os, json, math, time, traceback
argv = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT = argv[0], argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _hd_lib as L
from mathutils import Vector, Matrix
os.makedirs(OUT, exist_ok=True); T0 = time.time(); rep = {}
try:
    cfg = json.load(open(VJ)); sc = bpy.context.scene
    cd = bpy.data.cameras.new('HD_Cam'); cam = bpy.data.objects.new('HD_Cam', cd); sc.collection.objects.link(cam)
    sc.camera = cam; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.01
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_specular_highlight = True; sh.show_cavity = False; sh.show_object_outline = False; sh.show_backface_culling = True
    sc.render.image_settings.file_format = 'PNG'
    for o in bpy.data.objects:                             # r2: the sim's rain / snow occluder is invisible in the sim (was the green)
        if o.get('msfs_env_occluder'): o.hide_render = True
    def render_all(sfx):
        for v in cfg['views']:
            sc.frame_set(v.get('frame', 0))
            eye = v.get('eye', cfg['eye']); at = v['at']
            f = (Vector(at) - Vector(eye)).normalized(); r = f.cross(Vector((0, 0, 1)))
            if r.length < 1e-6: r = Vector((1, 0, 0))
            r.normalize(); u = r.cross(f).normalized()
            cam.matrix_world = Matrix(((r.x, u.x, -f.x, eye[0]), (r.y, u.y, -f.y, eye[1]), (r.z, u.z, -f.z, eye[2]), (0, 0, 0, 1)))
            cd.angle = math.radians(v['hfov'])
            sc.render.resolution_x = 1600; sc.render.resolution_y = int(round(1600 / v['aspect'])); sc.render.resolution_percentage = 100
            sc.render.filepath = os.path.join(OUT, v['name'] + '_' + sfx + '.png'); bpy.ops.render.render(write_still=True)
        sc.frame_set(0)
    render_all('before')
    rep['apply'] = L.apply_all()
    render_all('after')
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_hd.blend'), copy=True)
    rep['ok'] = True
except Exception:
    rep['err'] = traceback.format_exc()[-3000:]
rep['sec'] = round(time.time() - T0, 1)
json.dump(rep, open(os.path.join(OUT, 'hd_report.json'), 'w'), indent=1, default=str)
print('HD review', rep.get('ok'), rep['sec'])
