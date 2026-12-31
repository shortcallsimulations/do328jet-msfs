# DETAILS texture set - UV layout r2 (2026-11-13; the author "Perfect!" on starting the DETAILS set after the WTN normal maps).
# r2: faces hidden against the airframe (within 6 mm of a non-DETAILS exterior mesh and facing into it: antenna / light / probe
#     undersides, ~0.4 m2) are collapsed to the corner texel like the tex_keep faces, so the sheet only carries visible surface;
#     close-up review renders framed on each part's bounding box.
# Background on the main file, saves a REVIEW COPY (compressed, base / new md5) + report + UV dump + test-grid renders. Main never saved.
#   blender -b <main.blend> --python det_uv_build.py -- <out.blend> <render dir>
# Set = texsets_draft DETAILS objects that exist (43: antennas, VOR/LOC, wipers, lights, wx radar dish, probes, static wicks; none has
# a UV map today).  Pipeline as gbe_uv_build r6 (GEAR_BAYS / ENGINE), sheet 2048:
#  1 new UV map 'UV_TEX' on every object; Smart UV Project of the whole set (66 deg) = the islands only, seams from those islands,
#    angle-based unwrap of every island, Average Islands Scale (one texel density)
#  2 density groups (linear factor about each island's centre): probes / AOA / TAT / ice detector 1.25 (close-up walkaround parts);
#    landing lamps 0.8, landing-light wells 0.6 (behind the clear covers); wx radar dish 0.35 (inside the radome); everything else 1.0
#    faces that keep their own material in the export (tex_keep: the clear / coloured lenses, landing-light covers) -> one corner texel
#  3 long islands (> 1.5 m) cut into pieces; thin ring / arc islands cut into 6 sectors (same rules as gbe r6)
#  4 Pack Islands (rotate, concave, margin 0.0015 = 3 px at 2K) -> 0..1
# Extra outputs: <render dir>/det_uv_<REV>.npz (UV triangles of the non-keep faces, object index, material name index) for the UV sheet.
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
from mathutils import Vector
from bpy_extras import bmesh_utils
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REND = a[0], a[1]; os.makedirs(REND, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'sets': {}}
SHEET = 2048; MARGIN = 0.0015; REV = 'r2'
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = _md5(D.filepath)
T = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
SRC = open(r"C:\dev\do328jet\blender\msfs_export.py", encoding='utf-8').read()
import re, ast
def lit(name):
    m = re.search(r'^' + name + r'\s*=\s*', SRC, re.M); i = m.end(); op = SRC[i]; cl = {'{': '}', '[': ']', '(': ')'}[op]; dep = 0; j = i; ins = None
    while True:
        c = SRC[j]
        if ins:
            if c == '\\': j += 1
            elif c == ins: ins = None
        elif c in '\'"': ins = c
        elif c == '#': j = SRC.index('\n', j); continue
        elif c == op: dep += 1
        elif c == cl:
            dep -= 1
            if dep == 0: break
        j += 1
    return ast.literal_eval(SRC[i:j + 1])
KEEP = set()
for nm in ('GLASS_OVR', 'GLASS_PBR', 'GAUGE_MAT', 'REG_MAT', 'ILT'): KEEP |= set(lit(nm))
KEEP |= set(re.findall(r"^GLASS_OVR\['([^']+)'\]\s*=", SRC, re.M))
def tex_keep(m):
    return m is not None and (m.name in KEEP or m.diffuse_color[3] < 0.999 or any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))
def det_factor(n):
    if n.startswith('PROBE_'): return 1.25
    if n.startswith('LIGHT_LandingLamp'): return 0.8
    if n.startswith('LIGHT_LandingWell'): return 0.6
    if n == 'NAV_WxRadarAntenna': return 0.35
    return 1.0
SETS = {'DETAILS': (list(T['DETAILS']['objects']), det_factor)}
KEEPM = {}; HID = {}
def dead(o, f):
    k = KEEPM[o.name]
    return k[min(f.material_index, len(k) - 1)] or f.index in HID.get(o.name, ())
