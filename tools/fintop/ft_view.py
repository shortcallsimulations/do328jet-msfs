# Review renders of the tail (fin top candidate): Workbench, ortho side / 3/4 / rear, solid + texture colour.  Background, read only.
#   blender -b <file.blend> --python ft_view.py -- <outdir>
import bpy, sys, os, math
from mathutils import Vector, Euler
out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; sc.frame_set(0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sc.render.resolution_x, sc.render.resolution_y = 1400, 1050; sc.render.film_transparent = False
sh.light = 'STUDIO'; sh.show_object_outline = True; sh.object_outline_color = (0, 0, 0); sh.show_cavity = True; sh.cavity_type = 'WORLD'
sh.background_type = 'VIEWPORT'; sh.background_color = (0.82, 0.86, 0.9)
for o in bpy.data.objects:
    nm = o.name
    if nm.startswith(('CUT', 'REF_', 'BAKE_', 'COLLISION', 'GSE_', 'PrevCam')) or any(c.name.startswith(('CUT', 'REF', 'BAKE', 'GSE')) for c in o.users_collection):
        o.hide_render = True
cam_d = bpy.data.cameras.new('ftcam'); cam = bpy.data.objects.new('ftcam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
VIEWS = {
    'side':  dict(loc=(12.0, 21.2, 6.6), rot=(90, 0, 90), ortho=3.4),
    'side_top': dict(loc=(12.0, 21.6, 7.35), rot=(90, 0, 90), ortho=1.6),
    'q34':   dict(loc=(6.5, 13.0, 10.2), rot=(70, 0, 34), ortho=None, lens=60),
    'rear':  dict(loc=(0.0, 40.0, 7.0), rot=(90, 0, 180), ortho=8.5),
}
for color in ('MATERIAL', 'TEXTURE'):
    sh.color_type = color
    for k, v in VIEWS.items():
        cam.location = v['loc']; cam.rotation_euler = Euler([math.radians(x) for x in v['rot']])
        if v.get('ortho'): cam_d.type = 'ORTHO'; cam_d.ortho_scale = v['ortho']
        else: cam_d.type = 'PERSP'; cam_d.lens = v.get('lens', 50)
        cam_d.clip_end = 500
        sc.render.filepath = os.path.join(out, '%s_%s.png' % (k, color.lower()))
        bpy.ops.render.render(write_still=True)
open(os.path.join(out, 'view.done'), 'w').write('ok')
