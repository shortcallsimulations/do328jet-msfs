# GSE texture set - UV layout r1 (2026-11-24; the author: "When you open painter you can also texture our new ground service equipment. The air
# hoses typically have a black stripe on them").  Set GSE = GSE_GPU, GSE_GPU_Cable, GSE_ACU, GSE_ACU_Hose, GSE_ASU, GSE_ASU_Hose (no UV map today).
# Background on the main file, saves a REVIEW COPY (compressed, base / new md5) + report + test-grid renders.  Main never saved.
#   blender -b <main.blend> --python gse_uv_build.py -- <out.blend> <render dir>
# Pipeline as gbe_uv_build r6 / det_uv_build r2, sheet 4096:
#  1 new UV map 'UV_TEX'; Smart UV Project of the whole set (66 deg) = islands, seams from them, angle-based unwrap, Average Islands Scale
#  2 HOSES / CABLE (the tube() faces: rings of seg verts): analytic strip UVs instead (x = arc length along the centreline, y = angle x
#    radius; metres x the set's UV-per-metre) - no distortion, the seam along one side; density x1.6 (hoses) / x1.4 (cable) - seen up close
#  3 density groups: tyres x0.6, rims x0.8; faces facing the ground (normal z < -0.7) below 0.6 m -> one dark texel (never seen)
#  4 long islands (> 1.5 m) cut into pieces; thin ring / arc islands (tyres) cut into 6 sectors (gbe r6 rules)
#  5 Pack Islands (rotate, concave, margin 0.001 = 4 px at 4K) -> 0..1; then the underside texel = an empty 8 x 8 px spot of the packed sheet
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
import numpy as np
from mathutils import Vector
from bpy_extras import bmesh_utils
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REND = a[0], a[1]; os.makedirs(REND, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S')}
SHEET = 4096; REV = 'r2'; TAG = 'gse_tex r2 2026-11-24'
# r2 (2026-11-24): step 0 - tube faces wound INWARD are reversed first.  GSE_ASU_Hose's tube (gse_build tube(), deployed v1.99G) had every
#     face normal pointing into the hose (closed component with negative signed volume; the r1 Painter AO bake came out black on it; in
#     the sim a single-sided material shows the inside of the far wall).  No custom normals on the tubes (checked), so reversing is clean.
NAMES = ['GSE_GPU', 'GSE_GPU_Cable', 'GSE_ACU', 'GSE_ACU_Hose', 'GSE_ASU', 'GSE_ASU_Hose']
TUBES = {'GSE_ACU_Hose': ('M_GSE_Hose', 14, 1.6), 'GSE_ASU_Hose': ('M_GSE_Dark', 12, 1.6), 'GSE_GPU_Cable': ('M_GSE_Cable', 10, 1.4)}
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = _md5(D.filepath)
def mat_factor(mn):
    return {'M_GSE_Tyre': 0.6, 'M_GSE_Rim': 0.8}.get(mn, 1.0)
try:
    bpy.context.scene.frame_set(0)
    objs = [D.objects[n] for n in NAMES]
    R['tube_winding'] = {}                                                # 0 (r2): inward-wound tube faces -> reversed
    for nm, (tm, seg, tf) in TUBES.items():
        me = D.objects[nm].data; mi = [m.name if m else '' for m in me.materials].index(tm)
        if me.has_custom_normals: raise RuntimeError(nm + ' has custom normals')
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); fs = [f for f in bm.faces if f.material_index == mi]
        vs = sorted({v.index for f in fs for v in f.verts}); v0 = vs[0]; nr = len(vs) // seg
        cen = [sum((bm.verts[v0 + i * seg + k].co for k in range(seg)), Vector()) / seg for i in range(nr)]
        out = 0
        for f in fs:
            c0 = sum((cen[(v.index - v0) // seg] for v in f.verts), Vector()) / len(f.verts)
            out += (f.calc_center_median() - c0).dot(f.normal) > 0
        fr = out / max(len(fs), 1); R['tube_winding'][nm] = {'faces': len(fs), 'outward_frac': round(fr, 3), 'reversed': fr < 0.05}
        if 0.05 <= fr < 0.95: raise RuntimeError('%s: mixed tube winding (%.2f outward)' % (nm, fr))
        if fr < 0.05:
            bmesh.ops.reverse_faces(bm, faces=fs, flip_multires=False); bm.to_mesh(me); me.update()
        bm.free()
    for o in objs:
        if o.data.uv_layers.get('UV_TEX') is not None: raise RuntimeError(o.name + ' has UV_TEX already')
        if o.data.users > 1: raise RuntimeError(o.name + ' mesh shared')
        if o.name in TUBES and any(abs(o.matrix_world[i][j] - (1.0 if i == j else 0.0)) > 1e-6 for i in range(4) for j in range(4)): raise RuntimeError(o.name + ' not identity')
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
    _ua = 0.0; _a3 = 0.0
    for o in objs:
        uvl = o.data.uv_layers['UV_TEX'].data
        for p in o.data.polygons:
            u = [uvl[i].uv for i in p.loop_indices]; _a3 += p.area
            for k in range(1, len(u) - 1): _ua += abs((u[k].x - u[0].x) * (u[k + 1].y - u[0].y) - (u[k + 1].x - u[0].x) * (u[k].y - u[0].y)) * 0.5
    RPM = math.sqrt(_ua / max(_a3, 1e-12)); LMAX = 1.5; R['rpm'] = RPM
    rep = {}; UNDER = []
    GZ = min((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box); R['ground_z'] = round(GZ, 4)
    for o in objs:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); ul = bm.loops.layers.uv['UV_TEX']; bm.verts.ensure_lookup_table()
        mats = [m.name if m else '' for m in me.materials]
        tubefaces = set(); nt = 0
        if o.name in TUBES:                                               # 2: analytic strip UVs on the tube faces
            tm, seg, tf = TUBES[o.name]; mi = mats.index(tm)
            vs = sorted({v.index for f in bm.faces if f.material_index == mi for v in f.verts}); v0 = vs[0]
            if len(vs) % seg or vs != list(range(v0, v0 + len(vs))): raise RuntimeError(o.name + ' tube verts not in rings')
            nr = len(vs) // seg
            C = np.array([[bm.verts[v0 + i * seg + k].co[:] for k in range(seg)] for i in range(nr)]); cen = C.mean(1)
            s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(cen, axis=0), axis=1))]); rad = float(np.linalg.norm(C - cen[:, None, :], axis=2).mean())
            circ = 2 * math.pi * rad
            for f in bm.faces:
                if f.material_index != mi: continue
                ks = [(v.index - v0) % seg for v in f.verts]; wrap = max(ks) == seg - 1 and min(ks) == 0
                for l in f.loops:
                    i, k = divmod(l.vert.index - v0, seg)
                    if wrap and k == 0: k = seg
                    l[ul].uv = (s[i] * RPM * tf, k / seg * circ * RPM * tf)
                tubefaces.add(f.index); nt += 1
            sa = 0.0                                                      # mirrored strip (winding vs UV) -> flip the angle axis
            for f in bm.faces:
                if f.index in tubefaces and len(f.verts) == 4:
                    u = [l[ul].uv for l in f.loops]; sa += sum(u[q].x * u[(q + 1) % 4].y - u[(q + 1) % 4].x * u[q].y for q in range(4))
            if sa < 0:
                for f in bm.faces:
                    if f.index in tubefaces:
                        for l in f.loops: l[ul].uv = (l[ul].uv.x, -l[ul].uv.y)
            rep.setdefault(o.name, {})['tube'] = {'rings': nr, 'seg': seg, 'length_m': round(float(s[-1]), 3), 'radius_m': round(rad, 4), 'faces': nt,
                                                  'flipped_axis': sa < 0}
        # 3: density groups (per island, about its centre) + ground-facing undersides
        for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
            if isl[0].index in tubefaces: continue
            fm = mat_factor(mats[isl[0].material_index]) if len({fc.material_index for fc in isl}) == 1 else 1.0
            if fm == 1.0: continue
            ls = [l for fc in isl for l in fc.loops]; cx = sum(l[ul].uv.x for l in ls) / len(ls); cy = sum(l[ul].uv.y for l in ls) / len(ls)
            for l in ls: l[ul].uv = (cx + (l[ul].uv.x - cx) * fm, cy + (l[ul].uv.y - cy) * fm)
        M3 = o.matrix_world.to_3x3(); MW = o.matrix_world
        und = [f for f in bm.faces if f.index not in tubefaces and (M3 @ f.normal).normalized().z < -0.7 and (MW @ f.calc_center_median()).z - GZ < 0.6]
        for f in und:
            for l in f.loops: l[ul].uv = (-1.0, -1.0)                  # parked; set to the underside texel after packing
        UNDER.append((o.name, [f.index for f in und]))
        # 4: long islands -> pieces (as gbe r2), ring / arc islands -> 6 sectors (gbe r6)
        ncut = 0; nring = 0
        for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
            isl = [fc for fc in isl if not (fc.loops[0][ul].uv.x == -1.0 and fc.loops[0][ul].uv.y == -1.0)]
            if len(isl) < 2: continue
            ls = [l for fc in isl for l in fc.loops]; P = [(l[ul].uv.x, l[ul].uv.y) for l in ls]
            cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
            sxx = sum((p[0] - cx) ** 2 for p in P); syy = sum((p[1] - cy) ** 2 for p in P); sxy = sum((p[0] - cx) * (p[1] - cy) for p in P)
            ang = 0.5 * math.atan2(2 * sxy, sxx - syy); ax = (math.cos(ang), math.sin(ang)); px_ = (-ax[1], ax[0])
            tt = [(p[0] - cx) * ax[0] + (p[1] - cy) * ax[1] for p in P]; ww = [(p[0] - cx) * px_[0] + (p[1] - cy) * px_[1] for p in P]
            fl = TUBES[o.name][2] if isl[0].index in tubefaces else 1.0
            L_m = (max(tt) - min(tt)) / (RPM * fl); W = max(ww) - min(ww)
            if L_m <= LMAX: continue
            nb = int(math.ceil(L_m / LMAX)); t0 = min(tt); sg = (max(tt) - t0) / nb
            for fc in isl:
                ct = sum(((l[ul].uv.x - cx) * ax[0] + (l[ul].uv.y - cy) * ax[1]) for l in fc.loops) / len(fc.loops)
                k = min(nb - 1, int((ct - t0) / sg))
                if k == 0: continue
                dx = px_[0] * k * (W + 4 * sg); dy = px_[1] * k * (W + 4 * sg)
                for l in fc.loops: l[ul].uv = (l[ul].uv.x + dx, l[ul].uv.y + dy)
            ncut += 1
        for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
            if isl[0].index in tubefaces or len(isl) < 6: continue
            ls = [l for fc in isl for l in fc.loops]
            xs = [l[ul].uv.x for l in ls]; ys = [l[ul].uv.y for l in ls]; bw = max(xs) - min(xs); bh = max(ys) - min(ys)
            if max(bw, bh) / RPM < 0.12: continue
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
        bm.to_mesh(me); bm.free()
        rep.setdefault(o.name, {}).update({'faces': len(me.polygons), 'underside_faces': len(UNDER[-1][1]), 'islands_cut': ncut, 'rings_cut': nring})
    # 5: pack (underside faces deselected = not packed)
    for o in objs:
        uvl = o.data.uv_layers['UV_TEX'].data
        for p in o.data.polygons: p.select = not (uvl[p.loop_start].uv.x == -1.0 and uvl[p.loop_start].uv.y == -1.0)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                            margin_method='FRACTION', margin=0.001, pin=False, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    # coverage at 512 -> an empty 8 x 8 px (4K) spot for the underside texel
    N0 = 512; cov = np.zeros((N0, N0), bool)
    for o in objs:
        me = o.data; uvl = me.uv_layers['UV_TEX'].data
        for p in me.polygons:
            u = [uvl[i].uv for i in p.loop_indices]
            if u[0].x == -1.0: continue
            xs = [min(N0 - 1, max(0, int(q.x * N0))) for q in u]; ys = [min(N0 - 1, max(0, int(q.y * N0))) for q in u]
            cov[min(ys):max(ys) + 1, min(xs):max(xs) + 1] = True
    dil = cov.copy()
    for _ in range(2):
        d2 = dil.copy(); d2[1:] |= dil[:-1]; d2[:-1] |= dil[1:]; d2[:, 1:] |= dil[:, :-1]; d2[:, :-1] |= dil[:, 1:]; dil = d2
    free = ~dil; yy, xx = np.nonzero(free)
    if not len(yy): raise RuntimeError('no free spot for the underside texel')
    k = int(np.argmin(yy * N0 + xx)); US = ((xx[k] + 0.5) / N0, (yy[k] + 0.5) / N0); R['underside_uv'] = [round(US[0], 5), round(US[1], 5)]
    for o in objs:
        uvl = o.data.uv_layers['UV_TEX'].data
        for p in o.data.polygons:
            if uvl[p.loop_start].uv.x == -1.0:
                for i in p.loop_indices: uvl[i].uv = US
    tot_uv = 0.0; tot_3d = 0.0
    for o in objs:
        me = o.data; uvl = me.uv_layers['UV_TEX'].data; a3 = 0.0; au = 0.0; umin = [9, 9]; umax = [-9, -9]; nflip = 0
        for p in me.polygons:
            uvs = [uvl[li].uv for li in p.loop_indices]
            if uvs[0].x == US[0] and uvs[0].y == US[1]: continue
            a3 += p.area; sa = 0.0
            for k2 in range(1, len(uvs) - 1):
                sa += abs((uvs[k2].x - uvs[0].x) * (uvs[k2 + 1].y - uvs[0].y) - (uvs[k2 + 1].x - uvs[0].x) * (uvs[k2].y - uvs[0].y)) * 0.5
            au += sa
            for u in uvs: umin = [min(umin[0], u.x), min(umin[1], u.y)]; umax = [max(umax[0], u.x), max(umax[1], u.y)]
            ss = sum((uvs[k2].x * uvs[(k2 + 1) % len(uvs)].y - uvs[(k2 + 1) % len(uvs)].x * uvs[k2].y) for k2 in range(len(uvs)))
            nflip += ss < 0
        rep[o.name].update({'area_m2': round(a3, 3), 'px_per_m': round(SHEET * math.sqrt(au / a3), 1) if a3 > 0 else None, 'flipped': nflip,
                            'uv_min': [round(x, 4) for x in umin], 'uv_max': [round(x, 4) for x in umax]})
        tot_uv += au; tot_3d += a3
        o['tex_set_uv'] = '%s: UV_TEX for texture set GSE (gse_uv_build.py)' % TAG
    R.update({'objects': rep, 'uv_used': round(tot_uv, 4), 'area_m2': round(tot_3d, 2)})
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1)
# ---- test-grid renders (Workbench, texture = a UV grid; scene changes after the save; nothing saved) ----
if R.get('ok'):
    try:
        img = D.images.new('GSE_GRID', 1024, 1024); px = np.zeros((1024, 1024, 4), np.float32)
        yy, xx = np.mgrid[0:1024, 0:1024]; chk = ((xx // 32 + yy // 32) % 2).astype(np.float32)
        px[..., 0] = 0.35 + 0.5 * chk * (xx / 1024); px[..., 1] = 0.35 + 0.5 * chk * (yy / 1024); px[..., 2] = 0.45 + 0.3 * (1 - chk); px[..., 3] = 1
        line = ((xx % 128) < 3) | ((yy % 128) < 3); px[line, :3] = 0.05
        img.pixels.foreach_set(px.ravel())
        gm = D.materials.new('GSE_GRID_MAT'); gm.use_nodes = True; nt = gm.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.nodes.active = tn
        bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
        sc = bpy.context.scene
        for o in D.objects:
            if o.type == 'MESH' and o.name not in NAMES: o.hide_render = True
        for o in [D.objects[n] for n in NAMES]:
            for i in range(len(o.material_slots)): o.material_slots[i].material = gm
        cd = D.cameras.new('GV'); cam = D.objects.new('GV', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 35
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False
        sc.render.resolution_x = 1400; sc.render.resolution_y = 900; sc.render.resolution_percentage = 100
        def view(tag, target, off):
            o = D.objects[target]; c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
            e = c + Vector(off); d = (c - e).normalized(); cam.location = e; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
            sc.render.filepath = os.path.join(REND, 'uv_%s_%s.png' % (REV, tag)); bpy.ops.render.render(write_still=True)
        view('gpu', 'GSE_GPU', (4.0, -4.0, 2.5)); view('acu', 'GSE_ACU', (-6.0, -6.0, 4.0)); view('asu', 'GSE_ASU', (5.5, -5.0, 3.0))
        view('asu_hose', 'GSE_ASU_Hose', (3.0, -3.0, 2.0)); view('acu_hose', 'GSE_ACU_Hose', (3.0, 4.0, 3.0))
        R['renders'] = sorted(f for f in os.listdir(REND) if f.startswith('uv_'))
    except Exception:
        R['render_err'] = traceback.format_exc()[-1500:]
    json.dump(R, open(OUT + '.json', 'w'), indent=1)
print('GSE_UV', R.get('ok'))
