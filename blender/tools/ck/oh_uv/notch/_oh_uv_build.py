# DO328JET texture set 'OH' (overhead panel plates + push-button frames / back plates + Dzus / screws) - UV unwrap, review build r1
# (2026-10-22; the author: "When it's time to texture the panels you can go for the darker blue like the reference as well. Maybe add a
# little bit more wear on/around the most commonly used buttons. We might need to change the geometry on some of the switches ... so
# hold off on texturing those for now").  Same method as set PED (tools/ck/ped_uv/_ped_uv_build.py): Smart UV 30 deg islands
# re-projected along their dominant plane, average island scale, faces pointing into the console (away from the cockpit) at 1/4,
# axis-aligned concave pack, 4096 with an 8 px margin.  Background on the MAIN file, saved as the review copy given on the command line.
#   * parts = the overhead panel objects OH_*_Panel; only TEX faces are unwrapped (plates, frames, back plates, Dzus, slots, screws);
#     switch hardware (nuts, chrome toggles, knob skirts, guards), CB parts and the LTX lettering quads keep their UV_TEX / materials.
#   * no groups (every panel is unique; wear differs per button).
# Outputs (tools/ck/oh_uv): _oh_uv_build.json (log), _oh_uv_uvs.json (per part: topology signature + full UV_TEX, for the apply on the
# main file), _oh_uv_tris.npz (TEX triangles: UV, world positions, normals, material, panel, hidden flag - the cloud builds the maps from
# it), _oh_uv_ctl.json (controls: world bbox centre / half-size, panel; panel frames: front normal, aft-in-plane, centre).
# usage: blender -b <main.blend> --factory-startup --python _oh_uv_build.py -- <review.blend>
import bpy, bmesh, math, json, os, sys, hashlib, traceback
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUTB = a[0]
# r2 (2026-10-22, Dzus notches): optional 2nd argument = output folder for the json / npz (default tools/ck/oh_uv); with it the built
# file may be saved anywhere (the next-to-main candidate of a background build + swap), without it only as a review copy
D = bpy.data; T = a[1] if len(a) > 1 else r"C:\dev\do328jet\blender\tools\ck\oh_uv"; UVN = 'UV_TEX'; RES = 4096; ANG = 30.0; SET = 'OH'; MARGIN_PX = 8
TEX = ['M_OH_Panel', 'M_OH_PanelBlack', 'M_OH_Bezel', 'M_OH_Back', 'M_OH_Dzus', 'M_OH_Slot', 'M_OH_Screw']
LOG = {'res': RES, 'errors': [], 'panels': {}}
def names(me): return [x.name if x else '' for x in me.materials]
def full_sig(me):
    h = hashlib.md5(); h.update(str([len(p.vertices) for p in me.polygons]).encode()); h.update(str([l.vertex_index for l in me.loops]).encode()); return h.hexdigest()
