# GEAR_BAYS + ENGINE texture sets - UV layout r6 (2026-11-13; the author: "continue with all of the rest of the painter tasks"; plan: two 4K sets).
# Background on the main file, saves a REVIEW COPY (compressed, base / new md5) + report + test-grid renders. Main never saved.
#   blender -b <main.blend> --python gbe_uv_build.py -- <out.blend> <render dir>
# Per set: the texsets_draft objects (GEAR_BAYS without the 10 gear doors - their outer skin is FUSELAGE via tex_slots - and without the
# gauge dial / glass / needle / sight-glass parts, which keep flat materials) get a new UV map 'UV_TEX' (none of them has one):
#  1 Smart UV Project per set (all objects together, 66 deg, no margin) = the ISLANDS only; r5: seams from those islands, then an
#    angle-based unwrap of every island (r1-r4 kept the planar projections: cylinder bands - tyre treads, tubes, fan / exhaust
#    rings - came out as zero-width rings in UV) -> 2 Average Islands Scale (one texel density)
#  3 density groups: islands scaled about their own centre (linear factor; full = 1.0):
#      GEAR_BAYS: gear legs / struts / actuators / wheels / brakes / tyres 1.0; gear wells + well liners 0.55; service bays (BAY_*) 0.5
#      ENGINE   : fan + spinner 1.15; fan case / inlet duct 0.8; exhaust 1.0; core under the cowl (cases, accessories, ducts, harness,
#                 mounts, cowl-rod sockets) 0.55
#     faces that keep their own material in the export (tex_keep: glass, seals, latch bezels ...) are collapsed to one corner texel
#  3b r2: islands longer than 1.5 m (r3; 0.45 in r2) (tubes, cables, springs, long frames unwrap as one strip and capped the pack at ~4 % / 17 % of the sheet)
#     are cut into <= 0.45 m pieces along their long axis (per-face bins, pieces moved apart so they pack separately)
#  3c r6: thin ring / arc islands (flat annuli: tyre groove walls, flanges, case rings - UV area < 20 % of their box, box > 0.12 m)
#     are cut into 6 sectors round their centre so the packer can use the space inside them (r5 left ~40 % of the sheet in ring holes)
#  4 Pack Islands (rotate, concave shapes, margin 0.0006 = 2.5 px at 4K (r4; 0.001 in r3); r1/r2's 10 px x ~50k small islands filled the sheet with margins) -> 0..1
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
from mathutils import Vector
from bpy_extras import bmesh_utils
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REND = a[0], a[1]; os.makedirs(REND, exist_ok=True)
D = bpy.data; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'sets': {}}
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
DOORS = {'MLG_DoorLower_L', 'MLG_DoorMiddle_L', 'MLG_DoorUpper_L', 'MLG_DoorLower_R', 'MLG_DoorMiddle_R', 'MLG_DoorUpper_R',
         'NLG_FrontDoor_L', 'NLG_FrontDoor_R', 'NLG_RearDoor_L', 'NLG_RearDoor_R'}
def gb_factor(n):
    if n.startswith('BAY_'): return 0.5
    if 'Bay' in n or 'WellLiner' in n: return 0.55
    return 1.0
def eng_factor(n):
    if 'FanStatic' in n: return 0.8
    if n.startswith('ENG_Fan_'): return 1.15
    if 'Exhaust' in n: return 1.0
    return 0.55
SETS = {'GEAR_BAYS': ([n for n in T['GEAR_BAYS']['objects'] if n not in DOORS and not any(k in n for k in ('_Dial', '_Glass', '_Needle', 'SightGlass', 'SightFluid'))], gb_factor),
        'ENGINE': (list(T['ENGINE']['objects']), eng_factor)}
