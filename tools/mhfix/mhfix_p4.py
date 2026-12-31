# DO328JET mesh-health P4 (2026-11-24; the author: "You can go for P1-P4 for now" + "Skip cockpit for now"): modelled lettering -> textured
# lettering quads, the cockpit's own way (v0.92 LTX quads: a material with o['tex_leg'] exports with an RGBA atlas, alpha BLEND, through
# msfs_export tex_wire).  Per target object the lettering faces (listed materials) are grouped into blocks (same plane, < 6 mm apart); each
# block is rendered straight-on (orthographic, flat material colour, transparent background; 6 px/mm placard, 14 px/mm FA legends) into one atlas
# DO328_MH_LEG.PNG and replaced by ONE quad on the lettering's own plane in a new child object <name>_Leg (same parent / collections,
# UV_TEX = the atlas tile).  The lettering faces leave the original mesh; plates and everything else stay.
#   blender -b <src.blend> --python mhfix_p4.py -- <main.blend> <out.blend> <atlas dir>
import bpy, bmesh, sys, os, json, time, hashlib, traceback, math
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT, ADIR = a[0], a[1], a[2]; os.makedirs(ADIR, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'targets': {}}
TARGETS = {'DOOR_MainFlipStepUnder_L': ['M_PlacardBlack', 'M_PlacardRed'],      # door-handle placard (DE / EN, red DO NOT TOUCH box)
           'CAB_FA_Panel': ['M_FAPanelText']}                                     # FA panel legends
