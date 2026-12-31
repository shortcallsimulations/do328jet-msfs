# DO328JET texture set FUSELAGE (8K, the author 2026-10-21 "8k is good for textures") - UV layout proposal r1, background on a COPY of the
# main file (never saves the main file).  New UV map 'UV_TEX' on the set's meshes (they have none); materials unchanged.
#   FUS_Fuselage (quad shell, 20 mm skin): fq_part 0 = outer skin (visible), 1 = inner skin, 2 = opening jambs, 3 = FR1 ring (hidden).
#     seams: class boundaries, the BELLY CENTRELINE (stripes / titles stay continuous over the crown), one STATION RING near STA 9.4
#     (between two windows) so the 21 m shell becomes a forward and an aft sheet that fit the square tile; openings are holes already.
#     outer + inner skin: minimum-stretch unwrap; jambs / ring: smart projection.
#   FUS_DorsalQuad / FUS_BellyQuad / FUS_Radome: outer faces (normal away from the section centre) = one sheet each (radome cut along its
#     bottom centreline), hidden faces separate.
#   small parts (doors, hatches, frames, handles, APU, ports...): smart projection 40 deg, all faces at full density.
#   density: all islands to one texel density (average islands scale), hidden islands (inner skin, jambs, fairing undersides) x 1/8,
#     then one joint pack into 0-1 (margin 8 px at 8192).  Stats: px/m at 8K on the visible faces per object, area stretch p5 / p95.
#   usage: blender -b <main.blend> --python _uvf_build.py -- <args.json>   (args: out, ring_sta, hid_scale, pack_shape)
import bpy, bmesh, math, json, sys, os, time, traceback
from mathutils import Vector
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
UVN = 'UV_TEX'; RES = 8192; R = {'t0': time.time(), 'args': A}
SETL = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']
BIG = ('FUS_Fuselage', 'FUS_DorsalQuad', 'FUS_BellyQuad', 'FUS_Radome')
def log(k, v): R[k] = v
try:
    sc = bpy.context.scene; sc.frame_set(0)
    objs = [bpy.data.objects[n] for n in SETL if bpy.data.objects.get(n) is not None and bpy.data.objects[n].type == 'MESH']
    R['objects'] = len(objs); R['missing'] = [n for n in SETL if bpy.data.objects.get(n) is None]
    fu = bpy.data.objects['FUS_Fuselage']; MF = fu.matrix_world; zb = {}
    for v in fu.data.vertices:
        p = MF @ v.co; k = int(math.floor(p.y/0.05)); a = zb.setdefault(k, [9e9, -9e9]); a[0] = min(a[0], p.z); a[1] = max(a[1], p.z)
    def zc(y):
        k = int(math.floor(y/0.05)); a = zb.get(k) or zb.get(k-1) or zb.get(k+1) or [2.0, 2.0]; return 0.5*(a[0]+a[1])
    HID = {}      # object name -> set of hidden face indices
    for o in objs:
        me = o.data
        if me.uv_layers.get(UVN) is None: me.uv_layers.new(name=UVN)
        me.uv_layers.active = me.uv_layers[UVN]
        for e in me.edges: e.use_seam = False
    # ---------------------------------------------------------------- classes + seams on the big shells
    ring_info = {}
    for o in [bpy.data.objects[n] for n in BIG if bpy.data.objects.get(n)]:
        me = o.data; M = o.matrix_world; R3 = M.to_3x3()
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
        if o.name == 'FUS_Fuselage':
            at = me.attributes['fq_part']; cls = {f.index: ('OUT' if at.data[f.index].value == 0 else ('IN' if at.data[f.index].value == 1 else 'MISC')) for f in bm.faces}
        else:
            cls = {}
            for f in bm.faces:
                c = M @ f.calc_center_median(); n = (R3 @ f.normal).normalized(); r = c - Vector((0, c.y, zc(c.y)))
                cls[f.index] = 'OUT' if (r.length > 1e-6 and n.dot(r.normalized()) > 0.1) else 'IN'
        HID[o.name] = {i for i, c in cls.items() if c != 'OUT'}
        W = {v.index: M @ v.co for v in bm.verts}
        # station ring (FUS_Fuselage only): the y value nearest ring_sta carried by a full ring of outer vertices
        ys = None
        if o.name == 'FUS_Fuselage':
            cnt = {}
            for f in bm.faces:
                if cls[f.index] != 'OUT': continue
                for v in f.verts: cnt.setdefault(round(W[v.index].y, 4), set()).add(v.index)
            cand = sorted((abs(y - A['ring_sta']), y) for y, s in cnt.items() if len(s) >= 40)
            ys = cand[0][1] if cand else None
            ring_info = {'ring_y': ys, 'ring_verts': len(cnt.get(ys, ()))}
        nseam = {'class': 0, 'belly': 0, 'ring': 0}
        for e in bm.edges:
            fs = e.link_faces
            if len(fs) == 2 and cls[fs[0].index] != cls[fs[1].index]: e.seam = True; nseam['class'] += 1; continue
            a, b = W[e.verts[0].index], W[e.verts[1].index]
            if abs(a.x) < 0.0005 and abs(b.x) < 0.0005 and a.z < zc(a.y) and b.z < zc(b.y):      # bottom centreline
                e.seam = True; nseam['belly'] += 1; continue
            if ys is not None and abs(a.y - ys) < 0.0002 and abs(b.y - ys) < 0.0002: e.seam = True; nseam['ring'] += 1
        if o.name == 'FUS_Fuselage':           # MISC (jambs, FR1 ring): every edge of those faces is a seam -> smart projected later
            pass
        bm.to_mesh(me); bm.free()
        R.setdefault('seams', {})[o.name] = nseam
        R.setdefault('classes', {})[o.name] = {c: sum(1 for x in cls.values() if x == c) for c in ('OUT', 'IN', 'MISC')}
    R['ring'] = ring_info
    # ---------------------------------------------------------------- unwrap
    def edit(o, faces_fn):
        for x in bpy.context.view_layer.objects: x.select_set(False)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT')
        bpy.ops.object.mode_set(mode='OBJECT')
        for p in o.data.polygons: p.select = faces_fn(p)
        bpy.ops.object.mode_set(mode='EDIT')
    ts = sc.tool_settings; ts.use_uv_select_sync = True
    method = A.get('method', 'MINIMUM_STRETCH'); R['unwrap'] = {}
    for o in objs:
        t1 = time.time(); me = o.data
        if o.name in BIG:
            misc = set()
            if o.name == 'FUS_Fuselage':
                at = me.attributes['fq_part']; misc = {p.index for p in me.polygons if at.data[p.index].value >= 2}
            edit(o, lambda p: p.index not in misc)
            try:
                if method == 'MINIMUM_STRETCH': bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, margin=0.0, iterations=A.get('iters', 10), no_flip=True)
                else: bpy.ops.uv.unwrap(method=method, fill_holes=True, margin=0.0)
                used = method
            except Exception as ex:
                bpy.ops.uv.unwrap(method='CONFORMAL', fill_holes=True, margin=0.0); used = 'CONFORMAL (%s)' % str(ex)[:80]
            bpy.ops.object.mode_set(mode='OBJECT')
            if misc:
                edit(o, lambda p: p.index in misc)
                bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
                bpy.ops.object.mode_set(mode='OBJECT')
        else:
            edit(o, lambda p: True)
            bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode='OBJECT'); used = 'SMART40'
        R['unwrap'][o.name] = [used, round(time.time() - t1, 1)]
    # ---------------------------------------------------------------- one density, hidden islands x hid_scale (uv area / 3D area per island)
    def islands(o):
        me = o.data; uv = me.uv_layers[UVN].data
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]
        seen = set(); out = []
        for f in bm.faces:
            if f.index in seen: continue
            st = [f]; seen.add(f.index); isl = []
            while st:
                g = st.pop(); isl.append(g.index)
                for l in g.loops:
                    e = l.edge
                    for h in e.link_faces:
                        if h.index in seen: continue
                        la = [x for x in h.loops if x.edge == e]
                        if not la: continue
                        la = la[0]
                        if (la[uvl].uv - l.link_loop_next[uvl].uv).length < 1e-7 and (la.link_loop_next[uvl].uv - l[uvl].uv).length < 1e-7:
                            seen.add(h.index); st.append(h)
            out.append(isl)
        bm.free(); return out
    def uv_area(me, p):
        uv = me.uv_layers[UVN].data; pts = [uv[p.loop_start + k].uv for k in range(p.loop_total)]
        return 0.5*abs(sum(pts[k].x*pts[(k+1) % len(pts)].y - pts[(k+1) % len(pts)].x*pts[k].y for k in range(len(pts))))
    # scale every island so uv area / 3D area = 1 (metres), hidden ones to hid_scale^2
    hs = A.get('hid_scale', 0.125); nis = 0; nhid = 0
    for o in objs:
        me = o.data; uv = me.uv_layers[UVN].data; H = HID.get(o.name, set())
        for isl in islands(o):
            a3 = sum(me.polygons[i].area for i in isl); au = sum(uv_area(me, me.polygons[i]) for i in isl)
            if a3 < 1e-12 or au < 1e-15: continue
            s = math.sqrt(a3 / au); hid = all(i in H for i in isl)
            if hid: s *= hs; nhid += 1
            nis += 1
            ls = [me.polygons[i].loop_start + k for i in isl for k in range(me.polygons[i].loop_total)]
            c = Vector((0, 0))
            for li in ls: c += uv[li].uv
            c /= len(ls)
            for li in ls: uv[li].uv = c + (uv[li].uv - c) * s
    R['islands'] = nis; R['hidden_islands'] = nhid
    # ---------------------------------------------------------------- joint pack (multi-object edit)
    for x in bpy.context.view_layer.objects: x.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects['FUS_Fuselage']
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    t1 = time.time()
    bpy.ops.uv.pack_islands(rotate=True, rotate_method=A.get('rotate', 'AXIS_ALIGNED'), scale=True, merge_overlap=False,
                            margin_method='FRACTION', margin=8.0 / RES, shape_method=A.get('pack_shape', 'CONVEX'))
    bpy.ops.object.mode_set(mode='OBJECT'); R['pack_s'] = round(time.time() - t1, 1)
    # ---------------------------------------------------------------- stats
    st = {}; tot_uv = 0.0; dens_all = []
    for o in objs:
        me = o.data; H = HID.get(o.name, set()); a3 = au = 0.0; ratios = []; flips = 0
        uv = me.uv_layers[UVN].data
        for p in me.polygons:
            ua = uv_area(me, p); tot_uv += ua
            if p.index in H or p.area < 1e-8: continue
            a3 += p.area; au += ua
            if ua > 0: ratios.append(math.sqrt(ua / p.area) * RES)
            pts = [uv[p.loop_start + k].uv for k in range(p.loop_total)]
            sa = sum(pts[k].x*pts[(k+1) % len(pts)].y - pts[(k+1) % len(pts)].x*pts[k].y for k in range(len(pts)))
            if sa < 0: flips += 1
        ratios.sort()
        if a3 > 0:
            d = math.sqrt(au / a3) * RES; dens_all.append((o.name, d))
            st[o.name] = {'px_per_m': round(d), 'p5': round(ratios[int(0.05*len(ratios))]) if ratios else None,
                          'p95': round(ratios[int(0.95*len(ratios))]) if ratios else None, 'vis_area': round(a3, 2), 'flipped_faces': flips}
    R['stats'] = st; R['uv_fill'] = round(tot_uv, 3)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_uvf.blend'), copy=True)
    R['saved_copy'] = True
    # ---------------------------------------------------------------- layout image + checker renders (after the copy is saved)
    try:
        for x in bpy.context.view_layer.objects: x.select_set(False)
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = bpy.data.objects['FUS_Fuselage']
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.export_layout(filepath=os.path.join(OUT, 'uvf_layout.png'), export_all=True, modified=False, mode='PNG', size=(4096, 4096), opacity=0.25)
        bpy.ops.object.mode_set(mode='OBJECT'); R['layout'] = 'ok'
    except Exception as ex:
        try: bpy.ops.object.mode_set(mode='OBJECT')
        except Exception: pass
        R['layout'] = 'failed: %s' % str(ex)[:300]
    img = bpy.data.images.new('UVF_grid', 4096, 4096); img.generated_type = 'COLOR_GRID'
    mt = bpy.data.materials.new('UVF_checker'); mt.use_nodes = True; nt = mt.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = UVN
    nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); bsdf = nt.nodes.get('Principled BSDF'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = tex
    for o in objs:
        for s in o.material_slots: s.link = 'DATA'
        o.data.materials.clear(); o.data.materials.append(mt)
    s = sc; s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
    sh.show_shadows = False; sh.show_cavity = False; sh.show_backface_culling = True
    s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'; s.render.resolution_percentage = 100
    for o in bpy.data.objects:
        if o.name.startswith(('BAKE_', 'CUT', 'REF_')) or o.get('msfs_env_occluder'): o.hide_render = True
    cd = bpy.data.cameras.new('uvfcam'); cam = bpy.data.objects.new('uvfcam', cd); s.collection.objects.link(cam); s.camera = cam
    def look(eye, tgt):
        e = Vector(eye); d = (Vector(tgt)-e).normalized(); q = d.to_track_quat('-Z', 'Y' if abs(d.z) > 0.95 else 'Z')
        M = q.to_matrix().to_4x4(); M.translation = e; return M
    for v in A['views']:
        cam.matrix_world = look(v['eye'], v['tgt']); cd.type = v.get('type', 'PERSP'); cd.clip_start = 0.05; cd.clip_end = 300
        if cd.type == 'ORTHO': cd.ortho_scale = v['size']
        else: cd.lens = v.get('lens', 50)
        s.render.resolution_x = v.get('W', 1600); s.render.resolution_y = v.get('H', 900)
        s.render.filepath = os.path.join(OUT, 'uvf_%s.png' % v['name']); bpy.ops.render.render(write_still=True)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]
R['sec'] = round(time.time() - R['t0'], 1)
json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
print('UVF', R.get('ok'), R['sec'])