def hidden_faces(objs, dmax=0.006, dot=-0.6):
    # r2: polygons within dmax of a non-DETAILS exterior mesh whose normal faces into that mesh (undersides on the skin)
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); names = {o.name for o in objs}; cache = {}; out = {}; rep = {}
    def wbb(o):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return Vector([min(v[i] for v in bb) for i in range(3)]), Vector([max(v[i] for v in bb) for i in range(3)])
    cand = [o for o in D.objects if o.type == 'MESH' and o.name not in names and not o.hide_render and not o.name.startswith(('CKPT_', 'CAB_', 'BAG_'))]
    cbb = {o.name: wbb(o) for o in cand}
    def tree(o):
        if o.name not in cache:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            cache[o.name] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear()
        return cache[o.name]
    for o in objs:
        a, b = wbb(o)
        if (b - a).length > 2.0: continue                     # LIGHT_Emergency: flush lenses spread over the whole fuselage, tiny area
        hs = [c for c in cand if all(cbb[c.name][0][i] - 0.05 <= b[i] and a[i] <= cbb[c.name][1][i] + 0.05 for i in range(3))]
        trees = [tree(c) for c in hs]; mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed(); s_ = set(); ah = 0.0
        for p in o.data.polygons:
            c = mw @ p.center; nn = (nm @ p.normal).normalized()
            for t in trees:
                r = t.find_nearest(c, dmax)
                if r[0] is not None and nn.dot(r[1]) < dot:
                    s_.add(p.index); ah += p.area; break
        out[o.name] = s_; rep[o.name] = {'hidden_faces': len(s_), 'hidden_m2': round(ah, 4), 'hosts': [c.name for c in hs][:8]}
    return out, rep
