# DO328JET registration study (2026-10-11): workbench flat-colour render by object group from the panel-solved photo cameras.
# exec() with CAMS (cams_reg.json) and optional SHIFT = (dx, dy, dz) applied to the camera for the AIRFRAME / FLOOR passes only.
# Groups: P (cyan) = panel group (main panel, glareshield, pedestal, columns/yokes); A (magenta) = upper airframe (liner, reveals,
# seals, frames, overhead, compass, post); F (yellow) = floor group (floor, seats, pedals, side consoles, racks).
import bpy, math, json, time, traceback
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_regrend_result.json"
CAMS = globals().get('CAMS', []); PASSES = globals().get('PASSES', [('all', None)])
def group(o):
    cn = [c.name for c in o.users_collection]; n = o.name
    if any(c in ('INT_MainPanel', 'INT_Glareshield', 'INT_Pedestal', 'INT_EFB') for c in cn) or n.startswith(('CKPT_Glareshield', 'CKPT_Panel', 'CKPT_Pedestal', 'CKPT_Column', 'CKPT_Yoke', 'GS_')):
        return 'P'
    if n.startswith(('CKPT_Floor', 'CKPT_NLGHump', 'CKPT_Seat', 'CKPT_Pedal', 'CKPT_Console', 'CKPT_Rack', 'CKPT_Observer', 'CKPT_Walkway', 'CKPT_Step', 'CKPT_Tiller', 'CKPT_Stowage', 'CKPT_DocBox', 'CKPT_DocPocket', 'CKPT_CupHolder', 'CKPT_Mic', 'CKPT_HandMic')):
        return 'F'
    if any(c.startswith('OH_') or c in ('INT_Overhead', 'INT_Cockpit', 'INT_SideWall', 'INT_CkptLights') for c in cn):
        return 'A'
    return None
COL = {'P': (0.0, 0.85, 1.0, 1), 'A': (1.0, 0.0, 0.8, 1), 'F': (1.0, 0.85, 0.0, 1)}
def _run():
    out = {'done': [], 't': 0}; t0 = time.time(); sc = bpy.context.scene; tmp = []
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format, light=sc.display.shading.light, ctype=sc.display.shading.color_type,
                film=sc.render.film_transparent)
    hid = []; cols = {}
    try:
        gmap = {}
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.hide_render: continue
            g = group(o)
            nm = o.name
            if g is None or 'Glass' in nm or 'Glazing' in nm or nm.endswith(('_Click', 'Click')) or nm.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'CAB_')) or o.get('msfs_env_occluder'):
                hid.append(o); o.hide_render = True; continue
            if o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials):
                hid.append(o); o.hide_render = True; continue
            gmap[o.name] = g; cols[o.name] = tuple(o.color)
        out['counts'] = {k: sum(1 for v in gmap.values() if v == k) for k in 'PAF'}
        cd = bpy.data.cameras.new('_rgCam'); cam = bpy.data.objects.new('_rgCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 60
        sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'OBJECT'
        sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = True
        for pname, only in PASSES:
            for o_name, g in gmap.items():
                o = bpy.data.objects[o_name]; o.color = COL[g]
                o.hide_render = (only is not None and g not in only)
            for c in CAMS:
                R = c['R']; X = Vector(R[0]); Y = -Vector(R[1]); Z = -Vector(R[2])
                M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1)))
                C = Vector(c['C']) + (Vector(c['shift']) if (c.get('shift') and pname != 'panel') else Vector((0, 0, 0)))
                M.translation = C; cam.matrix_world = M
                sc.render.resolution_x = int(c['W']); sc.render.resolution_y = int(c['H'])
                cd.type = 'PERSP'; cd.angle = 2*math.atan(c['W']/2/c['f'])
                bpy.context.view_layer.update()
                sc.render.filepath = SCR+"\\_%s_%s.png" % (c['name'], pname)
                bpy.ops.render.render(write_still=True); out['done'].append(c['name']+'_'+pname)
        out['ok'] = True
    except Exception:
        out['ok'] = False; out['err'] = traceback.format_exc()[-3000:]
    finally:
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['pct']; sc.render.filepath = keep['fp']; sc.render.image_settings.file_format = keep['fmt']
        sc.display.shading.light = keep['light']; sc.display.shading.color_type = keep['ctype']; sc.render.film_transparent = keep['film']
        for o in hid: o.hide_render = False
        for n, c in cols.items():
            o = bpy.data.objects.get(n)
            if o: o.color = c; o.hide_render = False
        for o in tmp:
            d = o.data; bpy.data.objects.remove(o)
            if d and d.users == 0: bpy.data.cameras.remove(d)
        out['t'] = round(time.time()-t0, 1); json.dump(out, open(OUT, 'w'))
