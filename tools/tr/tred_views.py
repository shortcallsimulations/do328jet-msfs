# Triangle reduction review renders (background, read only, nothing saved): Workbench, material colours + cavity, auto-framed on the parts.
# Run on the main (before) and the candidate (after).   blender -b <file.blend> --python tred_views.py -- <out dir>
import bpy, sys, os, math, json, traceback
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'renders': []}
try:
    sc.frame_set(0)
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_specular_highlight = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1200, 900, 100
    sc.view_settings.view_transform = 'Standard'
    w = D.worlds.new('W'); sc.world = w; w.color = (0.75, 0.78, 0.82)
    for o in D.objects:
        if o.name.startswith('GSE_'): o.hide_render = True
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam
    UC = {s: [o.name for o in D.objects if o.type == 'MESH' and str(o.get('msfs_group')) == 'undercowl_' + s] for s in 'lr'}
    def bbox(names):
        pts = [D.objects[n].matrix_world @ Vector(c) for n in names for c in D.objects[n].bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return (lo + hi) / 2, (hi - lo).length
    def view(nm, names, d, fov=30, k=1.25, isolate=False, zoom=1.0):
        c, size = bbox(names); dv = Vector(d).normalized()
        hidden = []
        if isolate:
            for o in D.objects:
                if o.type in ('MESH', 'CURVE') and o.name not in names and not o.hide_render: o.hide_render = True; hidden.append(o)
        cd.angle = math.radians(fov); dist = k * size / (2 * math.tan(cd.angle / 2)) / zoom
        cam.location = c + dv * dist; cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler(); cd.clip_start = 0.01; cd.clip_end = dist + 3 * size
        sc.render.filepath = os.path.join(OUT, nm + '.png'); bpy.ops.render.render(write_still=True); R['renders'].append(nm)
        for o in hidden: o.hide_render = False
    view('mlgdoor_L', ['MLG_DoorLower_L'], (1.0, -0.4, -0.6)); view('mlgdoor_R', ['MLG_DoorLower_R'], (-1.0, -0.4, -0.6))
    view('mlgdoor_L_iso', ['MLG_DoorLower_L'], (1.0, -0.4, -0.6), isolate=True); view('mlgdoor_R_iso', ['MLG_DoorLower_R'], (-1.0, -0.4, -0.6), isolate=True)
    view('mlgdoor_L_in', ['MLG_DoorLower_L'], (-0.6, 0.3, 0.7), isolate=True)
    view('hydA', ['DOOR_HydA_L'], (1.0, -0.5, -0.4)); view('hydB', ['DOOR_HydB_R'], (-1.0, -0.5, -0.4))
    view('hydA_iso_in', ['DOOR_HydA_L'], (-1.0, 0.3, 0.4), isolate=True)
    view('fan_L', ['ENG_Fan_L'], (0.0, -1.0, 0.05), fov=35, k=1.0); view('fan_L_iso', ['ENG_Fan_L'], (0.35, -1.0, 0.2), isolate=True)
    view('fan_R', ['ENG_Fan_R'], (0.0, -1.0, 0.05), fov=35, k=1.0)
    for s in 'lr':
        sg = 1 if s == 'l' else -1
        view('undercowl_%s_out' % s, UC[s], (sg * 1.0, -0.3, 0.2), isolate=True); view('undercowl_%s_below' % s, UC[s], (sg * 0.3, -0.2, -1.0), isolate=True)
        view('undercowl_%s_close' % s, UC[s], (sg * 1.0, -0.6, -0.3), isolate=True, zoom=2.2)
except Exception:
    R['error'] = traceback.format_exc()
json.dump(R, open(os.path.join(OUT, 'views.json'), 'w'), indent=1); print('TRED_VIEWS done')
