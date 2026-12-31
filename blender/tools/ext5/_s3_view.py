# DO328JET - show FUS_StaticS3_L next to 1LD (read-only renders, background, 2026-10-21): close + context views, with and without the port
import bpy, sys, os, json, math
from mathutils import Vector
T = r"C:\dev\do328jet\blender\tools\ext5"
if T not in sys.path: sys.path.insert(0, T)
import _ext5_items as I
OUT = sys.argv[sys.argv.index('--')+1]; os.makedirs(OUT, exist_ok=True)
s = bpy.context.scene; s.frame_set(0)
s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True; sh.show_backface_culling = True
s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'
s.render.resolution_x = 1200; s.render.resolution_y = 800; s.render.resolution_percentage = 100
for o in bpy.data.objects:
    if o.name.startswith(('BAKE_', 'CUT', 'REF_')) or o.get('msfs_env_occluder'): o.hide_render = True
cd = bpy.data.cameras.new('s3cam'); cam = bpy.data.objects.new('s3cam', cd); s.collection.objects.link(cam); s.camera = cam
t = I.bvh(['FUS_Fuselage'])
S3 = bpy.data.objects['FUS_StaticS3_L']
W = [S3.matrix_world @ v.co for v in S3.data.vertices]; c = sum(W, Vector())/len(W)
info = {'s3_centre': [round(x, 3) for x in c], 's3_size_mm': [round((max(p[i] for p in W)-min(p[i] for p in W))*1000, 1) for i in range(3)],
        's3_mats': [m.name for m in S3.data.materials], 'detail': str(S3.get('detail', ''))}
views = [('close', 6.125, 2.235, 0.45, 50), ('door', 5.75, 2.40, 2.6, 50)]
for nm, y, z, dist, lens in views:
    S, N, Y, V = I._frame(t, y, z, 1)
    eye = S + N*dist + V*dist*0.15 + Y*dist*0.05; d = (S - eye).normalized()
    q = d.to_track_quat('-Z', 'Y'); M = q.to_matrix().to_4x4(); M.translation = eye; cam.matrix_world = M
    cd.lens = lens; cd.clip_start = 0.01
    for tag, hide in (('now', False), ('noS3', True)):
        S3.hide_render = hide
        s.render.filepath = os.path.join(OUT, 's3_%s_%s.png' % (nm, tag)); bpy.ops.render.render(write_still=True)
    S3.hide_render = False
json.dump(info, open(os.path.join(OUT, 's3_info.json'), 'w'), indent=1)
print('S3 views done')
