# fan_tex_view (2026-11-14, fan repaint r7 review): tools/gbe/gbe_tex_view.py + fan close-up views + an 'after only' switch.
#   blender -b <main.blend> --python fan_tex_view.py -- <final dir> <out dir> <views|all> <res%> [after]
# ---- original header ----
# GEAR_BAYS + ENGINE texture review renders r2 (2026-11-13; r2: flat 'before' = the exporter's diffuse_color / metallic / roughness, close-up views). Background on the REVIEW COPY (gbe_review_r6.blend = main 7e01e9af + UV_TEX);
# nothing is saved. Renders every view twice with the same EEVEE light rig: 'before' = the flat glTF materials the exporter writes today, 'after' = a temporary
# material per set (DO328_<PFX>_ALBD sRGB + DO328_<PFX>_COMP: R AO / G roughness / B metallic, on UV_TEX) on every non-tex_keep slot of
# the objects tagged tex_set_uv for that set. AO is mixed into base colour at 0.6 (MSFS uses it for indirect light only - preview approx.)
#   blender -b gbe_review_r6.blend --python gbe_tex_view.py -- <final dir> <out dir> <views|all> <res%>
import bpy, sys, os, math, json, time, re, ast, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; FIN, OUT, VSEL, PCT = a[0], a[1], a[2], int(a[3]); os.makedirs(OUT, exist_ok=True)
AFTER_ONLY = len(a) > 4 and a[4] == 'after'
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'renders': []}
try:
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
    SETS = {'GEAR_BAYS': 'GBY', 'ENGINE': 'ENG'}
    def mk_mat(S, P):
        mat = D.materials.new('GBE_TEX_' + S); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
        ia = nt.nodes.new('ShaderNodeTexImage'); ia.image = D.images.load(os.path.join(FIN, 'DO328_%s_ALBD.PNG' % P)); ia.interpolation = 'Cubic'
        ic = nt.nodes.new('ShaderNodeTexImage'); ic.image = D.images.load(os.path.join(FIN, 'DO328_%s_COMP.PNG' % P)); ic.image.colorspace_settings.name = 'Non-Color'
        for t in (ia, ic): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ic.outputs['Color'], sp.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.6
        sk = lambda socks, n: [x for x in socks if x.name == n and x.type == 'RGBA'][0]   # Mix node: one A / B / Result socket per data type
        nt.links.new(ia.outputs['Color'], sk(mx.inputs, 'A')); nt.links.new(sp.outputs['Red'], sk(mx.inputs, 'B')); nt.links.new(sk(mx.outputs, 'Result'), bs.inputs['Base Color'])
        nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
        return mat
    TAGGED = {S: [o for o in D.objects if o.type == 'MESH' and ('texture set %s ' % S) in str(o.get('tex_set_uv', ''))] for S in SETS}
    R['tagged'] = {S: len(v) for S, v in TAGGED.items()}
    ORIG = {}   # (obj, slot) -> material
    for S, objs in TAGGED.items():
        for o in objs:
            for i, ms in enumerate(o.material_slots):
                if not tex_keep(ms.material): ORIG[(o.name, i)] = ms.material
    NEW = {S: mk_mat(S, P) for S, P in SETS.items()}
    FLAT = {}   # r2: 'before' = the flat glTF material the exporter writes today (baseColorFactor = diffuse_color, metallic, roughness)
    def flat(m):
        if m is None: return None
        if m.name not in FLAT:
            f = D.materials.new('FLAT_' + m.name); f.use_nodes = True; b = f.node_tree.nodes.get('Principled BSDF')
            b.inputs['Base Color'].default_value = tuple(m.diffuse_color); b.inputs['Metallic'].default_value = m.metallic; b.inputs['Roughness'].default_value = m.roughness
            FLAT[m.name] = f
        return FLAT[m.name]
    def apply(after):
        for S, objs in TAGGED.items():
            for o in objs:
                for i, ms in enumerate(o.material_slots):
                    if (o.name, i) in ORIG: ms.material = NEW[S] if after else flat(ORIG[(o.name, i)])
    R['slots_swapped'] = len(ORIG)
    sc.frame_set(0)
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 64
    except Exception: pass
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.85
    for o in [o for o in D.objects if o.type == 'LIGHT']: o.hide_render = True
    sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = math.radians(2)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sun2 = D.objects.new('SUN2', D.lights.new('SUN2', 'SUN')); sc.collection.objects.link(sun2); sun2.data.energy = 1.6; sun2.data.angle = math.radians(8)
    sun2.rotation_euler = (math.radians(60), 0, math.radians(145))
    sc.view_settings.view_transform = 'AgX'
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = lk; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.resolution_percentage = PCT
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 300
    COWL = [o for o in D.objects if o.name.startswith(('NAC_CowlDoor', 'NAC_DoorL', 'NAC_DoorR', 'NAC_CowlRod', 'NAC_OilDoor'))]
    V = {'mlg_lh': ((3.4, 9.6, 0.75), (1.25, 11.6, 1.35), 34, 0), 'mlg_wheel': ((3.3, 9.7, 0.8), (1.75, 10.75, 0.85), 28, 0), 'mlg_strut': ((3.0, 10.3, 1.25), (1.5, 11.2, 1.4), 32, 0),
         'nlg_close': ((1.6, 2.2, 0.9), (0.1, 3.3, 1.0), 34, 0),
         'nlg_lh': ((2.4, 0.9, 0.85), (0.2, 3.3, 1.45), 36, 0), 'gear_lh': ((5.2, 8.6, 0.9), (1.3, 12.4, 1.2), 46, 0),
         'mlg_well': ((1.6, 11.4, -0.3), (1.1, 11.4, 1.6), 60, 0), 'fan_lh': ((3.55, 4.4, 3.0), (3.55, 7.6, 3.0), 30, 0),
         'exhaust_lh': ((3.4, 13.8, 2.5), (3.55, 10.4, 3.0), 26, 0), 'core_lh': ((6.3, 8.6, 3.4), (3.55, 8.8, 3.0), 44, 1),
         'core_lh_low': ((5.6, 9.6, 1.6), (3.55, 8.8, 2.9), 44, 1),
         'fan_close': ((3.74, 6.6, 3.02), (3.556, 7.83, 2.92), 26, 0), 'fan_blade': ((3.62, 6.9, 3.25), (3.60, 7.83, 3.10), 22, 0),
         'fan_r': ((-3.556, 4.4, 3.0), (-3.556, 7.6, 3.0), 30, 0)}
    for vn, (C, Tg, fov, hide) in V.items():
        if VSEL != 'all' and vn not in VSEL.split(','): continue
        for o in COWL: o.hide_render = bool(hide)
        cam.location = C; cam.rotation_euler = (Vector(Tg) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        for tag, after in ((('after', True),) if AFTER_ONLY else (('before', False), ('after', True))):
            apply(after); t1 = time.time()
            sc.render.filepath = os.path.join(OUT, 'gbtex_%s_%s.png' % (vn, tag)); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, tag, round(time.time() - t1, 1)])
            json.dump(R, open(os.path.join(OUT, '_gbtex_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_gbtex_report.json'), 'w'), indent=1)
print('GBTEX_DONE', R.get('ok'))