try:
    bpy.context.scene.frame_set(0)
    for sname, (names, fac) in SETS.items():
        objs = [D.objects[n] for n in names if D.objects.get(n) is not None and D.objects[n].type == 'MESH']
        for o in objs:
            if o.data.uv_layers.get('UV_TEX') is not None: raise RuntimeError(o.name + ' has UV_TEX already')
            if o.data.users > 1: raise RuntimeError(o.name + ' mesh shared')
            uv = o.data.uv_layers.new(name='UV_TEX'); o.data.uv_layers.active = uv
        vl = bpy.context.view_layer
        for x in vl.objects: x.select_set(False)
        for o in objs: o.select_set(True)
        vl.objects.active = objs[0]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
        bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=True, margin=0.0)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        # UV-per-metre ratio after Average Islands Scale (uniform density): sqrt(UV area / 3D area) over the set
        _ua = 0.0; _a3 = 0.0
        for o in objs:
            uvl = o.data.uv_layers['UV_TEX'].data
            for p in o.data.polygons:
                u = [uvl[i].uv for i in p.loop_indices]; _a3 += p.area
                for k in range(1, len(u) - 1): _ua += abs((u[k].x - u[0].x) * (u[k + 1].y - u[0].y) - (u[k + 1].x - u[0].x) * (u[k].y - u[0].y)) * 0.5
        RPM = math.sqrt(_ua / max(_a3, 1e-12)); LMAX = 1.5
        # density groups + tex_keep collapse + long-island cuts (bmesh per object)
        rep = {}
        for o in objs:
            f = fac(o.name); me = o.data; bm = bmesh.new(); bm.from_mesh(me); ul = bm.loops.layers.uv['UV_TEX']
            keep = [tex_keep(m) for m in (me.materials or [None])]
            nk = 0
            for fc in bm.faces:
                if keep[min(fc.material_index, len(keep) - 1)]:
                    for l in fc.loops: l[ul].uv = (0.0005, 0.0005)
                    nk += 1
            if f != 1.0:
                live = [fc for fc in bm.faces if not keep[min(fc.material_index, len(keep) - 1)]]
                for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
                    isl = [fc for fc in isl if not keep[min(fc.material_index, len(keep) - 1)]]
                    if not isl: continue
                    ls = [l for fc in isl for l in fc.loops]; cx = sum(l[ul].uv.x for l in ls) / len(ls); cy = sum(l[ul].uv.y for l in ls) / len(ls)
                    for l in ls: l[ul].uv = (cx + (l[ul].uv.x - cx) * f, cy + (l[ul].uv.y - cy) * f)
            # r2: cut long islands (length measured in metres via the set's UV-per-metre ratio RPM, computed before this loop)
            ncut = 0
            for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
                isl = [fc for fc in isl if not keep[min(fc.material_index, len(keep) - 1)]]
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
                    dx = px_[0] * k * (W + 4 * seg) ; dy = px_[1] * k * (W + 4 * seg)
                    for l in fc.loops: l[ul].uv = (l[ul].uv.x + dx, l[ul].uv.y + dy)
                ncut += 1
            # r6: ring / arc islands -> 6 sectors
            nring = 0
            for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
                isl = [fc for fc in isl if not keep[min(fc.material_index, len(keep) - 1)]]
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
        # pack
        for x in vl.objects: x.select_set(False)
        for o in objs: o.select_set(True)
        vl.objects.active = objs[0]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        # do not pack the collapsed tex_keep faces: deselect them
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in objs:
            keep = [tex_keep(m) for m in (o.data.materials or [None])]
            for p in o.data.polygons: p.select = not keep[min(p.material_index, len(keep) - 1)]
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.select_all(action='SELECT')
        try:
            bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                                    margin_method='FRACTION', margin=0.0006, pin=False, shape_method='CONCAVE')
        except TypeError:
            bpy.ops.uv.pack_islands(rotate=True, margin=0.0025)
        bpy.ops.object.mode_set(mode='OBJECT')
        # report: texel density per object at 4096, uv bounds, used fraction
        tot_uv = 0.0; tot_3d = 0.0
        for o in objs:
            me = o.data; uvl = me.uv_layers['UV_TEX'].data; keep = [tex_keep(m) for m in (me.materials or [None])]
            a3 = 0.0; au = 0.0; umin = [9, 9]; umax = [-9, -9]
            for p in me.polygons:
                if keep[min(p.material_index, len(keep) - 1)]: continue
                a3 += p.area
                uvs = [uvl[li].uv for li in p.loop_indices]
                s = 0.0
                for k in range(1, len(uvs) - 1):
                    s += abs((uvs[k].x - uvs[0].x) * (uvs[k + 1].y - uvs[0].y) - (uvs[k + 1].x - uvs[0].x) * (uvs[k].y - uvs[0].y)) * 0.5
                au += s
                for u in uvs:
                    umin = [min(umin[0], u.x), min(umin[1], u.y)]; umax = [max(umax[0], u.x), max(umax[1], u.y)]
            nflip = 0
            for p in me.polygons:
                if keep[min(p.material_index, len(keep) - 1)] or len(p.loop_indices) < 3: continue
                u = [uvl[li].uv for li in p.loop_indices]
                sa = sum((u[k].x * u[(k + 1) % len(u)].y - u[(k + 1) % len(u)].x * u[k].y) for k in range(len(u)))
                nflip += sa < 0
            rep[o.name].update({'flipped': nflip, 'area_m2': round(a3, 4), 'px_per_m': round(4096 * math.sqrt(au / a3), 1) if a3 > 0 else None,
                                'uv_min': [round(x, 4) for x in umin], 'uv_max': [round(x, 4) for x in umax]})
            tot_uv += au; tot_3d += a3
        R['sets'][sname] = {'rpm': RPM, 'objects': len(objs), 'uv_used': round(tot_uv, 4), 'area_m2': round(tot_3d, 2), 'per_object': rep}
        for o in objs: o['tex_set_uv'] = 'gbe r6 2026-11-13: UV_TEX for texture set %s (gbe_uv_build.py)' % sname
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1)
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
        sc.display.shading.show_cavity = False; sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.resolution_percentage = 100
        sc.display.render_aa = '8'
        for o in D.objects:
            if o.name.startswith(('NAC_CowlDoor', 'NAC_DoorL', 'NAC_DoorR', 'NAC_CowlRod', 'NAC_OilDoor')): o.hide_render = True
        cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02
        V = {'mlg_lh': ((3.4, 9.6, 0.75), (1.25, 11.6, 1.35), 34), 'mlg_wheel': ((2.6, 10.6, 0.55), (1.3, 11.5, 0.6), 30),
             'nlg_lh': ((2.4, 0.9, 0.85), (0.2, 3.3, 1.45), 36), 'gear_lh': ((5.2, 8.6, 0.9), (1.3, 12.4, 1.2), 46),
             'mlg_well': ((1.6, 11.4, -0.3), (1.1, 11.4, 1.6), 60), 'fan_lh': ((3.55, 4.4, 3.0), (3.55, 7.6, 3.0), 30),
             'exhaust_lh': ((3.4, 13.8, 2.5), (3.55, 10.4, 3.0), 26), 'core_lh': ((6.3, 8.6, 3.4), (3.55, 8.8, 3.0), 44),
             'core_lh_low': ((5.6, 9.6, 1.6), (3.55, 8.8, 2.9), 44)}
        for vn, (C, Tg, fov) in V.items():
            cam.location = C; cam.rotation_euler = (Vector(Tg) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
            sc.render.filepath = os.path.join(REND, 'gbe_r6_%s.png' % vn); bpy.ops.render.render(write_still=True)
        R['renders'] = list(V)
    except Exception:
        R['render_err'] = traceback.format_exc()[-2000:]
    json.dump(R, open(OUT + '.json', 'w'), indent=1)
print('GBE_UV_DONE', R.get('ok'))
