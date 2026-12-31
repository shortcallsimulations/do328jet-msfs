# De-ice boot texture review renders (from tools/wtnn/_wtnn_view.py).  Background on the MAIN .blend (read-only, nothing saved), frame 0.
# 'before' = ALBD / COMP / NORM from <before dir>, 'after' = the same maps from <after dir> (both full map sets).
# Each set's material slots (not tex_keep, tex_slots rule as the exporter) get a temporary PBR material: deployed ALBD (sRGB) + COMP
# (R AO, G roughness, B metal) and, for the 'after' renders, the new DO328_<K>_NORM (DirectX -> green inverted for Blender's OpenGL
# normal map node).  Low sun so the details read.
#   blender -b <main.blend> --python _boots_view.py -- <before dir> <after dir> <views json> <out dir>
import bpy, sys, os, json, re, ast, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; BEF, AFT, VJ, OUT = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 'renders': [], 'slots': {}}
try:
    V = json.load(open(VJ))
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
    SETS = {'WINGS': 'WNG', 'TAIL': 'TAIL'}
    MAT = {}
    for S, K in SETS.items():
        for mode in ('before', 'after'):
            m = D.materials.new('WTNN_%s_%s' % (K, mode)); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
            uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'
            TEX = BEF if mode == 'before' else AFT
            def ld(p):
                im = D.images.load(p); im.name = '%s_%s_%s' % (mode, K, os.path.basename(p)); return im
            ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = ld(os.path.join(TEX, 'DO328_%s_ALBD.PNG' % K))
            tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = ld(os.path.join(TEX, 'DO328_%s_COMP.PNG' % K)); tc.image.colorspace_settings.name = 'Non-Color'
            for t in (ta, tc): nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
            sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tc.outputs['Color'], sp.inputs['Color'])
            nt.links.new(ta.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sp.outputs[1], bs.inputs['Roughness']); nt.links.new(sp.outputs[2], bs.inputs['Metallic'])
            if True:
                tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = ld(os.path.join(TEX, 'DO328_%s_NORM.PNG' % K)); tn.image.colorspace_settings.name = 'Non-Color'
                nt.links.new(uv.outputs['UV'], tn.inputs['Vector'])
                sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tn.outputs['Color'], sn.inputs['Color'])
                inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs[1], inv.inputs[1])
                cb = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs[0], cb.inputs[0]); nt.links.new(inv.outputs[0], cb.inputs[1]); nt.links.new(sn.outputs[2], cb.inputs[2])
                nm_ = nt.nodes.new('ShaderNodeNormalMap'); nm_.space = 'TANGENT'; nm_.uv_map = 'UV_TEX'; nt.links.new(cb.outputs['Color'], nm_.inputs['Color'])
                nt.links.new(nm_.outputs['Normal'], bs.inputs['Normal'])
            MAT[(K, mode)] = m
    SLOTS = []
    for S, K in SETS.items():
        n_sw = 0
        for n in TS[S]['objects']:
            o = D.objects.get(n)
            if o is None or o.type != 'MESH' or o.data.uv_layers.get('UV_TEX') is None: continue
            tsl = o.get('tex_slots')
            for ms in o.material_slots:
                if tex_keep(ms.material): continue
                if tsl is not None and (ms.material is None or ms.material.name not in list(tsl)): continue
                SLOTS.append((ms, K)); n_sw += 1
        R['slots'][K] = n_sw
    sc.frame_set(0)
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 64
    except Exception: pass
    for o in D.objects:
        if o.type == 'LIGHT': o.hide_render = True
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.60, 0.68, 0.80, 1); bg.inputs['Strength'].default_value = 0.55
    sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 5.0; sun.data.angle = math.radians(1.0)
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = 100
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 300
    for vn, v in V['views'].items():
        C, Tg = Vector(v['C']), Vector(v['T'])
        cam.location = C; cam.rotation_euler = (Tg - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(v['fov'])
        sun.rotation_euler = tuple(math.radians(x) for x in v['sun'])
        for mode in ('before', 'after'):
            for ms, K in SLOTS: ms.material = MAT[(K, mode)]
            sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (vn, mode)); t1 = time.time(); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, mode, round(time.time() - t1, 1)])
            json.dump(R, open(os.path.join(OUT, '_boots_view_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(os.path.join(OUT, '_boots_view_report.json'), 'w'), indent=1)
print('BOOTS_VIEW_DONE', R.get('ok'))
