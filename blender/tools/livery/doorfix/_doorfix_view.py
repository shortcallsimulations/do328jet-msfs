# Memphis door-hardware fix - review renders (2026-11-13).  Background on the MAIN (read-only, nothing saved), doors OPEN (frame 100).
# FUSELAGE-set slots (not tex_keep; tex_slots rule as the exporter) get a temporary material: the given FUS ALBD (sRGB) + the deployed FUS
# COMP (R AO / G rough / B metal) on UV_TEX.  'before' = the deployed Memphis map, 'after' = the fixed one.  Same EEVEE rig both times.
#   blender -b <main> --python _doorfix_view.py -- <before ALBD> <after ALBD> <COMP> <out dir> <frame>
import bpy, sys, os, json, re, ast, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; BEF, AFT, COMP, OUT, FR = a[0], a[1], a[2], a[3], int(a[4]); os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'renders': []}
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
    TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
    imc = D.images.load(COMP); imc.colorspace_settings.name = 'Non-Color'
    def mk(path, tag):
        m = D.materials.new('DF_' + tag); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
        uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'
        ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = D.images.load(path); tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = imc
        for t in (ta, tc): nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tc.outputs['Color'], sp.inputs['Color'])
        nt.links.new(ta.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sp.outputs[1], bs.inputs['Roughness']); nt.links.new(sp.outputs[2], bs.inputs['Metallic'])
        return m
    MB, MA = mk(BEF, 'before'), mk(AFT, 'after')
    SL = []
    for n in TS['FUSELAGE']['objects']:
        o = D.objects.get(n)
        if o is None or o.type != 'MESH' or o.data.uv_layers.get('UV_TEX') is None: continue
        tsl = o.get('tex_slots')
        for ms in o.material_slots:
            if tex_keep(ms.material): continue
            if tsl is not None and (ms.material is None or ms.material.name not in list(tsl)): continue
            SL.append(ms)
    R['slots'] = len(SL)
    sc.frame_set(FR)
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    for o in D.objects:
        if o.type == 'LIGHT': o.hide_render = True
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.8
    sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4.0; sun.data.angle = math.radians(2)
    sun.rotation_euler = (math.radians(55), 0, math.radians(-60))
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800; sc.render.resolution_percentage = 100
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01; cd.clip_end = 300
    V = {'airstair_lh': (['DOOR_MainStairs_L', 'DOOR_Main_L'], (1.0, 0.75, 0.45), 40),
         'airstair_low': (['DOOR_MainStairs_L', 'DOOR_Main_L'], (1.0, -0.5, -0.05), 40),
         'airstair_top': (['DOOR_MainStairs_L'], (0.9, 0.2, 0.9), 40),
         'door_frame_lh': (['FUS_DoorFrameMain_L'], (1.0, 0.35, 0.1), 40),
         'baggage_lh': (['DOOR_Baggage_L', 'DOOR_BaggageArm_L'], (1.0, 0.35, 0.2), 40),
         'service_rh': (['DOOR_Service_R', 'DOOR_ServiceArm_R'], (-1.0, 0.35, 0.2), 40)}
    dg = bpy.context.evaluated_depsgraph_get()
    for vn, (ON, dv, fov) in V.items():
        pts = []
        for n in ON:
            o = D.objects.get(n)
            if o is None: continue
            oe = o.evaluated_get(dg); pts += [oe.matrix_world @ Vector(c) for c in oe.bound_box]
        mn = Vector([min(q[i] for q in pts) for i in range(3)]); mx = Vector([max(q[i] for q in pts) for i in range(3)])
        ctr = (mn + mx) * 0.5; rad = max((mx - mn).length * 0.5, 0.05); dist = rad * 1.15 / math.sin(math.radians(fov) * 0.5)
        C = ctr + Vector(dv).normalized() * dist; cam.location = C; cam.rotation_euler = (ctr - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        for tag, m in (('before', MB), ('after', MA)):
            for ms in SL: ms.material = m
            sc.render.filepath = os.path.join(OUT, 'df_%s_%s.png' % (vn, tag)); t1 = time.time(); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, tag, round(time.time() - t1, 1)]); json.dump(R, open(os.path.join(OUT, '_df_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(os.path.join(OUT, '_df_report.json'), 'w'), indent=1)
print('DF_VIEW_DONE', R.get('ok'))
