# DO328JET - silhouette masks through solved photo cameras (read-only; background on the main file)
#   per camera: 'all' = every rendered exterior mesh, 'fus' = fuselage only (wings, nacelles, pylons, engines, gear, bays, belly fairings,
#   empennage hidden).  Workbench flat white on black.
import bpy, sys, json, os, math
from mathutils import Matrix, Vector
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
s = bpy.context.scene; s.frame_set(0)
s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'FLAT'; sh.color_type = 'SINGLE'; sh.single_color = (1, 1, 1)
sh.show_shadows = False; sh.show_cavity = False; sh.show_object_outline = False; s.render.film_transparent = True
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'
HR0 = {o.name: o.hide_render for o in bpy.data.objects}
for o in bpy.data.objects:
    if o.name.startswith(('BAKE_', 'CUT', 'REF_')): o.hide_render = True
cd = bpy.data.cameras.new('silcam'); cam = bpy.data.objects.new('silcam', cd); s.collection.objects.link(cam); s.camera = cam
FUS_HIDE = tuple(A.get('fus_hide', ['WING_', 'NAC_', 'PYL_', 'ENG_', 'MLG_', 'BAY_', 'EMP_', 'FUS_BellyQuad', 'LIGHT_Landing', 'DOOR_HydA', 'DOOR_HydB']))
for cname, c in A['cams'].items():
    Rr = c['R']; Xc = Vector(Rr[0]); Yc = -Vector(Rr[1]); Zc = -Vector(Rr[2])
    cam.matrix_world = Matrix(((Xc.x, Yc.x, Zc.x, c['C'][0]), (Xc.y, Yc.y, Zc.y, c['C'][1]), (Xc.z, Yc.z, Zc.z, c['C'][2]), (0, 0, 0, 1)))
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = c['f']*36.0/c['W']
    cd.shift_x = -c['cx']/c['W']; cd.shift_y = c['cy']/c['W']; cd.clip_start = 0.05; cd.clip_end = 500.0
    s.render.resolution_x = c['W']; s.render.resolution_y = c['H']; s.render.resolution_percentage = 100
    for tag in ('all', 'fus'):
        for o in bpy.data.objects:
            if o.type not in ('MESH', 'CURVE') or o.name == 'silcam': continue
            h = HR0.get(o.name, o.hide_render) or o.name.startswith(('BAKE_', 'CUT', 'REF_'))
            if tag == 'fus' and o.name.startswith(FUS_HIDE): h = True
            o.hide_render = h
        s.render.filepath = os.path.join(OUT, 'sil_%s_%s.png' % (cname, tag)); bpy.ops.render.render(write_still=True)
print('SIL done')