try:
    bpy.context.scene.frame_set(0)
    PARTS = sorted([o for o in D.objects if o.type == 'MESH' and o.name.startswith('OH_') and o.name.endswith('_Panel')
                    and any(n in TEX for n in names(o.data))], key=lambda o: o.name)
    AFT = Vector((0.0, 1.0, 0.0))
    FR = {}
    for o in PARTS:                                     # front = the big plate face that points down / aft (towards the crew)
        me = o.data; nm = names(me); M = o.matrix_world; R3 = M.to_3x3()
        pl = [p for p in me.polygons if nm[p.material_index] in ('M_OH_Panel', 'M_OH_PanelBlack')]
        big = sorted(pl, key=lambda p: -p.area)[:2]
        cand = [((R3 @ p.normal).normalized(), p) for p in big]
        n, pf = min(cand, key=lambda t: t[0].z)          # pointing down
        c = M @ pf.center; ap = (AFT - n * AFT.dot(n)).normalized()
        FR[o.name] = {'n': n, 'c': c, 'aft': ap, 'front_face': pf.index}
    def tex_polys(o):
        nm = names(o.data); return [p for p in o.data.polygons if nm[p.material_index] in TEX]
    def hidden(o):
        n = FR[o.name]['n']; R3 = o.matrix_world.to_3x3()
        return {p.index for p in tex_polys(o) if (R3 @ p.normal).normalized().dot(n) < -0.5}
    V = []; F = []; HID = []; MAP = []
    for gi, o in enumerate(PARTS):
        me = o.data; hf = hidden(o); vmap = {}; M = o.matrix_world
        for p in tex_polys(o):
            f = []; hk = p.index in hf
            for i in p.vertices:
                if (i, hk) not in vmap:
                    vmap[(i, hk)] = len(V); V.append(tuple(M @ me.vertices[i].co))
                f.append(vmap[(i, hk)])
            F.append(f); HID.append(hk); MAP.append((gi, p.index))
    tm = D.meshes.new('_OHUV_tmp'); tm.from_pydata(V, [], F); tm.update()
    to = D.objects.new('_OHUV_tmp', tm); bpy.context.scene.collection.objects.link(to)
    for o in bpy.context.view_layer.objects: o.select_set(False)
    bpy.context.view_layer.objects.active = to; to.select_set(True)
    tm.uv_layers.new(name=UVN)
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(ANG), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    def islands(bm, uvl):
        seen = set(); out = []
        for f in bm.faces:
            if f.index in seen: continue
            st = [f]; seen.add(f.index); isl = []
            while st:
                g = st.pop(); isl.append(g)
                for l in g.loops:
                    e = l.edge
                    for h in e.link_faces:
                        if h.index in seen: continue
                        la = [x for x in h.loops if x.edge == e][0]
                        if (la[uvl].uv - l.link_loop_next[uvl].uv).length < 1e-6 and (la.link_loop_next[uvl].uv - l[uvl].uv).length < 1e-6:
                            seen.add(h.index); st.append(h)
            out.append(isl)
        return out
    bm = bmesh.new(); bm.from_mesh(tm); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]
    for isl in islands(bm, uvl):
        f0 = max(isl, key=lambda f: f.calc_area()); n0 = f0.normal.copy(); ns = Vector((0, 0, 0))
        for f in isl:
            if f.normal.length > 0.5 and f.normal.angle(n0, 1.0) < math.radians(8): ns += f.normal * f.calc_area()
        n = ns.normalized() if ns.length > 1e-12 else n0; e1 = n.orthogonal().normalized(); e2 = n.cross(e1)
        for f in isl:
            for l in f.loops: q = l.vert.co; l[uvl].uv = (q.dot(e1), q.dot(e2))
    bm.to_mesh(tm); bm.free(); tm.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    bm = bmesh.new(); bm.from_mesh(tm); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]; n_isl = n_hid = 0
    for isl in islands(bm, uvl):
        n_isl += 1
        if all(HID[g.index] for g in isl):
            n_hid += 1; ls = [l for g in isl for l in g.loops]; c = sum((l[uvl].uv for l in ls), Vector((0, 0))) / len(ls)
            for l in ls: l[uvl].uv = c + (l[uvl].uv - c) * 0.25
    bm.to_mesh(tm); bm.free(); tm.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=float(MARGIN_PX) / RES, shape_method='CONCAVE'); LOG['pack'] = 'AXIS_ALIGNED'
    except Exception as ex:
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=float(MARGIN_PX) / RES, shape_method='CONCAVE'); LOG['pack'] = 'ANY (%s)' % ex
    bpy.ops.object.mode_set(mode='OBJECT')
    LOG['islands'] = n_isl; LOG['hidden_islands'] = n_hid
    uvt = tm.uv_layers[UVN].data; back = {(gi, pi): ti for ti, (gi, pi) in enumerate(MAP)}
    for gi, o in enumerate(PARTS):
        me = o.data
        if me.users > 1: o.data = me = me.copy()
        new = me.uv_layers.get(UVN) is None
        lay = me.uv_layers.get(UVN) or me.uv_layers.new(name=UVN)
        tp_set = set()
        for p in tex_polys(o):
            tp = tm.polygons[back[(gi, p.index)]]; assert tp.loop_total == p.loop_total; tp_set.add(p.index)
            for k in range(p.loop_total): lay.data[p.loop_start + k].uv = tuple(uvt[tp.loop_start + k].uv)
        if new:
            for p in me.polygons:
                if p.index not in tp_set:
                    for k in range(p.loop_total): lay.data[p.loop_start + k].uv = (0.0, 0.0)
        me.uv_layers.active = lay; o['tex_set'] = SET; o['tex_master'] = o.name
    # ---- stats, triangles, uvs
    TR_uv = []; TR_p = []; TR_n = []; TR_m = []; TR_o = []; TR_h = []; UVS = {}
    for gi, o in enumerate(PARTS):
        me = o.data; lay = me.uv_layers[UVN]; nm = names(me); M = o.matrix_world; R3 = M.to_3x3(); hf = hidden(o)
        a3 = au = 0.0; nt = 0
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            mn = nm[t.material_index]
            if mn not in TEX: continue
            uv = [tuple(lay.data[li].uv) for li in t.loops]; pw = [tuple(M @ me.vertices[vi].co) for vi in t.vertices]
            TR_uv.append(uv); TR_p.append(pw); TR_n.append(tuple((R3 @ t.normal).normalized())); TR_m.append(TEX.index(mn)); TR_o.append(gi)
            TR_h.append(t.polygon_index in hf); nt += 1
            if t.polygon_index not in hf:
                A = abs((uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1])) / 2
                a3 += t.area; au += A
        fl = [0.0] * (2 * len(me.loops)); lay.data.foreach_get('uv', fl)
        UVS[o.name] = {'sig': full_sig(me), 'loops': len(me.loops), 'uv': [round(x, 6) for x in fl], 'master': o.name}
        fr = FR[o.name]
        LOG['panels'][o.name] = {'tex_tris': nt, 'hidden_faces': len(hf), 'px_per_mm': round(math.sqrt(au / a3) * RES / 1000, 2) if a3 else None,
                                 'front': [round(x, 4) for x in fr['n']], 'aft': [round(x, 4) for x in fr['aft']], 'centre': [round(x, 5) for x in fr['c']]}
    os.makedirs(T, exist_ok=True)
    np.savez_compressed(os.path.join(T, '_oh_uv_tris.npz'), uv=np.array(TR_uv, np.float32), pos=np.array(TR_p, np.float32), nrm=np.array(TR_n, np.float32),
                        mat=np.array(TR_m, np.int16), obj=np.array(TR_o, np.int16), hid=np.array(TR_h, bool))
    json.dump(UVS, open(os.path.join(T, '_oh_uv_uvs.json'), 'w'))
    # ---- controls (for the wear map): every OH_ mesh that is not a panel / lit twin / click box / legend, world bbox
    CTL = {'tex': TEX, 'panels': [o.name for o in PARTS], 'frames': {k: {'n': list(v['n']), 'aft': list(v['aft']), 'c': list(v['c'])} for k, v in FR.items()}, 'controls': {}}
    for o in D.objects:
        if o.type != 'MESH' or not o.name.startswith('OH_') or o.name.endswith('_Panel') or o.name == 'OH_Console': continue
        if o.name.endswith('_Lit') or '_Lit_' in o.name or 'Click' in o.name or '_Leg' in o.name or o.name.startswith('OH_CB_CB_'): continue
        if len(o.data.vertices) == 0: continue
        M = o.matrix_world; vs = np.array([tuple(M @ v.co) for v in o.data.vertices], np.float64)
        mats = sorted({m.name for m in o.data.materials if m})
        CTL['controls'][o.name] = {'c': [round(float(x), 5) for x in (vs.min(0) + vs.max(0)) / 2], 'h': [round(float(x), 5) for x in (vs.max(0) - vs.min(0)) / 2], 'mats': mats,
                                   'parent': o.parent.name if o.parent else ''}
    json.dump(CTL, open(os.path.join(T, '_oh_uv_ctl.json'), 'w'), indent=0)
    D.objects.remove(to); D.meshes.remove(tm)
    LOG['tris'] = len(TR_m); LOG['n_parts'] = len(PARTS); LOG['ok'] = True
    LOG['base_md5'] = hashlib.md5(open(D.filepath, 'rb').read()).hexdigest()
    os.makedirs(os.path.dirname(OUTB), exist_ok=True)
    if 'review' not in OUTB.lower() and len(a) < 2: raise RuntimeError('review copy only')
    bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True)
except Exception:
    LOG['ok'] = False; LOG['errors'].append(traceback.format_exc()[-3000:])
os.makedirs(T, exist_ok=True)
json.dump(LOG, open(os.path.join(T, '_oh_uv_build.json'), 'w'), indent=1)
print('OHUV_BUILD_DONE', LOG.get('ok'), LOG.get('islands'), LOG.get('tris'))
