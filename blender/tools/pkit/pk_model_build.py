# DO328JET paint-kit 3D model r1 / build r2 (the author 2026-11-16: "Some MSFS painters also like using blender. Is there a possibility of adding the external
# model to the paint kit?" - "Like just the shell no cabin or cockpit" - "I think it'll need to be full detail. I'll only share it with trusted
# creators and only if they ask for it").  NOT part of the public paint kit; a separate folder the author shares on request.
# Source = the deployed LOD00 exterior (exactly what the sim draws, same UVs as the paint kit): only the painted texture sets are kept -
# FUSELAGE / WINGS / NACELLES / TAIL (the four paint-kit PSDs) + GEAR_DOORS (not in the kit, shown with its default map) + the outer glass as
# a plain reference material.  No cabin, cockpit, engines, gear, bays, details, frost / ice shells, collision shell, rig or animations
# (armatures at rest, modifiers applied, animation cleared).  Custom normals kept.  Materials re-made as Principled with the shipped maps
# under textures\ (relative paths) - a painter overwrites textures\DO328_<SET>_ALBD.png with the PSD export and reloads.
#   blender -b --factory-startup --python pk_model_build.py -- <Exterior.gltf> <package texture dir> <out dir> <preview dir> <tmp dir> [zip name]
# r3 (2026-11-18, model r2 from the v1.92 exterior): optional 6th argument = the zip file name (default DO328JET_PaintKit_Model_r1.zip).
import bpy, bmesh, sys, os, shutil, json, hashlib, time, math, traceback
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; GLTF, TEX, OUT, PREV, TMP = a[:5]; ZN = a[5] if len(a) > 5 else 'DO328JET_PaintKit_Model_r1.zip'
R = {'t0': time.strftime('%Y-%m-%d %H:%M:%S'), 'src': GLTF, 'problems': []}
SETS = {'Fuselage': ('FUS', True), 'Wings': ('WNG', True), 'Nacelles': ('NAC', True), 'Tail': ('TAIL', True), 'GearDoors': ('GDR', False)}
KEEP = {'MX_M_TEX_FUSELAGE': 'Fuselage', 'MX_M_TEX_WINGS': 'Wings', 'MX_M_TEX_NACELLES': 'Nacelles', 'MX_M_TEX_TAIL': 'Tail', 'MX_M_TEX_GEAR_DOORS': 'GearDoors',
        'MX_M_Glass': 'Glass', 'MX_M_Glass_SS_Cabin': 'Glass', 'MX_M_WSOut_L': 'Glass', 'MX_M_WSOut_R': 'Glass'}
