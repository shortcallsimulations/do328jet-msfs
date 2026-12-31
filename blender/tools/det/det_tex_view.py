# DETAILS texture review renders r1 (2026-11-13; from gbe_tex_view.py r2; views framed on each part's bounding box as det_uv_build r2). Background on the REVIEW COPY (det_review_r2.blend = main c8084007 + UV_TEX);
# nothing is saved. Renders every view twice with the same EEVEE light rig: 'before' = the flat glTF materials the exporter writes today, 'after' = a temporary
# material per set (DO328_<PFX>_ALBD sRGB + DO328_<PFX>_COMP: R AO / G roughness / B metallic, on UV_TEX) on every non-tex_keep slot of
# the objects tagged tex_set_uv for that set. AO is mixed into base colour at 0.6 (MSFS uses it for indirect light only - preview approx.)
#   blender -b det_review_r2.blend --python det_tex_view.py -- <final dir> <out dir> <views|all> <res%>
import bpy, sys, os, math, json, time, re, ast, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; FIN, OUT, VSEL, PCT = a[0], a[1], a[2], int(a[3]); TAGS = a[4].split(',') if len(a) > 4 else ['before', 'after']; os.makedirs(OUT, exist_ok=True)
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
    SETS = {'DETAILS': 'DET'}
    def mk_mat(S, P):
        mat = D.materials.new('DET_TEX_' + S); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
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
    try: sc.eevee.taa_render_samples = 48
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
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800; sc.render.resolution_percentage = PCT
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.clip_end = 300
    COV = ['LIGHT_LandingCover_L', 'LIGHT_LandingCover_R']
    # name: (objects, direction target -> camera, fov, hidden objects, near-point or None)
    V = {'pitot_lh': (['PROBE_Pitot_L'], (1.0, -0.6, -0.2), 28, [], None),
         'stby_aoa_lh': (['PROBE_Pitot_STBY', 'PROBE_AOA_L'], (1.0, -0.45, 0.15), 30, [], None),
         'tat': (['PROBE_TAT'], (0.7, -0.8, 0.5), 30, [], None),
         'ice_det': (['PROBE_IceDetector'], (-0.8, -0.6, -0.4), 30, [], None),
         'wiper_lh': (['FUS_Wiper_L'], (0.55, -1.0, 0.8), 30, [], None),
         'belly_atc_mkr': (['ANT_ATC1', 'ANT_MKR'], (0.6, -0.4, -1.0), 32, [], None),
         'belly_tcas_dme': (['ANT_TCAS_Bot', 'ANT_DME1'], (0.8, -0.3, -0.8), 32, [], None),
         'belly_adf_vhf2': (['ANT_PLATE_6_9', 'ANT_ADF1', 'ANT_VHF2'], (0.9, -0.3, -0.9), 32, [], None),
         'top_ant_fwd': (['ANT_TCAS_Top', 'ANT_ATC_Top', 'ANT_GPS'], (0.6, -0.35, 1.0), 32, [], None),
         'vhf1': (['ANT_VHF1'], (1.0, -0.4, 0.35), 30, [], None),
         'elt': (['ANT_ELT'], (0.8, -0.5, 1.0), 30, [], None),
         'vorloc_lh': (['ANT_VORLOC_L'], (1.0, -0.35, 0.45), 30, [], None),
         'beacon': (['LIGHT_BeaconTop'], (0.7, -0.6, 0.6), 30, [], None),
         'logo_lh': (['LIGHT_Logo_L'], (0.4, -0.5, -1.0), 30, [], None),
         'landing_lh': (['LIGHT_LandingWell_L', 'LIGHT_LandingLamp_L'], (0.9, -0.7, -0.6), 32, COV, None),
         'acl_belly': (['LIGHT_ACLBottom'], (0.6, -0.4, -1.0), 30, [], None),
         'wing_insp_lh': (['LIGHT_WingInsp_L'], (1.0, 0.35, 0.25), 30, [], None),
         'wingtip_lh': (['LIGHT_WingTip_L'], (0.7, -1.0, 0.5), 30, [], None),
         'wicks_lh': (['WING_StaticWicks_L'], (0.25, 0.7, 1.0), 40, [], None),
         'emergency_lh': (['LIGHT_Emergency'], (1.0, -0.2, 0.15), 30, [], (1.3, 9.5, 2.6))}
    base_hide = {o.name: o.hide_render for o in D.objects}
    for vn, (ON, dv, fov, hid, near) in V.items():
        if VSEL != 'all' and vn not in VSEL.split(','): continue
        ON = [n for n in ON if D.objects.get(n)]
        if not ON: continue
        for o in D.objects: o.hide_render = base_hide[o.name]
        for n in hid:
            if D.objects.get(n): D.objects[n].hide_render = True
        if near:
            o0 = D.objects[ON[0]]; pn = Vector(near); ctr = min((o0.matrix_world @ v.co for v in o0.data.vertices), key=lambda q: (q - pn).length); rad = 0.12
        else:
            pts = [D.objects[n].matrix_world @ Vector(c) for n in ON for c in D.objects[n].bound_box]
            mn = Vector([min(q[i] for q in pts) for i in range(3)]); mx = Vector([max(q[i] for q in pts) for i in range(3)])
            ctr = (mn + mx) * 0.5; rad = max((mx - mn).length * 0.5, 0.03)
        dist = rad * 1.2 / math.sin(math.radians(fov) * 0.5); C = ctr + Vector(dv).normalized() * dist
        cam.location = C; cam.rotation_euler = (ctr - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        for tag, after in (('before', False), ('after', True)):
            if tag not in TAGS: continue
            apply(after); t1 = time.time()
            sc.render.filepath = os.path.join(OUT, 'dettex_%s_%s.png' % (vn, tag)); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, tag, round(time.time() - t1, 1)])
            json.dump(R, open(os.path.join(OUT, '_dettex_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_dettex_report.json'), 'w'), indent=1)
print('DETTEX_DONE', R.get('ok'))
