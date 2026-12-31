# YOKE texture set - UV layout r1 (2026-11-24; the author: "We can also do a detail and texture pass on the yoke since that won't change").
# Set YOKE = CKPT_Yoke_L / _R (every slot: navy body, centre pad, switch module, screws, rocker, inboard button, AP ring),
# CKPT_Column_L / _R and CKPT_StickShaker_L / _R (only their M_CkYoke faces = o['tex_slots']; the lever / boot faces keep their flat
# materials).  No UV map today on the yokes / columns.  Background on a source .blend, saves a REVIEW COPY + report + test-grid renders.
#   blender -b <src.blend> --python yk_uv_build.py -- <out.blend> <render dir>
# Pipeline as gse_uv_build r2, sheet 4096:
#  1 new UV map 'UV_TEX' (an existing UV map stays); Smart UV Project of the set's faces (66 deg), seams from islands, angle-based unwrap,
#    Average Islands Scale
#  2 density per island: yoke 1.0, the outboard switch head (islands within 65 mm of the trim-module screws = the legends) 1.5, columns /
#    shakers 0.5; faces outside o['tex_slots'] are parked on one texel (they keep their own materials)
#  3 Pack Islands (rotate, concave, margin 0.002 = 8 px at 4K)
# Left / right yokes get separate islands (the legends must read the right way on both; the paint is laid in 3D, not mirrored in UV).
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
import numpy as np
from mathutils import Vector
from bpy_extras import bmesh_utils
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REND = a[0], a[1]; os.makedirs(REND, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S')}
SHEET = 4096; REV = 'r1'; TAG = 'yoke_tex r1 2026-11-24'
NAMES = ['CKPT_Yoke_L', 'CKPT_Yoke_R', 'CKPT_Column_L', 'CKPT_Column_R', 'CKPT_StickShaker_L', 'CKPT_StickShaker_R']
SLOTS = {'CKPT_Column_L': ['M_CkYoke'], 'CKPT_Column_R': ['M_CkYoke'], 'CKPT_StickShaker_L': ['M_CkYoke'], 'CKPT_StickShaker_R': ['M_CkYoke']}
DENS = {'CKPT_Column_L': 0.5, 'CKPT_Column_R': 0.5, 'CKPT_StickShaker_L': 0.5, 'CKPT_StickShaker_R': 0.5}
HEAD_F = 1.5; HEAD_R = 0.065
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = _md5(D.filepath)
PARK = (-1.0, -1.0)
try:
    bpy.context.scene.frame_set(0)
    objs = [D.objects[n] for n in NAMES]
    for o in objs:
        if o.data.uv_layers.get('UV_TEX') is not None: raise RuntimeError(o.name + ' has UV_TEX already')
        if o.data.users > 1: raise RuntimeError(o.name + ' mesh shared')
        uv = o.data.uv_layers.new(name='UV_TEX'); o.data.uv_layers.active = uv
    # module centres (yoke local) = the two trim-module screws (M_YK_Screw; M_YK_Black also has the inboard button's bezel)
    HEAD = {}
    for s in 'LR':
        me = D.objects['CKPT_Yoke_' + s].data; mi = [m.name if m else '' for m in me.materials].index('M_YK_Screw')
        cs = [p.center.copy() for p in me.polygons if p.material_index == mi]; HEAD['CKPT_Yoke_' + s] = sum(cs, Vector()) / len(cs)
    R['head_local'] = {k: [round(x, 4) for x in v] for k, v in HEAD.items()}
    vl = bpy.context.view_layer
    for x in vl.objects: x.select_set(False)
    for o in objs: o.select_set(True)
    vl.objects.active = objs[0]
    # only the set's faces are projected / packed
    for o in objs:
        mats = [m.name if m else '' for m in o.data.materials]; sl = SLOTS.get(o.name)
        for p in o.data.polygons: p.select = sl is None or mats[p.material_index] in sl
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
    bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=True, margin=0.0)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    rep = {}
    for o in objs:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); ul = bm.loops.layers.uv['UV_TEX']
        mats = [m.name if m else '' for m in me.materials]; sl = SLOTS.get(o.name); nh = 0; npk = 0
        for f in bm.faces:
            if sl is not None and mats[f.material_index] not in sl:
                for l in f.loops: l[ul].uv = PARK
                npk += 1
        for isl in bmesh_utils.bmesh_linked_uv_islands(bm, ul):
            if isl[0].loops[0][ul].uv.x == PARK[0] and isl[0].loops[0][ul].uv.y == PARK[1]: continue
            fm = DENS.get(o.name, 1.0)
            if o.name in HEAD:
                c3 = sum((fc.calc_center_median() for fc in isl), Vector()) / len(isl)
                if (c3 - HEAD[o.name]).length < HEAD_R: fm = HEAD_F; nh += 1
            if fm == 1.0: continue
            ls = [l for fc in isl for l in fc.loops]; cx = sum(l[ul].uv.x for l in ls) / len(ls); cy = sum(l[ul].uv.y for l in ls) / len(ls)
            for l in ls: l[ul].uv = (cx + (l[ul].uv.x - cx) * fm, cy + (l[ul].uv.y - cy) * fm)
        bm.to_mesh(me); bm.free()
        rep[o.name] = {'faces': len(me.polygons), 'parked_faces': npk, 'head_islands': nh}
    for o in objs:
        uvl = o.data.uv_layers['UV_TEX'].data
        for p in o.data.polygons: p.select = not (uvl[p.loop_start].uv.x == PARK[0] and uvl[p.loop_start].uv.y == PARK[1])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                            margin_method='FRACTION', margin=0.002, pin=False, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    # parked faces -> an empty texel (8 x 8 px at 4K) of the packed sheet
    N0 = 512; cov = np.zeros((N0, N0), bool)
    for o in objs:
        me = o.data; uvl = me.uv_layers['UV_TEX'].data
        for p in me.polygons:
            u = [uvl[i].uv for i in p.loop_indices]
            if u[0].x == PARK[0] and u[0].y == PARK[1]: continue
            xs = [min(N0 - 1, max(0, int(q.x * N0))) for q in u]; ys = [min(N0 - 1, max(0, int(q.y * N0))) for q in u]
            cov[min(ys):max(ys) + 1, min(xs):max(xs) + 1] = True
    dil = cov.copy()
    for _ in range(2):
        d2 = dil.copy(); d2[1:] |= dil[:-1]; d2[:-1] |= dil[1:]; d2[:, 1:] |= dil[:, :-1]; d2[:, :-1] |= dil[:, 1:]; dil = d2
    yy, xx = np.nonzero(~dil)
    if not len(yy): raise RuntimeError('no free spot for the parked texel')
    k = int(np.argmin(yy * N0 + xx)); US = ((xx[k] + 0.5) / N0, (yy[k] + 0.5) / N0); R['parked_uv'] = [round(US[0], 5), round(US[1], 5)]
    for o in objs:
        uvl = o.data.uv_layers['UV_TEX'].data
        for p in o.data.polygons:
            if uvl[p.loop_start].uv.x == PARK[0] and uvl[p.loop_start].uv.y == PARK[1]:
                for i in p.loop_indices: uvl[i].uv = US
    tot_uv = 0.0
    for o in objs:
        me = o.data; uvl = me.uv_layers['UV_TEX'].data; a3 = 0.0; au = 0.0; umin = [9, 9]; umax = [-9, -9]; nflip = 0; ah = 0.0; auh = 0.0
        hc = HEAD.get(o.name)
        for p in me.polygons:
            uvs = [uvl[li].uv for li in p.loop_indices]
            if uvs[0].x == US[0] and uvs[0].y == US[1]: continue
            sa = 0.0
            for k2 in range(1, len(uvs) - 1):
                sa += abs((uvs[k2].x - uvs[0].x) * (uvs[k2 + 1].y - uvs[0].y) - (uvs[k2 + 1].x - uvs[0].x) * (uvs[k2].y - uvs[0].y)) * 0.5
            a3 += p.area; au += sa
            if hc is not None and (p.center - hc).length < 0.03: ah += p.area; auh += sa
            for u in uvs: umin = [min(umin[0], u.x), min(umin[1], u.y)]; umax = [max(umax[0], u.x), max(umax[1], u.y)]
            ss = sum((uvs[k2].x * uvs[(k2 + 1) % len(uvs)].y - uvs[(k2 + 1) % len(uvs)].x * uvs[k2].y) for k2 in range(len(uvs)))
            nflip += ss < 0
        rep[o.name].update({'area_m2': round(a3, 4), 'px_per_m': round(SHEET * math.sqrt(au / a3), 1) if a3 > 0 else None, 'flipped': nflip,
                            'head_px_per_m': round(SHEET * math.sqrt(auh / ah), 1) if ah > 0 else None,
                            'uv_min': [round(x, 4) for x in umin], 'uv_max': [round(x, 4) for x in umax]})
        tot_uv += au
        o['tex_set_uv'] = '%s: UV_TEX for texture set YOKE (yk_uv_build.py)' % TAG
        if o.name in SLOTS: o['tex_slots'] = SLOTS[o.name]
    R.update({'objects': rep, 'uv_used': round(tot_uv, 4)})
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1)
# ---- test-grid renders (Workbench, texture = a UV grid; scene changes after the save; nothing saved) ----
if R.get('ok'):
    try:
        img = D.images.new('YK_GRID', 2048, 2048); n = 2048; px = np.zeros((n, n, 4), np.float32)
        yy, xx = np.mgrid[0:n, 0:n]; chk = ((xx // 16 + yy // 16) % 2).astype(np.float32)
        px[..., 0] = 0.35 + 0.5 * chk * (xx / n); px[..., 1] = 0.35 + 0.5 * chk * (yy / n); px[..., 2] = 0.45 + 0.3 * (1 - chk); px[..., 3] = 1
        line = ((xx % 128) < 2) | ((yy % 128) < 2); px[line, :3] = 0.05
        img.pixels.foreach_set(px.ravel())
        gm = D.materials.new('YK_GRID_MAT'); gm.use_nodes = True; nt = gm.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.nodes.active = tn
        bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
        sc = bpy.context.scene
        for o in [D.objects[x] for x in NAMES]:
            sl = SLOTS.get(o.name)
            for i in range(len(o.material_slots)):
                if sl is None or (o.material_slots[i].material and o.material_slots[i].material.name in sl): o.material_slots[i].material = gm
        cd = D.cameras.new('GV'); cam = D.objects.new('GV', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 50; cd.clip_start = 0.01
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False
        sc.render.resolution_x = 1400; sc.render.resolution_y = 1000; sc.render.resolution_percentage = 100
        def view(tag, target, off, lens=50):
            o = D.objects[target]; c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
            e = c + Vector(off); d = (c - e).normalized(); cam.location = e; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
            cd.lens = lens; sc.render.filepath = os.path.join(REND, 'uv_%s_%s.png' % (REV, tag)); bpy.ops.render.render(write_still=True)
        view('yokeL_aft', 'CKPT_Yoke_L', (0.0, 0.55, 0.12)); view('yokeL_q34', 'CKPT_Yoke_L', (0.35, 0.4, 0.2))
        view('yokeR_aft', 'CKPT_Yoke_R', (0.0, 0.55, 0.12)); view('colL', 'CKPT_Column_L', (0.6, 1.0, 0.3), 35)
        R['renders'] = sorted(f for f in os.listdir(REND) if f.startswith('uv_'))
    except Exception:
        R['render_err'] = traceback.format_exc()[-1500:]
    json.dump(R, open(OUT + '.json', 'w'), indent=1)
print('YK_UV', R.get('ok'))
