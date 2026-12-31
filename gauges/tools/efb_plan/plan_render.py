# DO328JET EFB plan view, step 1 (v1.84): ortho top render of the paint-kit shell, one silhouette per object + all.
#   blender -b <paint kit .blend> -P plan_render.py -- <out dir>    then trace_plan.py <out dir> plan.json, mk_plan_ts.py plan.json ..\..\ts\src\efb\acplanData.ts
#   Frame: 2400 px = 24 m, centre glTF z = -1.1 m, nose up, aircraft left = screen left.

import bpy, math, sys, os
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type not in ('MESH',): continue
objs = [o for o in sc.objects if o.type == 'MESH']
cam_d = bpy.data.cameras.new('plancam'); cam_d.type = 'ORTHO'; cam_d.ortho_scale = 24.0
cam = bpy.data.objects.new('plancam', cam_d); sc.collection.objects.link(cam)
cam.location = (0.0, 1.1, 30.0); cam.rotation_euler = (0.0, 0.0, math.pi)
sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 2400; sc.render.resolution_y = 2400; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'SINGLE'; sh.single_color = (1, 1, 1)
sh.show_cavity = False; sh.show_object_outline = False; sh.show_shadows = False; sh.show_specular_highlight = False
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
names = [o.name for o in objs]
for n in names:
    for o in objs: o.hide_render = (o.name != n)
    sc.render.filepath = os.path.join(out, 'plan_' + n + '.png')
    bpy.ops.render.render(write_still=True)
for o in objs: o.hide_render = False
sc.render.filepath = os.path.join(out, 'plan_ALL.png'); bpy.ops.render.render(write_still=True)
print('DONE', names)
