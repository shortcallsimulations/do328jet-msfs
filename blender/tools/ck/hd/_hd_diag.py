# diag: render one view of the review copy with sets of objects hidden (workbench, backface culling on / off)
import bpy, sys, json, math, os
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; VJ, VIEW, OUT = argv[0], argv[1], argv[2]
cfg = json.load(open(VJ)); v = [x for x in cfg['views'] if x['name'] == VIEW][0]; sc = bpy.context.scene; sc.frame_set(v.get('frame', 0))
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.01
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
eye = Vector(v.get('eye', cfg['eye'])); at = Vector(v['at']); f = (at - eye).normalized(); r = f.cross(Vector((0, 0, 1))); r.normalize(); u = r.cross(f).normalized()
cam.matrix_world = Matrix(((r.x, u.x, -f.x, eye[0]), (r.y, u.y, -f.y, eye[1]), (r.z, u.z, -f.z, eye[2]), (0, 0, 0, 1))); cd.angle = math.radians(v['hfov'])
sc.render.resolution_x = 1600; sc.render.resolution_y = int(round(1600 / v['aspect']))
cases = {'cull_all': (True, []), 'nocull_all': (False, []), 'cull_noFUS': (True, ['FUS_Fuselage', 'FUS_DorsalQuad'])}
for name, (cull, hide) in cases.items():
    sh.show_backface_culling = cull
    for n in hide: bpy.data.objects[n].hide_render = True
    sc.render.filepath = os.path.join(OUT, 'diag_%s_%s.png' % (VIEW, name)); bpy.ops.render.render(write_still=True)
    for n in hide: bpy.data.objects[n].hide_render = False
rv = bpy.data.objects['CKPT_Reveal_RoofHatch']
print('DIAG', json.dumps({'mods': [m.type for m in rv.modifiers], 'mats': [(s.material.name, s.material.use_backface_culling) for s in rv.material_slots if s.material],
                          'fus_mods': [m.type for m in bpy.data.objects['FUS_Fuselage'].modifiers]}))
