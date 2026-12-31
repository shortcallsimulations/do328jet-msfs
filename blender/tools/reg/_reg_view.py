# Exterior registration placement review r1 (2026-11-13; the author: dynamic reg on the rear fuselage, both sides; kit gets fixed + dynamic options).
# Background on the MAIN .blend (read-only, nothing saved), frame 0. FUSELAGE-set slots get the deployed default FUS ALBD (as _fusuv_view.py);
# for each variant in the plates json a conforming plate per side is built: grid on (STA y, WL z), each vertex = skin hit of a ray along -/+X
# (scene ray_cast, visible objects) + 4 mm along the hit normal; level letters (constant WL rows) as the SDK asks for fuselage registrations.
# u runs nose -> tail on the LH side and tail -> nose on the RH side, so the text reads from outside on both sides.
#   blender -b <main.blend> --python _reg_view.py -- <albd png> <text png> <plates json> <out dir>
import bpy, sys, os, json, re, ast, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; ALBD, TXT, PJ, OUT = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 'renders': [], 'plates': {}}
try:
    P = json.load(open(PJ))
    SRC = open(r"C:\dev\do328jet\blender\msfs_export.py", encoding='utf-8').read()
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
    TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
    mat = D.materials.new('FUS_TEX_VIEW'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = D.images.load(ALBD)
    nt.links.new(uvn.outputs['UV'], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.45
    n_sw = 0
    for n in TS['FUSELAGE']['objects']:
        o = D.objects.get(n)
        if o is None or o.type != 'MESH' or o.data.uv_layers.get('UV_TEX') is None: continue
        tsl = o.get('tex_slots')
        for ms in o.material_slots:
            if tex_keep(ms.material): continue
            if tsl is not None and (ms.material is None or ms.material.name not in list(tsl)): continue
            ms.material = mat; n_sw += 1
    R['slots_swapped'] = n_sw
    # registration preview material (the sim draws the atc_id text into this material; here a fixed text image)
    rm = D.materials.new('REG_VIEW'); rm.use_nodes = True; rt = rm.node_tree; rb = rt.nodes.get('Principled BSDF')
    ti = rt.nodes.new('ShaderNodeTexImage'); ti.image = D.images.load(TXT); ti.extension = 'CLIP'
    rt.links.new(ti.outputs['Color'], rb.inputs['Base Color']); rt.links.new(ti.outputs['Alpha'], rb.inputs['Alpha']); rb.inputs['Roughness'].default_value = 0.35
    for k_, v_ in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
        try: setattr(rm, k_, v_)
        except Exception: pass
    sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    plates = {}
    for var, pv in P['variants'].items():
        for side, sx in (('L', 1), ('R', -1)):
            y0, y1, z0, z1 = pv['y0'], pv['y1'], pv['z0'], pv['z1']; nu, nv = pv.get('nu', 48), pv.get('nv', 8)
            verts, uvs, miss, hitobj = [], [], 0, {}
            for j in range(nv + 1):
                for i in range(nu + 1):
                    y = y0 + (y1 - y0) * i / nu; z = z0 + (z1 - z0) * j / nv
                    ok, loc, nrm, idx, ob, mw = sc.ray_cast(dg, Vector((sx * 4.0, y, z)), Vector((-sx, 0, 0)))
                    if not ok: miss += 1; loc = Vector((sx * 1.0, y, z)); nrm = Vector((sx, 0, 0))
                    else: hitobj[ob.name] = hitobj.get(ob.name, 0) + 1
                    p = loc + nrm.normalized() * 0.004; verts.append(tuple(p))
                    u = i / nu; uvs.append((u if sx > 0 else 1 - u, j / nv))
            faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
            if sx < 0: faces = [f[::-1] for f in faces]
            me = D.meshes.new('REG_%s_%s' % (var, side)); me.from_pydata(verts, [], faces); me.update()
            ul = me.uv_layers.new(name='UVMap')
            for poly in me.polygons:
                for li in poly.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
            me.materials.append(rm)
            ob = D.objects.new('REG_%s_%s' % (var, side), me); sc.collection.objects.link(ob); ob.hide_render = True
            plates[(var, side)] = ob
            R['plates']['%s_%s' % (var, side)] = {'miss': miss, 'hit': hitobj, 'verts': [[round(c, 4) for c in v] for v in verts], 'nu': nu, 'nv': nv,
                                                 'size_m': [round(y1 - y0, 3), round(z1 - z0, 3)]}
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    for o in D.objects:
        if o.type == 'LIGHT': o.hide_render = True
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.9
    for nm_, en, rot in (('SUN', 4.0, (50, 0, -35)), ('SUN2', 1.6, (60, 0, 145)), ('SUN3', 1.0, (145, 0, 20))):
        s_ = D.objects.new(nm_, D.lights.new(nm_, 'SUN')); sc.collection.objects.link(s_); s_.data.energy = en; s_.rotation_euler = tuple(math.radians(x) for x in rot)
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = 100
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 400
    for vn, v in P['views'].items():
        for (var, side), ob in plates.items(): ob.hide_render = (var != v['var'])
        C, Tg = Vector(v['C']), Vector(v['T'])
        cam.location = C; cam.rotation_euler = (Tg - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(v['fov'])
        sc.render.filepath = os.path.join(OUT, 'reg_%s.png' % vn); t1 = time.time(); bpy.ops.render.render(write_still=True)
        R['renders'].append([vn, v['var'], round(time.time() - t1, 1)])
        json.dump(R, open(os.path.join(OUT, '_reg_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(os.path.join(OUT, '_reg_report.json'), 'w'), indent=1)
print('REG_VIEW_DONE', R.get('ok'))
