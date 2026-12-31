# FUSELAGE wall UV fix - review renders (2026-11-13). Background on a .blend (main = before, review copy = after), nothing saved:
# every FUSELAGE-set object's set slots (not tex_keep) get a temporary material with the DEPLOYED DO328_FUS_ALBD.PNG on UV_TEX, frame 100
# (main door open, Type III hatches out), EEVEE close-ups of the door / hatch edges.
#   blender -b <blend> --python _fusuv_view.py -- <albd png> <out dir> <tag>
import bpy, sys, os, json, re, ast, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; ALBD, OUT, TAG = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 'tag': TAG, 'renders': []}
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
    mat = D.materials.new('FUS_TEX_VIEW'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = D.images.load(ALBD); tx.interpolation = 'Closest'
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
    sc.frame_set(100)
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    for o in D.objects:
        if o.type == 'LIGHT': o.hide_render = True
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.9
    for nm_, en, rot in (('SUN', 4.0, (50, 0, -35)), ('SUN2', 1.6, (60, 0, 145)), ('SUN3', 1.2, (145, 0, 20))):
        s_ = D.objects.new(nm_, D.lights.new(nm_, 'SUN')); sc.collection.objects.link(s_); s_.data.energy = en; s_.rotation_euler = tuple(math.radians(x) for x in rot)
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.resolution_percentage = 100
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 300
    V = {'door_main_edge': ((2.7, 4.0, 2.3), (1.05, 5.48, 1.9), 46), 'door_main_close': ((1.9, 4.6, 2.9), (1.0, 5.48, 2.6), 40),
         'hatch_l': ((2.4, 12.9, 3.05), (1.17, 11.96, 2.69), 30), 'hatch_r': ((-2.7, 6.5, 3.0), (-1.05, 5.45, 2.69), 36)}
    for vn, (C, Tg, fov) in V.items():
        cam.location = C; cam.rotation_euler = (Vector(Tg) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); t1 = time.time(); bpy.ops.render.render(write_still=True)
        R['renders'].append([vn, round(time.time() - t1, 1)])
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(os.path.join(OUT, '_%s_report.json' % TAG), 'w'), indent=1)
print('FUSUV_VIEW_DONE', R.get('ok'))