try:
    bpy.context.scene.frame_set(0)
    for sname, (names, fac) in SETS.items():
        objs = [D.objects[n] for n in names if D.objects.get(n) is not None and D.objects[n].type == 'MESH']
        R['missing'] = [n for n in names if D.objects.get(n) is None]
        for o in objs: KEEPM[o.name] = [tex_keep(m) for m in (o.data.materials or [None])]
        HID, R['hidden'] = hidden_faces(objs); R['hidden_m2'] = round(sum(v['hidden_m2'] for v in R['hidden'].values()), 3)
        for o in objs:
            if o.data.uv_layers.get('UV_TEX') is not None: raise RuntimeError(o.name + ' has UV_TEX already')
            if o.data.users > 1: raise RuntimeError(o.name + ' mesh shared')
            uv = o.data.uv_layers.new(name='UV_TEX'); o.data.uv_layers.active = uv
        vl = bpy.context.view_layer
        for x in vl.objects: x.select_set(False)
        for o in objs:
            o.hide_set(False); o.select_set(True)
        vl.objects.active = objs[0]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.reveal(); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
        bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=True, margin=0.0)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        _ua = 0.0; _a3 = 0.0
        for o in objs:
            uvl = o.data.uv_layers['UV_TEX'].data
            for p in o.data.polygons:
                u = [uvl[i].uv for i in p.loop_indices]; _a3 += p.area
                for k in range(1, len(u) - 1): _ua += abs((u[k].x - u[0].x) * (u[k + 1].y - u[0].y) - (u[k + 1].x - u[0].x) * (u[k].y - u[0].y)) * 0.5
        RPM = math.sqrt(_ua / max(_a3, 1e-12)); LMAX = 1.5
        rep = {}
        for o in objs:
            f = fac(o.name); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.faces.index_update(); ul = bm.loops.layers.uv['UV_TEX']
            keep = [tex_keep(m) for m in (me.materials or [None])]
            nk = 0
            for fc in bm.faces:
                if dead(o, fc):
                    for l in fc.loops: l[ul].uv = (0.0005, 0.0005)
                    nk += 1
            if f != 1.0:
                for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
                    isl = [fc for fc in isl if not dead(o, fc)]
                    if not isl: continue
                    ls = [l for fc in isl for l in fc.loops]; cx = sum(l[ul].uv.x for l in ls) / len(ls); cy = sum(l[ul].uv.y for l in ls) / len(ls)
                    for l in ls: l[ul].uv = (cx + (l[ul].uv.x - cx) * f, cy + (l[ul].uv.y - cy) * f)
            ncut = 0
            for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
                isl = [fc for fc in isl if not dead(o, fc)]
                if len(isl) < 2: continue
                ls = [l for fc in isl for l in fc.loops]; P = [(l[ul].uv.x, l[ul].uv.y) for l in ls]
                cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
                sxx = sum((p[0] - cx) ** 2 for p in P); syy = sum((p[1] - cy) ** 2 for p in P); sxy = sum((p[0] - cx) * (p[1] - cy) for p in P)
                ang = 0.5 * math.atan2(2 * sxy, sxx - syy); ax = (math.cos(ang), math.sin(ang)); px_ = (-ax[1], ax[0])
                tt = [(p[0] - cx) * ax[0] + (p[1] - cy) * ax[1] for p in P]; ww = [(p[0] - cx) * px_[0] + (p[1] - cy) * px_[1] for p in P]
                L_m = (max(tt) - min(tt)) / (RPM * f); W = max(ww) - min(ww)
                if L_m <= LMAX: continue
                nb = int(math.ceil(L_m / LMAX)); t0 = min(tt); seg = (max(tt) - t0) / nb
                for fc in isl:
                    ct = sum(((l[ul].uv.x - cx) * ax[0] + (l[ul].uv.y - cy) * ax[1]) for l in fc.loops) / len(fc.loops)
                    k = min(nb - 1, int((ct - t0) / seg))
                    if k == 0: continue
                    dx = px_[0] * k * (W + 4 * seg); dy = px_[1] * k * (W + 4 * seg)
                    for l in fc.loops: l[ul].uv = (l[ul].uv.x + dx, l[ul].uv.y + dy)
                ncut += 1
            nring = 0
            for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
                isl = [fc for fc in isl if not dead(o, fc)]
                if len(isl) < 6: continue
                ls = [l for fc in isl for l in fc.loops]
                xs = [l[ul].uv.x for l in ls]; ys = [l[ul].uv.y for l in ls]; bw = max(xs) - min(xs); bh = max(ys) - min(ys)
                if max(bw, bh) / (RPM * f) < 0.12: continue
                ar = 0.0
                for fc in isl:
                    u = [l[ul].uv for l in fc.loops]
                    for kk in range(1, len(u) - 1): ar += abs((u[kk].x - u[0].x) * (u[kk + 1].y - u[0].y) - (u[kk + 1].x - u[0].x) * (u[kk].y - u[0].y)) * 0.5
                if ar > 0.20 * bw * bh: continue
                cx = 0.5 * (max(xs) + min(xs)); cy = 0.5 * (max(ys) + min(ys)); sh = 1.3 * max(bw, bh)
                for fc in isl:
                    fx = sum(l[ul].uv.x for l in fc.loops) / len(fc.loops); fy = sum(l[ul].uv.y for l in fc.loops) / len(fc.loops)
                    k6 = int(((math.atan2(fy - cy, fx - cx) + math.pi) / (2 * math.pi)) * 6) % 6
                    if k6 == 0: continue
                    for l in fc.loops: l[ul].uv = (l[ul].uv.x + k6 * sh, l[ul].uv.y)
                nring += 1
            nisl = len(bmesh_utils.bmesh_linked_uv_islands(bm, ul))
            bm.to_mesh(me); bm.free(); rep[o.name] = {'factor': f, 'faces': len(me.polygons), 'keep_faces': nk, 'islands_cut': ncut, 'rings_cut': nring, 'islands': nisl}
        for x in vl.objects: x.select_set(False)
        for o in objs: o.select_set(True)
        vl.objects.active = objs[0]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in objs:
            keep = [tex_keep(m) for m in (o.data.materials or [None])]
            for p in o.data.polygons: p.select = not dead(o, p)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.select_all(action='SELECT')
        try:
            bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                                    margin_method='FRACTION', margin=MARGIN, pin=False, shape_method='CONCAVE')
        except TypeError:
            bpy.ops.uv.pack_islands(rotate=True, margin=MARGIN)
        bpy.ops.object.mode_set(mode='OBJECT')
        tot_uv = 0.0; tot_3d = 0.0
        import numpy as np
        TRI = []; TOB = []; TMT = []; MATN = []
        for oi, o in enumerate(objs):
            me = o.data; uvl = me.uv_layers['UV_TEX'].data; keep = [tex_keep(m) for m in (me.materials or [None])]
            a3 = 0.0; au = 0.0; umin = [9, 9]; umax = [-9, -9]; nflip = 0
            for p in me.polygons:
                if dead(o, p): continue
                a3 += p.area
                uvs = [uvl[li].uv for li in p.loop_indices]
                s = 0.0
                for k in range(1, len(uvs) - 1):
                    s += abs((uvs[k].x - uvs[0].x) * (uvs[k + 1].y - uvs[0].y) - (uvs[k + 1].x - uvs[0].x) * (uvs[k].y - uvs[0].y)) * 0.5
                    TRI.append([[uvs[0].x, uvs[0].y], [uvs[k].x, uvs[k].y], [uvs[k + 1].x, uvs[k + 1].y]]); TOB.append(oi)
                    mn = me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else '-'
                    if mn not in MATN: MATN.append(mn)
                    TMT.append(MATN.index(mn))
                au += s
                for u in uvs:
                    umin = [min(umin[0], u.x), min(umin[1], u.y)]; umax = [max(umax[0], u.x), max(umax[1], u.y)]
                sa = sum((uvs[k].x * uvs[(k + 1) % len(uvs)].y - uvs[(k + 1) % len(uvs)].x * uvs[k].y) for k in range(len(uvs)))
                nflip += sa < 0
            rep[o.name].update({'flipped': nflip, 'area_m2': round(a3, 4), 'px_per_m': round(SHEET * math.sqrt(au / a3), 1) if a3 > 0 else None,
                                'uv_min': [round(x, 4) for x in umin], 'uv_max': [round(x, 4) for x in umax]})
            tot_uv += au; tot_3d += a3
        np.savez_compressed(os.path.join(REND, 'det_uv_%s.npz' % REV), tri=np.array(TRI, np.float32), obj=np.array(TOB, np.int16), mat=np.array(TMT, np.int16),
                            objn=np.array([o.name for o in objs]), matn=np.array(MATN))
        R['sets'][sname] = {'rpm': RPM, 'objects': len(objs), 'uv_used': round(tot_uv, 4), 'area_m2': round(tot_3d, 3), 'sheet': SHEET, 'per_object': rep}
        for o in objs: o['tex_set_uv'] = 'det %s 2026-11-13: UV_TEX for texture set %s (det_uv_build.py)' % (REV, sname)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1)
