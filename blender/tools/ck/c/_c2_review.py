# DO328JET v0.91 step C2 REVIEW build (A-post column + top junction + visor rail, both sides; background job on the saved main file;
# the main file is never saved).
#   blender -b <main.blend> --python _c2_review.py -- <args.json>
#   args: {"out": dir, "c2": c2_r1.json, "na_lib": dir with _na_lib_r2.py, "views": [name, M, lens, sensor, rx, ry, shift, light,
#          color, outline, hide]}
# Renders every view now / proposed, records strain + the patch report, saves a review copy.
import bpy, sys, os, json, time, traceback
from mathutils import Matrix
A = json.load(open(sys.argv[sys.argv.index('--')+1]))
OUT = A['out']; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, A['na_lib'])
import _c2_lib as CL, _na_lib_r2 as NL
T0 = time.time(); rep = {'file': bpy.data.filepath}
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.view_settings.view_transform = 'Standard'
HR0 = {o.name: o.hide_render for o in bpy.data.objects}
cd = bpy.data.cameras.new('ccam'); cam = bpy.data.objects.new('ccam', cd); sc.collection.objects.link(cam); sc.camera = cam
def render_all(tag):
    for v in A['views']:
        sh.show_object_outline = bool(v.get('outline', False)); sh.light = v.get('light', 'STUDIO'); sh.color_type = v.get('color', 'MATERIAL')
        hide = tuple(v.get('hide', []))
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVE'): o.hide_render = HR0.get(o.name, False) or (bool(hide) and o.name.startswith(hide))
        cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = v.get('sensor', 36.0); cd.lens = v['lens']
        cd.shift_x, cd.shift_y = v.get('shift', [0.0, 0.0]); cd.clip_start, cd.clip_end = 0.01, 30.0
        cam.matrix_world = Matrix(v['M'])
        sc.render.resolution_x = v['rx']; sc.render.resolution_y = v['ry']; sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(OUT, '%s_%s.jpg' % (v['name'], tag)); bpy.ops.render.render(write_still=True)
NAMES = [b+'_'+s for s in 'LR' for b in ('CKPT_WFSideWin', 'CKPT_WFWindshield', 'CKPT_WFAPost', 'CKPT_APost', 'CKPT_VisorRail')]
def stats(): return {n: NL.strain_stats(bpy.data.objects[n]) for n in NAMES if n in bpy.data.objects}
try:
    render_all('now'); rep['strain_now'] = stats()
    rep['patch'] = CL.apply_c2(json.load(open(A['c2'])))
    rep['strain_c2'] = stats()
    render_all('c2')
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_c2.blend'), copy=True)
    rep['ok'] = True
except Exception:
    rep['err'] = traceback.format_exc()[-4000:]
rep['sec'] = round(time.time()-T0, 1)
json.dump(rep, open(os.path.join(OUT, 'c2_report.json'), 'w'), indent=1, default=str)
open(os.path.join(OUT, 'done.txt'), 'w').write('ok')
