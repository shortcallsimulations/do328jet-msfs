# DO328JET - interior showing through the exterior skin: render test (read-only on a temp state, background, 2026-10-21)
# The numeric tests (rays / signed distance) trip over the window and door openings. This one renders what the sim shows from outside:
#   B = FUS_Fuselage (white) + every render-enabled interior mesh (INT_ / CKPT_ / CAB_, incl. viewport-hidden INT_EnvOccluder), each in
#       its own flat id colour, backface culling ON (as the sim), no AA
#   A = FUS_Fuselage alone, transparent film -> alpha = skin coverage (window / door openings stay transparent)
#   poke pixels (analysed afterwards) = skin covers the pixel in A but B shows an interior id colour there = interior in FRONT of the skin
#   usage: blender -b <main.blend> --python _poke_render.py -- <out_dir>
import bpy, json, os, sys, math, time
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--')+1]; os.makedirs(OUT, exist_ok=True); t0 = time.time()
def is_int(o):
    if o.name.startswith(('INT_', 'CKPT_', 'CAB_')): return True
    return any(c.name.startswith(('INT_', 'CKPT', 'CAB_')) for c in o.users_collection)
sc = bpy.context.scene; sc.frame_set(0)
skin = bpy.data.objects['FUS_Fuselage']
ints = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and is_int(o)]
def s2l(c): return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
ids = {}
k = 0
for o in ints:
    while True:
        k += 1; a, b, c = k % 10, (k//10) % 10, (k//100) % 10
        if (a, b, c) != (9, 9, 9) and (a, b, c) != (0, 0, 0): break
    ids[o.name] = [a, b, c]; o.color = (s2l(a/9), s2l(b/9), s2l(c/9), 1.0)
skin.color = (1, 1, 1, 1)
keep = set(ids) | {skin.name}
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVE', 'FONT', 'SURFACE', 'META', 'GPENCIL', 'VOLUME', 'POINTCLOUD', 'CURVES'):
        o.hide_render = o.name not in keep
for o in ints: o.hide_render = False                       # incl. viewport-hidden ones
s = sc; s.render.engine = 'BLENDER_WORKBENCH'; s.display.render_aa = 'OFF'
sh = s.display.shading; sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_backface_culling = True
sh.show_shadows = False; sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = False
s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0; s.view_settings.gamma = 1
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.film_transparent = True
s.render.resolution_percentage = 100
cd = bpy.data.cameras.new('pkcam'); cam = bpy.data.objects.new('pkcam', cd); s.collection.objects.link(cam); s.camera = cam
def look(eye, tgt, up=(0, 0, 1)):
    e = Vector(eye); d = (Vector(tgt)-e).normalized(); q = d.to_track_quat('-Z', 'Z' if abs(d.z) < 0.95 else 'Y')
    Mx = q.to_matrix().to_4x4(); Mx.translation = e; return Mx
V = []
for side, sx in (('L', 1), ('R', -1)):
    for nm, y0, y1, z0, z1 in (('nose', -0.2, 6.2, 1.2, 3.9), ('fwd', 5.8, 12.2, 1.2, 3.9), ('aft', 11.8, 18.2, 1.0, 4.2), ('tail', 17.6, 21.2, 1.4, 4.4)):
        V.append(('%s_%s' % (side, nm), 'ORTHO', (sx*20, (y0+y1)/2, (z0+z1)/2), (0, (y0+y1)/2, (z0+z1)/2), max(y1-y0, (z1-z0)*2.0), 2400, 1200))
for nm, y0, y1 in (('nose', -0.2, 6.2), ('fwd', 5.8, 12.2), ('aft', 11.8, 18.2), ('tail', 17.6, 21.2)):
    V.append(('top_'+nm, 'ORTHO', (0, (y0+y1)/2, 20), (0, (y0+y1)/2, 0), max(y1-y0, 6.4), 2400, 1000))
    V.append(('bot_'+nm, 'ORTHO', (0, (y0+y1)/2, -20), (0, (y0+y1)/2, 0), max(y1-y0, 6.4), 2400, 1000))
V.append(('front', 'ORTHO', (0, -20, 2.6), (0, 0, 2.6), 3.2, 1600, 1600))
V.append(('rear', 'ORTHO', (0, 40, 2.6), (0, 0, 2.6), 3.2, 1600, 1600))
V.append(('nose34L', 'PERSP', (2.6, -0.8, 4.0), (0.3, 3.0, 2.7), 35, 2400, 1600))
V.append(('nose34R', 'PERSP', (-2.6, -0.8, 4.0), (-0.3, 3.0, 2.7), 35, 2400, 1600))
meta = {'ids': ids, 'views': []}
for name, typ, eye, tgt, sz, W, H in V:
    cam.matrix_world = look(eye, tgt); cd.type = typ; cd.clip_start = 0.05; cd.clip_end = 200
    if typ == 'ORTHO': cd.ortho_scale = sz
    else: cd.lens = sz; cd.sensor_width = 36
    s.render.resolution_x = W; s.render.resolution_y = H
    s.render.filepath = os.path.join(OUT, 'B_%s.png' % name); bpy.ops.render.render(write_still=True)
    for o in ints: o.hide_render = True
    s.render.filepath = os.path.join(OUT, 'A_%s.png' % name); bpy.ops.render.render(write_still=True)
    for o in ints: o.hide_render = False
    meta['views'].append({'name': name, 'type': typ, 'eye': list(eye), 'tgt': list(tgt), 'size': sz, 'W': W, 'H': H, 'cam': [list(r) for r in cam.matrix_world]})
meta['sec'] = round(time.time()-t0, 1)
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
print('POKE_RENDER done', meta['sec'])