json.dump(R, open(os.path.join(REND, 'det_uv_%s_report.json' % REV), 'w'), indent=1)
# ---- test-grid renders (scene changes after the save; nothing is saved) ----
if R.get('ok'):
    try:
        img = D.images.new('GRID', 2048, 2048); img.generated_type = 'COLOR_GRID'
        mat = D.materials.new('GRID_TEST'); mat.use_nodes = True; nt = mat.node_tree
        bs = nt.nodes.get('Principled BSDF'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; nt.links.new(uvn.outputs['UV'], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
        for sname, (names, fac) in SETS.items():
            for n in names:
                o = D.objects.get(n)
                if o is None or o.type != 'MESH': continue
                for i, ms in enumerate(o.material_slots):
                    if not tex_keep(ms.material): ms.material = mat
        sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
        sc.display.shading.show_cavity = False; sc.render.resolution_x, sc.render.resolution_y = 900, 600; sc.render.resolution_percentage = 100
        sc.display.render_aa = '8'
        cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
        # r2: views framed on each part's world bounding box (frame 0): name: (objects, view direction (from target to camera), fov,
        #     objects hidden for this view, solo, near-point (target the nearest vertex of the first object instead, radius 0.12 m))
        COV = ['LIGHT_LandingCover_L', 'LIGHT_LandingCover_R']
        V = {'pitot_aoa_lh': (['PROBE_Pitot_L', 'PROBE_Pitot_STBY', 'PROBE_AOA_L'], (1.0, -0.55, -0.1), 30, [], False, None),
             'pitot_rh': (['PROBE_Pitot_R'], (-1.0, -0.6, -0.25), 30, [], False, None),
             'tat': (['PROBE_TAT'], (0.7, -0.8, 0.5), 30, [], False, None),
             'ice_det': (['PROBE_IceDetector'], (-0.8, -0.6, -0.4), 30, [], False, None),
             'wiper_lh': (['FUS_Wiper_L'], (0.55, -1.0, 0.8), 32, [], False, None),
             'belly_ant_fwd': (['ANT_ATC1', 'ANT_ATC2', 'ANT_MKR', 'ANT_TCAS_Bot'], (0.55, -0.35, -1.0), 34, [], False, None),
             'belly_ant_mid': (['ANT_DME1', 'ANT_PLATE_6_9', 'ANT_ADF1', 'ANT_VHF2'], (0.8, -0.2, -1.0), 34, [], False, None),
             'top_ant_fwd': (['ANT_TCAS_Top', 'ANT_ATC_Top', 'ANT_GPS'], (0.6, -0.35, 1.0), 34, [], False, None),
             'vhf1': (['ANT_VHF1'], (1.0, -0.4, 0.35), 30, [], False, None),
             'elt': (['ANT_ELT'], (0.8, -0.5, 1.0), 30, [], False, None),
             'vorloc_lh': (['ANT_VORLOC_L'], (1.0, -0.35, 0.45), 30, [], False, None),
             'beacon_logo': (['LIGHT_BeaconTop', 'LIGHT_Logo_L'], (0.7, -0.6, 0.8), 30, [], False, None),
             'landing_lh': (['LIGHT_LandingWell_L', 'LIGHT_LandingLamp_L'], (0.9, -0.7, -0.6), 32, COV, False, None),
             'wing_insp_lh': (['LIGHT_WingInsp_L'], (1.0, 0.35, 0.25), 30, [], False, None),
             'acl_belly': (['LIGHT_ACLBottom'], (0.6, -0.4, -1.0), 30, [], False, None),
             'emergency_lh': (['LIGHT_Emergency'], (1.0, -0.2, 0.15), 30, [], False, (1.3, 9.5, 2.6)),
             'wingtip_lh': (['LIGHT_WingTip_L'], (0.7, -1.0, 0.5), 30, [], False, None),
             'wicks_lh': (['WING_StaticWicks_L'], (0.25, 0.7, 1.0), 40, [], False, None),
             'radar': (['NAV_WxRadarAntenna'], (0.8, -1.0, 0.35), 34, [], True, None)}
        base_hide = {o.name: o.hide_render for o in D.objects}
        R['views'] = {}
        for vn, (ON, dv, fov, hid, solo, near) in V.items():
            ON = [n for n in ON if D.objects.get(n)]
            if not ON: continue
            for o in D.objects: o.hide_render = base_hide[o.name]
            for n in hid:
                if D.objects.get(n): D.objects[n].hide_render = True
            if solo:
                for o in D.objects:
                    if o.type in ('MESH', 'CURVE') and o.name not in ON: o.hide_render = True
            if near:
                o0 = D.objects[ON[0]]; pn = Vector(near); ctr = min((o0.matrix_world @ v.co for v in o0.data.vertices), key=lambda q: (q - pn).length); rad = 0.12
            else:
                pts = [D.objects[n].matrix_world @ Vector(c) for n in ON for c in D.objects[n].bound_box]
                mn = Vector([min(q[i] for q in pts) for i in range(3)]); mx = Vector([max(q[i] for q in pts) for i in range(3)])
                ctr = (mn + mx) * 0.5; rad = max((mx - mn).length * 0.5, 0.03)
            dist = rad * 1.25 / math.sin(math.radians(fov) * 0.5); C = ctr + Vector(dv).normalized() * dist
            cam.location = C; cam.rotation_euler = (ctr - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
            R['views'][vn] = [round(x, 3) for x in list(C) + list(ctr)]
            sc.render.filepath = os.path.join(REND, 'det_%s_%s.png' % (REV, vn)); bpy.ops.render.render(write_still=True)
        R['renders'] = list(V)
    except Exception:
        R['render_err'] = traceback.format_exc()[-2000:]
    json.dump(R, open(OUT + '.json', 'w'), indent=1)
    json.dump(R, open(os.path.join(REND, 'det_uv_%s_report.json' % REV), 'w'), indent=1)
print('DET_UV_DONE', R.get('ok'))