ATLAS = 'DO328_MH_LEG.PNG'; AW = 2048; PXMM = {'DOOR_MainFlipStepUnder_L': 6.0, 'CAB_FA_Panel': 14.0};   # px per mm: 6 mm letters / 1.8 mm legends
PAD = 6; GAP = 0.006; MARGIN = 0.0008; MINTRI = 40; MAXT = 1024
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def islands(faces):
    fs = set(faces); seen = set(); out = []
    for f in faces:
        if f in seen: continue
        st = [f]; seen.add(f); isl = []
        while st:
            g = st.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h in fs and h not in seen: seen.add(h); st.append(h)
        out.append(isl)
    return out
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF); sc.frame_set(0)
    mat = D.materials.get('M_MHLeg') or D.materials.new('M_MHLeg')
    mat['tex_leg'] = ATLAS; mat['tex_rough'] = '0.5'; mat['mh_leg'] = 'mesh-health P4 lettering atlas (mhfix_p4.py, 2026-11-24): RGBA, alpha BLEND'
    mat.diffuse_color = (0.1, 0.1, 0.1, 1.0)
    try: mat.blend_method = 'BLEND'
    except Exception: pass
    # ---------------------------------------------------------------- collect blocks
    blocks = []
    for name, tm in TARGETS.items():
        o = D.objects[name]; me = o.data; mw = o.matrix_world.copy(); n3 = mw.to_3x3().inverted().transposed()
        if me.users > 1: raise RuntimeError('%s mesh is shared' % name)
        idx = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name in tm]
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        tf = [f for f in bm.faces if f.material_index in idx]
        isl = islands(tf); info = []
        for I in isl:
            vs = {v for f in I for v in f.verts}; W = np.array([(mw @ v.co)[:] for v in vs])
            nv = sum(((n3 @ f.normal).normalized() * f.calc_area() for f in I), Vector()); nv = nv.normalized() if nv.length > 0 else Vector((0, 0, 1))
            info.append({'faces': I, 'W': W, 'n': nv, 'lo': W.min(0), 'hi': W.max(0)})
        # union islands: parallel normals (5 deg), planes within 1 mm, boxes within GAP
        par = list(range(len(info)))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i in range(len(info)):
            for j in range(i + 1, len(info)):
                A_, B_ = info[i], info[j]
                if A_['n'].dot(B_['n']) < math.cos(math.radians(5)): continue
                if abs(np.dot(A_['W'].mean(0) - B_['W'].mean(0), np.array(A_['n']))) > 0.001: continue
                if np.all(A_['lo'] - GAP <= B_['hi']) and np.all(B_['lo'] - GAP <= A_['hi']): par[find(i)] = find(j)
        grp = {}
        for i in range(len(info)): grp.setdefault(find(i), []).append(info[i])
        for k, G in enumerate(grp.values()):
            faces = [f for g in G for f in g['faces']]; W = np.concatenate([g['W'] for g in G])
            nv = sum((g['n'] * len(g['faces']) for g in G), Vector()).normalized()
            n = np.array(nv); c = W.mean(0); P = (W - c) - np.outer((W - c) @ n, n)
            ev, evec = np.linalg.eigh(P.T @ P); u = evec[:, -1]; u = u - n * (u @ n); u /= np.linalg.norm(u); v = np.cross(n, u)
            if abs(u[2]) > abs(u[0]) and abs(u[2]) > abs(u[1]):       # keep 'u' the more horizontal axis when the block is tall
                u, v = -v, u
            pu = (W - c) @ u; pv = (W - c) @ v; h = float(np.max((W - c) @ n))
            blocks.append({'obj': name, 'faces': faces, 'c': c, 'n': n, 'u': u, 'v': v, 'u0': float(pu.min()) - MARGIN, 'u1': float(pu.max()) + MARGIN,
                           'v0': float(pv.min()) - MARGIN, 'v1': float(pv.max()) + MARGIN, 'h': h, 'bm': bm, 'tris': sum(len(f.verts) - 2 for f in faces)})
        R['targets'][name] = {'text_faces': len(tf), 'islands': len(isl), 'blocks': len(grp), 'text_tris': sum(len(f.verts) - 2 for f in tf)}
    # ---------------------------------------------------------------- tiles (sizes) + shelf packing
    # simple shapes (plate border lines, boxes: few triangles over a big area) stay geometry - a quad would be mostly empty texture
    def simple(b):
        area = (b['u1'] - b['u0']) * (b['v1'] - b['v0']) * 1e6
        return b['tris'] < MINTRI or (b['tris'] < 120 and area > 2000.0)
    kept = [b for b in blocks if simple(b)]; blocks = [b for b in blocks if not simple(b)]
    R['kept_as_geometry'] = [{'obj': b['obj'], 'tris': b['tris'], 'size_mm': [round((b['u1'] - b['u0']) * 1000, 1), round((b['v1'] - b['v0']) * 1000, 1)]} for b in kept]
    for fac in (1.0, 0.85, 0.7, 0.6, 0.5):
        for b in blocks:
            pxmm = PXMM[b['obj']] * fac
            b['pw'] = int(math.ceil((b['u1'] - b['u0']) * 1000 * pxmm)); b['ph'] = int(math.ceil((b['v1'] - b['v0']) * 1000 * pxmm))
            s = min(1.0, MAXT / max(b['pw'], b['ph'])); b['pw'] = max(8, int(b['pw'] * s)); b['ph'] = max(8, int(b['ph'] * s))
        order = sorted(range(len(blocks)), key=lambda i: -blocks[i]['ph']); x = y = PAD; rowh = 0
        for i in order:
            b = blocks[i]
            if x + b['pw'] + PAD > AW: x = PAD; y += rowh + PAD; rowh = 0
            b['px'], b['py'] = x, y; x += b['pw'] + PAD; rowh = max(rowh, b['ph'])
        AH = 1 << int(math.ceil(math.log2(max(64, y + rowh + PAD))))
        if AH <= AW // 2: break                      # aim for a 2048 x 1024 atlas
    if AH > AW // 2: raise RuntimeError('atlas overflow %d' % AH)
    R['px_per_mm'] = {k: round(v * fac, 2) for k, v in PXMM.items()}
    R['atlas'] = {'w': AW, 'h': AH, 'blocks': len(blocks)}
    # ---------------------------------------------------------------- render tiles
    hide0 = {o.name: o.hide_render for o in D.objects}
    rs, ims, vs_, shd = sc.render, sc.render.image_settings, sc.view_settings, sc.display.shading
    SNAP = {'engine': rs.engine, 'film': rs.film_transparent, 'rx': rs.resolution_x, 'ry': rs.resolution_y, 'rp': rs.resolution_percentage,
            'fp': rs.filepath, 'ff': ims.file_format, 'cm': ims.color_mode, 'cdp': ims.color_depth, 'vt': vs_.view_transform, 'look': vs_.look,
            'exp': vs_.exposure, 'gam': vs_.gamma, 'light': shd.light, 'ct': shd.color_type, 'cav': shd.show_cavity, 'spec': shd.show_specular_highlight,
            'outl': shd.show_object_outline, 'aa': sc.display.render_aa, 'cam': sc.camera}
    for o in D.objects: o.hide_render = True
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_cavity = False; sh.show_specular_highlight = False; sh.show_object_outline = False
    sc.display.render_aa = '32'
    cd = D.cameras.new('MHL_Cam'); cam = D.objects.new('MHL_Cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = 'ORTHO'
    atlas = np.zeros((AH, AW, 4), np.float32); tmpdir = os.path.join(ADIR, 'tiles'); os.makedirs(tmpdir, exist_ok=True)
    for k, b in enumerate(blocks):
        src = D.objects[b['obj']]; bm = b['bm']
        t = bmesh.new(); vm = {}
        for f in b['faces']:
            vs = []
            for v in f.verts:
                if v not in vm: vm[v] = t.verts.new(src.matrix_world @ v.co)
                vs.append(vm[v])
            try:
                nf = t.faces.new(vs); nf.material_index = f.material_index
            except ValueError: pass
        tm_ = D.meshes.new('MHL_tmp'); t.to_mesh(tm_); t.free()
        for s_ in src.material_slots: tm_.materials.append(s_.material)
        to = D.objects.new('MHL_tmp', tm_); sc.collection.objects.link(to)
        cu = (b['u0'] + b['u1']) / 2; cv = (b['v0'] + b['v1']) / 2
        C = Vector(b['c']) + Vector(b['u']) * cu + Vector(b['v']) * cv + Vector(b['n']) * 0.05
        M = Matrix((Vector(b['u']), Vector(b['v']), Vector(b['n']))).transposed()   # camera X = u, Y = v, looks down -n
        cam.matrix_world = Matrix.Translation(C) @ M.to_4x4()
        cd.ortho_scale = max(b['u1'] - b['u0'], b['v1'] - b['v0']); cd.clip_start = 0.001; cd.clip_end = 0.2
        sc.render.resolution_x, sc.render.resolution_y = b['pw'], b['ph']; cd.sensor_fit = 'AUTO'
        fp = os.path.join(tmpdir, 'tile_%02d.png' % k); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
        img = D.images.load(fp); img.colorspace_settings.name = 'Non-Color'
        px = np.array(img.pixels[:], np.float32).reshape(b['ph'], b['pw'], 4); D.images.remove(img)
        atlas[b['py']: b['py'] + b['ph'], b['px']: b['px'] + b['pw']] = px        # Blender pixels are bottom-up: atlas row 0 = bottom = UV v 0
        D.objects.remove(to); D.meshes.remove(tm_)
        b['alpha_cov'] = round(float(px[..., 3].mean()), 3)
    D.objects.remove(cam); D.cameras.remove(cd)
    for o in D.objects:
        if o.name in hide0: o.hide_render = hide0[o.name]
    # the review copy keeps the main's scene / render settings
    rs.engine = SNAP['engine']; rs.film_transparent = SNAP['film']; rs.resolution_x = SNAP['rx']; rs.resolution_y = SNAP['ry']; rs.resolution_percentage = SNAP['rp']
    rs.filepath = SNAP['fp']; ims.file_format = SNAP['ff']; ims.color_mode = SNAP['cm']; ims.color_depth = SNAP['cdp']
    vs_.view_transform = SNAP['vt']; vs_.look = SNAP['look']; vs_.exposure = SNAP['exp']; vs_.gamma = SNAP['gam']
    shd.light = SNAP['light']; shd.color_type = SNAP['ct']; shd.show_cavity = SNAP['cav']; shd.show_specular_highlight = SNAP['spec']
    shd.show_object_outline = SNAP['outl']; sc.display.render_aa = SNAP['aa']; sc.camera = SNAP['cam']
    # straight alpha -> bleed the colour under transparent pixels (no dark fringes in the mips)
    a_ = atlas[..., 3:4]; rgb = atlas[..., :3]; col = (rgb * a_).reshape(-1, 3).sum(0) / max(float(a_.sum()), 1e-6)
    atlas[..., :3] = np.where(a_ > 0.004, rgb, col)
    im = D.images.new('MHL_Atlas', AW, AH, alpha=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels[:] = atlas.ravel(); im.filepath_raw = os.path.join(ADIR, ATLAS); im.file_format = 'PNG'; im.save(); D.images.remove(im)
    R['atlas_md5'] = md5f(os.path.join(ADIR, ATLAS))
    # ---------------------------------------------------------------- geometry: quads in <obj>_Leg, lettering faces out
    for name in TARGETS:
        o = D.objects[name]; me = o.data; bs = [b for b in blocks if b['obj'] == name]
        if not bs: continue
        mwi = o.matrix_world.inverted()
        lme = D.meshes.new(name + '_Leg'); lo = D.objects.new(name + '_Leg', lme)
        for c in o.users_collection: c.objects.link(lo)
        lo.parent = o.parent; lo.matrix_world = o.matrix_world.copy(); lme.materials.append(mat)
        t = bmesh.new(); uvl = t.loops.layers.uv.new('UV_TEX')
        for b in bs:
            c = Vector(b['c']); u = Vector(b['u']); v = Vector(b['v']); n = Vector(b['n']); off = n * (b['h'] + 0.00005)
            P = [c + u * b['u0'] + v * b['v0'] + off, c + u * b['u1'] + v * b['v0'] + off, c + u * b['u1'] + v * b['v1'] + off, c + u * b['u0'] + v * b['v1'] + off]
            U = [(b['px'], b['py']), (b['px'] + b['pw'], b['py']), (b['px'] + b['pw'], b['py'] + b['ph']), (b['px'], b['py'] + b['ph'])]
            order = [0, 1, 2, 3] if o.matrix_world.determinant() > 0 else [3, 2, 1, 0]     # world winding u x v = n (front faces the viewer)
            f = t.faces.new([t.verts.new(mwi @ P[i]) for i in order]); f.material_index = 0; f.smooth = False
            for l, i in zip(f.loops, order): l[uvl].uv = (U[i][0] / AW, U[i][1] / AH)
        t.to_mesh(lme); t.free()
        lo['single_sided'] = True; lo['mh_leg'] = 'lettering quads (mesh-health P4) for %s: %d block(s), atlas %s' % (name, len(bs), ATLAS)
        bm = bs[0]['bm']
        dead = [f for b in bs for f in b['faces']]          # converted blocks only
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        loose = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(me); me.update(); bm.free()
        o['mhfix_p4'] = 'modelled lettering (%s) moved to %s_Leg quads (atlas %s)' % (', '.join(TARGETS[name]), name, ATLAS)
        R['targets'][name].update({'quads': len(bs), 'tris_after': sum(len(p.vertices) - 2 for p in me.polygons), 'leg_obj': lo.name})
    R['blocks'] = [{'obj': b['obj'], 'tris': b['tris'], 'size_mm': [round((b['u1'] - b['u0']) * 1000, 1), round((b['v1'] - b['v0']) * 1000, 1)],
                    'px': [b['pw'], b['ph']], 'at': [b['px'], b['py']], 'alpha_cov': b['alpha_cov']} for b in blocks]
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('MHFIX_P4_DONE', R.get('ok'))