def keep_of(mname):
    if mname is None: return None
    b = mname
    if b in KEEP: return KEEP[b]
    if b.endswith('_SS') and b[:-3] in KEEP: return KEEP[b[:-3]]
    return None
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
try:
    R['src_md5'] = md5f(GLTF)
    os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True); os.makedirs(PREV, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=GLTF, import_shading='NORMALS')
    D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer
    R['imported'] = {'objects': len(D.objects), 'meshes': len(D.meshes), 'materials': len(D.materials)}
    for o in D.objects:
        if o.animation_data: o.animation_data_clear()
    for o in D.objects:
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'
    for ac in list(D.actions): D.actions.remove(ac)
    vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    # ---- evaluated copies of the parts we keep (world matrix kept on the object; faces of other materials dropped)
    col = D.collections.new('DO328JET_PaintKit'); sc.collection.children.link(col)
    parts = {k: [] for k in list(SETS) + ['Glass']}; tri_in = {}
    for o in [o for o in D.objects if o.type == 'MESH']:
        sets_here = {keep_of(m.name) for m in o.data.materials if m} - {None}
        if not sets_here: continue
        ev = o.evaluated_get(dg); me = D.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        mw = ev.matrix_world.copy()
        for st in sets_here:
            m2 = me.copy(); bm = bmesh.new(); bm.from_mesh(m2)
            dead = [f for f in bm.faces if keep_of(m2.materials[f.material_index].name if f.material_index < len(m2.materials) and m2.materials[f.material_index] else None) != st]
            bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(m2); bm.free()
            if not len(m2.polygons): D.meshes.remove(m2); continue
            tri_in[st] = tri_in.get(st, 0) + sum(len(p.vertices) - 2 for p in m2.polygons)
            n = D.objects.new('tmp_' + st, m2); n.matrix_world = mw; col.objects.link(n); parts[st].append(n)
        D.meshes.remove(me)
    R['tris_in'] = tri_in
    # ---- drop everything that was imported (keep only our copies)
    for o in [o for o in D.objects if o.users_collection and col not in o.users_collection]: D.objects.remove(o)
    for c in [c for c in D.collections if c != col]: D.collections.remove(c)
    # ---- materials
    def img(name):
        src = os.path.join(TEX, name.upper().replace('.PNG', '.PNG'))
        dst = os.path.join(OUT, 'textures', name)
        if not os.path.exists(dst): shutil.copy2(src, dst)
        im = D.images.load(dst); im.filepath = '//textures/' + name; return im
    def pk_mat(nm, code, has_norm):
        m = D.materials.new('PK_' + nm); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
        bsdf = N.get('Principled BSDF'); out = N.get('Material Output')
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UV_Livery'; uv.location = (-1100, 0)
        al = N.new('ShaderNodeTexImage'); al.image = img('DO328_%s_ALBD.png' % code); al.location = (-700, 300); al.label = 'ALBD - paint-kit export goes here'
        cp = N.new('ShaderNodeTexImage'); cp.image = img('DO328_%s_COMP.png' % code); cp.image.colorspace_settings.name = 'Non-Color'; cp.location = (-700, 0); cp.label = 'COMP (R occlusion, G roughness, B metal)'
        sp = N.new('ShaderNodeSeparateColor'); sp.location = (-400, 0)
        for t in (al, cp): L.new(uv.outputs['UV'], t.inputs['Vector'])
        L.new(al.outputs['Color'], bsdf.inputs['Base Color']); L.new(cp.outputs['Color'], sp.inputs['Color'])
        L.new(sp.outputs['Green'], bsdf.inputs['Roughness']); L.new(sp.outputs['Blue'], bsdf.inputs['Metallic'])
        if has_norm:
            nm_ = N.new('ShaderNodeTexImage'); nm_.image = img('DO328_%s_NORM.png' % code); nm_.image.colorspace_settings.name = 'Non-Color'; nm_.location = (-700, -300)
            nmap = N.new('ShaderNodeNormalMap'); nmap.location = (-400, -300); nmap.uv_map = 'UV_Livery'
            L.new(uv.outputs['UV'], nm_.inputs['Vector']); L.new(nm_.outputs['Color'], nmap.inputs['Color']); L.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        return m
    MATS = {k: pk_mat(k, c, hn) for k, (c, hn) in SETS.items()}
    g = D.materials.new('PK_Glass_reference'); g.use_nodes = True; b = g.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1.0); b.inputs['Roughness'].default_value = 0.05; b.inputs['Metallic'].default_value = 0.0
    g.diffuse_color = (0.02, 0.025, 0.03, 1.0); MATS['Glass'] = g
    # ---- one object per set: materials, UV name, join, apply transforms
    R['objects'] = {}
    for st, lst in parts.items():
        if not lst: R['problems'].append('no parts for ' + st); continue
        for o in lst:
            me = o.data; me.materials.clear(); me.materials.append(MATS[st])
            for p in me.polygons: p.material_index = 0
            uvs = [l.name for l in me.uv_layers]
            if not uvs: R['problems'].append('no UVs on a %s part' % st); continue
            for nmx in uvs[1:]: me.uv_layers.remove(me.uv_layers[nmx])
            me.uv_layers[0].name = 'UV_Livery'
            for k in list(me.keys()): del me[k]
        for o in D.objects: o.select_set(False)
        for o in lst: o.select_set(True)
        vl.objects.active = lst[0]; bpy.ops.object.join()
        o = vl.objects.active; o.name = 'DO328JET_' + ('Glass_reference' if st == 'Glass' else st); o.data.name = o.name
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        for k in list(o.keys()): del o[k]
        R['objects'][o.name] = {'faces': len(o.data.polygons), 'tris': sum(len(p.vertices) - 2 for p in o.data.polygons), 'verts': len(o.data.vertices),
                                'bbox': [[round(min(v.co[i] for v in o.data.vertices), 3) for i in range(3)], [round(max(v.co[i] for v in o.data.vertices), 3) for i in range(3)]]}
    for st, n in tri_in.items():
        on = 'DO328JET_' + ('Glass_reference' if st == 'Glass' else st)
        if R['objects'].get(on, {}).get('tris') != n: R['problems'].append('triangle count %s %s vs %s' % (on, R['objects'].get(on, {}).get('tris'), n))
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    sc.name = 'DO328JET paint kit'; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
    # light + world so Material Preview / renders look right
    w = D.worlds.new('PK_World'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.62, 0.72, 1.0); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8; sc.world = w
    sd = D.lights.new('PK_Sun', 'SUN'); sd.energy = 3.5; sun = D.objects.new('PK_Sun', sd); sun.rotation_euler = (math.radians(50), 0, math.radians(35)); col.objects.link(sun)
    # ---- deliverables.  r2 (sanitize): FBX first (no .blend path yet -> empty SrcDocumentUrl), written to the temp dir and its DocumentUrl
    #      prefix overwritten with a same-length neutral string; the .blend via bpy.data.libraries.write (scene + dependencies only - no window
    #      manager / UI / operator history, which carried the user's Documents folder), image paths stored as '//textures/<name>'.
    for o in D.objects: o.select_set(o.type == 'MESH')
    fb_tmp = os.path.join(TMP, 'DO328JET_PaintKit_Model.fbx')
    bpy.ops.export_scene.fbx(filepath=fb_tmp, use_selection=True, object_types={'MESH'}, path_mode='STRIP', embed_textures=False, mesh_smooth_type='OFF',
                             use_mesh_modifiers=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, axis_forward='-Z', axis_up='Y')
    fbx = open(fb_tmp, 'rb').read(); pre = (os.path.normpath(TMP) + os.sep).encode()
    neutral = (b'paintkit/model/files/' * 20)[:len(pre)]; R['fbx_prefix_hits'] = fbx.count(pre)
    open(os.path.join(OUT, 'DO328JET_PaintKit_Model.fbx'), 'wb').write(fbx.replace(pre, neutral)); os.remove(fb_tmp)
    ABS = {im.name: im.filepath for im in D.images if im.filepath}
    for im in D.images:
        if im.name in ABS: im.filepath = '//textures/' + im.name
    BLF = os.path.join(OUT, 'DO328JET_PaintKit_Model.blend'); raw = os.path.join(TMP, 'scan_uncompressed.blend')
    if os.path.exists(BLF): os.remove(BLF)
    bpy.data.libraries.write(BLF, {sc}, path_remap='NONE', fake_user=False, compress=True)
    bpy.data.libraries.write(raw, {sc}, path_remap='NONE', fake_user=False, compress=False)
    R['images'] = sorted((i.name, i.filepath) for i in D.images)
    for im in D.images:
        if im.name in ABS: im.filepath = ABS[im.name]
    # ---- previews (EEVEE, default livery)
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.film_transparent = False
    cd = D.cameras.new('PK_Cam'); cam = D.objects.new('PK_Cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.1; cd.clip_end = 500
    ctr = Vector((0.0, 0.0, 0.5))
    for nm, eye, tgt, lens in (('front_left', (14.0, -16.0, 4.5), (0.0, -1.5, 0.3), 35), ('left', (24.0, 0.5, 0.6), (0.0, 0.5, 0.6), 30),
                               ('rear_right_top', (-15.0, 18.0, 9.0), (0.0, 2.0, 0.5), 35), ('belly', (6.0, -4.0, -12.0), (0.0, 0.5, 0.0), 30),
                               ('nose_close', (3.2, -14.5, 1.2), (0.0, -9.0, 0.6), 40), ('top', (0.0, 1.0, 34.0), (0.0, 1.0, 0.0), 35)):
        cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
        sc.render.filepath = os.path.join(PREV, nm + '.png'); bpy.ops.render.render(write_still=True)
    # ---- sanitize check: no machine paths / user names in the deliverables
    BAD = (b'Users\\', b'Users/', b'do328_work', b'dev\\do328', b'dev/do328', b'MyFSProjects', b'PackageSources', b'msfs')
    for fn, p in (('DO328JET_PaintKit_Model.blend (uncompressed copy)', raw), ('DO328JET_PaintKit_Model.fbx', os.path.join(OUT, 'DO328JET_PaintKit_Model.fbx'))):
        b_ = open(p, 'rb').read(); R.setdefault('scan', {})[fn] = [h.decode() for h in BAD if h in b_]
        if R['scan'][fn]: R['problems'].append('machine path / name inside %s: %s' % (fn, R['scan'][fn]))
    os.remove(raw)
    R['out_files'] = {fn: [os.path.getsize(os.path.join(OUT, fn)), md5f(os.path.join(OUT, fn))[:8]] for fn in sorted(os.listdir(OUT)) if os.path.isfile(os.path.join(OUT, fn))}
    R['textures'] = {fn: md5f(os.path.join(OUT, 'textures', fn))[:8] for fn in sorted(os.listdir(os.path.join(OUT, 'textures')))}
    rd = os.path.join(OUT, 'README.txt')
    if not R['problems'] and os.path.exists(rd):
        import zipfile
        zp = os.path.join(os.path.dirname(OUT), ZN)
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for root, dirs, files in os.walk(OUT):
                for f in sorted(files): z.write(os.path.join(root, f), os.path.join('DO328JET_PaintKit_Model', os.path.relpath(os.path.join(root, f), OUT)))
        R['zip'] = [zp, os.path.getsize(zp), md5f(zp)[:8]]
    elif not os.path.exists(rd): R['problems'].append('README.txt missing in the output folder')
    R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(PREV, 'pk_model_build.json'), 'w'), indent=1, default=str); print('PK_MODEL_DONE', R.get('ok'))
