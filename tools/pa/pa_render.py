# Exterior photo-match audit - renders of the main from solved photo cameras (BACKGROUND, read only, nothing saved).
# Camera JSON (as blender\photocam.py): R rows = camera x-right / y-down / z-forward, C, f px, pp, W, H.
# Per camera: <name>_shd.png (Workbench, material colours, cavity, transparent film) and <name>_id.png (flat object colours,
# no AA, Standard view transform: 16 levels per channel -> object id) + ids.json (id -> object, collection, material list).
# GSE, BAKE_Panels and the PrevCam are hidden (not on the photographed aircraft).
# r2: + <name>_bx.npz = 3D point (ray cast) of every object-boundary pixel, for the cloud camera refinement.
#   blender -b <main> --python pa_render.py -- <cams.json> <out dir>
import bpy, sys, os, json, time, traceback
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; CAMS = json.load(open(a[0])); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
REP = {'t0': time.strftime('%H:%M:%S'), 'file': bpy.data.filepath, 'shots': []}
def s2l(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
try:
    sc = bpy.context.scene; sc.frame_set(0)
    hide = [o for o in bpy.data.objects if o.name.startswith('GSE_') or o.name == 'PrevCam'
            or any(c.name == 'BAKE_Panels' for c in o.users_collection)]
    for o in hide: o.hide_render = True
    REP['hidden'] = sorted(o.name for o in hide)
    camd = bpy.data.cameras.new('PA_Cam'); cam = bpy.data.objects.new('PA_Cam', camd); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0; sc.view_settings.gamma = 1.0
    sh = sc.display.shading
    # object ids: 16 levels per channel (0..15 -> 0, 17, .. 255 in sRGB); id 0 = background
    ids = {}; k = 1
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type not in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT') or o.hide_render: continue
        r, g, b = (k >> 8) & 15, (k >> 4) & 15, k & 15
        o.color = (s2l(r * 17 / 255), s2l(g * 17 / 255), s2l(b * 17 / 255), 1.0)
        ids[k] = {'o': o.name, 'c': [c.name for c in o.users_collection], 'm': sorted({s.material.name for s in o.material_slots if s.material})[:6]}
        k += 1
    REP['n_ids'] = len(ids); json.dump(ids, open(os.path.join(OUT, 'ids.json'), 'w'), indent=0)
    for S in CAMS:
        J = dict(json.load(open(S['path']))) if 'path' in S else {}
        J.update(S.get('cam', {})); W = S.get('W', J.get('W')); H = S.get('H', J.get('H'))
        R = J['R']; C = J['C']; f = J['f']; pp = J['pp']
        M = Matrix((Vector(R[0]), -Vector(R[1]), -Vector(R[2]))).transposed()
        camd.type = 'PERSP'; camd.sensor_fit = 'HORIZONTAL'; camd.sensor_width = 36.0; camd.lens = f * 36.0 / W
        dC = Vector(C).length
        camd.clip_start = max(0.05, dC - 40.0) if dC > 100 else 0.05; camd.clip_end = dC + 60.0 if dC > 100 else 2000
        camd.shift_x = -(pp[0] - W / 2) / W; camd.shift_y = (pp[1] - H / 2) / W
        cam.matrix_world = Matrix.Translation(Vector(C)) @ M.to_4x4()
        sc.render.resolution_x, sc.render.resolution_y = W, H
        # shaded
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
        sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0; sh.curvature_ridge_factor = 1.0; sh.curvature_valley_factor = 1.5
        sh.show_shadows = False; sh.show_specular_highlight = True; sh.show_object_outline = False; sh.show_xray = False
        sc.display.render_aa = '8'
        sc.render.filepath = os.path.join(OUT, S['name'] + '_shd.png'); bpy.ops.render.render(write_still=True)
        # ids
        sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_cavity = False; sh.show_specular_highlight = False
        sc.display.render_aa = 'OFF'
        sc.render.filepath = os.path.join(OUT, S['name'] + '_id.png'); bpy.ops.render.render(write_still=True)
        # r2: 3D points of every object-boundary pixel (ray cast through the pixel centre, must hit the pixel's own object)
        # -> <name>_bx.npz (u, v, id, X) for the cloud camera refinement
        img = bpy.data.images.load(sc.render.filepath, check_existing=False); img.colorspace_settings.name = 'Non-Color'
        px =np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); bpy.data.images.remove(img)
        px = np.flipud(px.reshape(H, W, 4)); q = np.rint(px[..., :3] * 255 / 17).astype(np.int32)
        ID = (q[..., 0] << 8) | (q[..., 1] << 4) | q[..., 2]; ID[px[..., 3] < 0.5] = 0
        pad = np.pad(ID, 1, mode='edge'); edge = np.zeros(ID.shape, bool)
        for nb in (pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]): edge |= (nb != ID)
        edge &= ID > 0; vs, us = np.nonzero(edge)
        name_of = {k: v['o'] for k, v in ids.items()}; dg = bpy.context.evaluated_depsgraph_get()
        Rw = Matrix(R).transposed(); Cv = Vector(C); Xs = np.full((len(us), 3), np.nan, np.float32)
        for i in range(len(us)):
            d = (Rw @ Vector(((us[i] + 0.5 - pp[0]) / f, (vs[i] + 0.5 - pp[1]) / f, 1.0))).normalized(); o = Cv.copy(); want = name_of.get(int(ID[vs[i], us[i]]))
            for _ in range(6):
                hit, loc, nrm, fi, ob, mw = sc.ray_cast(dg, o, d)
                if not hit: break
                if ob.name == want: Xs[i] = loc; break
                o = loc + d * 1e-4
        np.savez_compressed(os.path.join(OUT, S['name'] + '_bx.npz'), u=us.astype(np.int32), v=vs.astype(np.int32), id=ID[vs, us].astype(np.int32), X=Xs)
        REP['shots'].append({'name': S['name'], 'W': W, 'H': H, 'lens_mm': round(camd.lens, 3), 'C': C, 'n_bx': int(len(us)),
                             'bx_hit': round(float(np.isfinite(Xs[:, 0]).mean()), 3) if len(us) else None})
    REP['ok'] = True
except Exception:
    REP['ok'] = False; REP['err'] = traceback.format_exc()[-3000:]
REP['t1'] = time.strftime('%H:%M:%S'); json.dump(REP, open(os.path.join(OUT, 'render_rep.json'), 'w'), indent=1); print('PA_RENDER', REP.get('ok'))
