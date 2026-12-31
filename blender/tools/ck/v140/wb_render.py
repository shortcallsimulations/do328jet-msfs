# quick Workbench check render of a built .blend from the review cameras: blender -b <blend> --factory-startup --python wb_render.py -- <cams.json> <outprefix> [names]
import bpy, sys, json
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; CAMS, OUT = a[0], a[1]; NAMES = a[2].split(',') if len(a) > 2 else None
sc = bpy.context.scene; sc.frame_set(0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = True
sh.show_cavity = False; sc.display.shading.show_shadows = False
sc.view_settings.view_transform = 'Standard'
for c in json.load(open(CAMS)):
    if NAMES and c['name'] not in NAMES: continue
    cd = bpy.data.cameras.new('wb_' + c['name']); co = bpy.data.objects.new('wb_' + c['name'], cd); sc.collection.objects.link(co)
    A = c['A']; R = Matrix(((A[0][0], A[1][0], -A[2][0]), (A[0][1], A[1][1], -A[2][1]), (A[0][2], A[1][2], -A[2][2])))
    co.matrix_world = Matrix.Translation(Vector(c['C'])) @ R.to_4x4()
    W = c['W']; H = c.get('H', W); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = c['f'] / W * 36.0; cd.clip_start = 0.01
    sc.camera = co; sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
    sc.render.filepath = OUT + '_' + c['name'] + '.png'; bpy.ops.render.render(write_still=True); print('RENDERED', c['name'], flush=True)
open(OUT + '_done.txt', 'w').write('ok')
