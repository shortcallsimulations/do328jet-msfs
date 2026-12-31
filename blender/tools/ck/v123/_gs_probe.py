# DO328JET v1.23 - glareshield end / window frame transition probe (the author 2026-10-25, two screenshots from the seats: "we are very close
# but not quite there yet on the window frame to glareshield transition").  Read-only on the given file.
#   blender -b <file.blend> --factory-startup --python _gs_probe.py -- <args.json> <out_dir>
# args: {"views": [{"name", "cam", "tgt", "lens", "W", "H", "mode": "mat" | "id"}],
#        "probe": [{"name", "eye", "tgt", "half_deg", "n"}]  - ray fans from an eye: every first hit (visible surface point) is checked for
#        another surface within ZF_TOL along its normal (z-fight candidates) and the first hits are counted per object}
import bpy, sys, os, json, math, traceback, random
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; ARGS = json.load(open(a[0])); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'views': [], 'probe': {}}
ZF_TOL = 0.0006          # m: another surface this close along the normal = z-fight candidate (sim TAA + depth)
HIDE = lambda o: (o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_', 'INT_EnvOccluder', 'GLASS_')) or o.name.endswith('_Lit')
                  or 'Click' in o.name or o.type == 'LIGHT' or 'Glass' in o.name or 'Rain' in o.name)
try:
    sc.frame_set(0)
    for o in D.objects:
        if o.animation_data: o.animation_data.action = None
        if HIDE(o): o.hide_render = True
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_object_outline = False; sh.show_specular_highlight = True
    sc.view_settings.view_transform = 'Standard'
    cd = D.cameras.new('GSP'); cam = D.objects.new('GSP', cd); sc.collection.objects.link(cam); sc.camera = cam
    for v in ARGS.get('views', []):
        sh.color_type = 'RANDOM' if v.get('mode') == 'id' else 'MATERIAL'
        C, T = Vector(v['cam']), Vector(v['tgt'])
        M = (T - C).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); M.translation = C
        cam.matrix_world = M; cd.lens = float(v.get('lens', 30)); cd.sensor_width = 36; cd.clip_start = 0.005; cd.clip_end = 30
        sc.render.resolution_x, sc.render.resolution_y = int(v.get('W', 1600)), int(v.get('H', 700)); sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(OUT, '%s.png' % v['name']); bpy.ops.render.render(write_still=True)
        R['views'].append(v['name'])
    # ---- probe: visible surfaces from an eye + z-fight candidates
    dg = bpy.context.evaluated_depsgraph_get()
    def first_hit(o, d, maxd=3.0):
        org = o; trav = 0.0
        for _ in range(12):
            hit, loc, nrm, idx, obj, _m = sc.ray_cast(dg, org, d, distance=maxd - trav)
            if not hit: return None
            if HIDE(obj) or obj.hide_render: org = loc + d * 1e-5; trav = (loc - o).length; continue
            return loc, nrm, obj, idx
        return None
    for pr in ARGS.get('probe', []):
        E, T = Vector(pr['eye']), Vector(pr['tgt']); fwd = (T - E).normalized()
        right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
        n = int(pr.get('n', 120)); hd = math.radians(pr.get('half_deg', 12))
        seen = {}; zf = {}; zf_pts = []
        for i in range(n):
            for j in range(n):
                ax = (i / (n - 1) * 2 - 1) * hd; ay = (j / (n - 1) * 2 - 1) * hd
                d = (fwd + right * math.tan(ax) + up * math.tan(ay)).normalized()
                h = first_hit(E, d)
                if not h: continue
                loc, nrm, obj, idx = h
                seen[obj.name] = seen.get(obj.name, 0) + 1
                nn = nrm if nrm.dot(d) < 0 else -nrm
                # anything else within ZF_TOL behind or in front of this point along the normal?
                o2 = loc + nn * ZF_TOL; d2 = -nn; used = 0.0; found = None
                for _ in range(8):                      # walk the 2 x ZF_TOL segment through the point, skipping the object itself
                    hit2, l2, n2, i2, ob2, _m = sc.ray_cast(dg, o2, d2, distance=2 * ZF_TOL - used)
                    if not hit2: break
                    used = (l2 - (loc + nn * ZF_TOL)).dot(d2)
                    if ob2.name != obj.name and not HIDE(ob2) and not ob2.hide_render and abs(n2.dot(nn)) > 0.9:
                        found = (ob2, l2); break
                    if ob2.name == obj.name and i2 != idx and abs((l2 - loc).dot(nn)) > 2e-6 and abs(n2.dot(nn)) > 0.9:
                        found = (ob2, l2); break             # two layers of the same mesh
                    o2 = l2 + d2 * 1e-6
                if found:
                    ob2, l2 = found
                    key = '%s | %s' % tuple(sorted((obj.name, ob2.name)))
                    zf[key] = zf.get(key, 0) + 1
                    if len(zf_pts) < 6000: zf_pts.append([key, [round(c, 4) for c in loc], round((l2 - loc).dot(nn) * 1000, 3)])
        R['probe'][pr['name']] = {'rays': n * n, 'seen': dict(sorted(seen.items(), key=lambda t: -t[1])[:40]),
                                  'zfight': dict(sorted(zf.items(), key=lambda t: -t[1])), 'zf_pts': zf_pts}
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(os.path.join(OUT, '_gs_probe.json'), 'w'), indent=1); print('GS_PROBE', R.get('ok'))
