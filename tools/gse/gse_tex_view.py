# GSE texture review renders (2026-11-24; from det/det_tex_view.py r1).  Background on the GSE UV REVIEW COPY (gse_uv_r2.blend = main 94076bdb
# + UV_TEX + ASU hose tube winding fix); nothing is saved.  Every view twice with the same EEVEE light rig: 'before' = the flat glTF materials
# the exporter writes today, 'after' = a temporary material (DO328_GSE_ALBD sRGB + DO328_GSE_COMP: R AO / G roughness / B metallic, on
# UV_TEX) on every slot of the objects tagged tex_set_uv for set GSE.  AO mixed into base colour at 0.6 (MSFS: indirect light only -
# preview approx.).  A concrete-grey ground plane at the hoses' ground level; the aircraft is hidden except in the overview.
#   blender -b gse_uv_r2.blend --python gse_tex_view.py -- <final dir> <out dir> <views|all> <res%> [before,after]
import bpy, sys, os, math, json, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; FIN, OUT, VSEL, PCT = a[0], a[1], a[2], int(a[3]); TAGS = a[4].split(',') if len(a) > 4 else ['before', 'after']; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'renders': []}
try:
    def mk_mat():
        mat = D.materials.new('GSE_TEX'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
        ia = nt.nodes.new('ShaderNodeTexImage'); ia.image = D.images.load(os.path.join(FIN, 'DO328_GSE_ALBD.PNG')); ia.interpolation = 'Cubic'
        ic = nt.nodes.new('ShaderNodeTexImage'); ic.image = D.images.load(os.path.join(FIN, 'DO328_GSE_COMP.PNG')); ic.image.colorspace_settings.name = 'Non-Color'
        for t in (ia, ic): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ic.outputs['Color'], sp.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.6
        sk = lambda socks, n: [x for x in socks if x.name == n and x.type == 'RGBA'][0]
        nt.links.new(ia.outputs['Color'], sk(mx.inputs, 'A')); nt.links.new(sp.outputs['Red'], sk(mx.inputs, 'B')); nt.links.new(sk(mx.outputs, 'Result'), bs.inputs['Base Color'])
        nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
        return mat
    TAGGED = [o for o in D.objects if o.type == 'MESH' and 'texture set GSE (' in str(o.get('tex_set_uv', ''))]
    R['tagged'] = sorted(o.name for o in TAGGED)
    if len(TAGGED) != 6: raise RuntimeError('tagged %r' % R['tagged'])
    ORIG = {(o.name, i): ms.material for o in TAGGED for i, ms in enumerate(o.material_slots)}
    NEW = mk_mat(); FLAT = {}
    def flat(m):
        if m is None: return None
        if m.name not in FLAT:
            f = D.materials.new('FLAT_' + m.name); f.use_nodes = True; b = f.node_tree.nodes.get('Principled BSDF')
            b.inputs['Base Color'].default_value = tuple(m.diffuse_color); b.inputs['Metallic'].default_value = m.metallic; b.inputs['Roughness'].default_value = m.roughness
            FLAT[m.name] = f
        return FLAT[m.name]
    def apply(after):
        for o in TAGGED:
            for i, ms in enumerate(o.material_slots): ms.material = NEW if after else flat(ORIG[(o.name, i)])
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
    # ground (apron concrete grey) just under the hoses
    GZ = min((o.matrix_world @ Vector(c)).z for o in TAGGED for c in o.bound_box) - 0.002
    gm = D.meshes.new('GROUND'); s_ = 60.0
    gm.from_pydata([(-s_, -s_ + 10, GZ), (s_, -s_ + 10, GZ), (s_, s_ + 10, GZ), (-s_, s_ + 10, GZ)], [], [(0, 1, 2, 3)]); gm.update()
    gmat = D.materials.new('GROUND'); gmat.use_nodes = True; gb = gmat.node_tree.nodes.get('Principled BSDF')
    gb.inputs['Base Color'].default_value = (0.32, 0.31, 0.29, 1); gb.inputs['Roughness'].default_value = 0.9; gm.materials.append(gmat)
    gnd = D.objects.new('GROUND', gm); sc.collection.objects.link(gnd); R['ground_z'] = round(GZ, 4)
    GSE_N = {o.name for o in TAGGED}
    def bb(names):
        pts = [D.objects[n].matrix_world @ Vector(c) for n in names for c in D.objects[n].bound_box]
        mn = Vector([min(q[i] for q in pts) for i in range(3)]); mx = Vector([max(q[i] for q in pts) for i in range(3)]); return (mn + mx) * 0.5, (mx - mn).length * 0.5
    def lowest(n, off=0.0):
        o = D.objects[n]; v = min((o.matrix_world @ v.co for v in o.data.vertices), key=lambda q: q.z); return v + Vector((0, 0, off))
    # name: (frame objects or (centre, radius), direction target -> camera, fov, aircraft visible)
    V = {'gpu_a': (['GSE_GPU'], (1.0, -0.9, 0.55), 34, False), 'gpu_b': (['GSE_GPU'], (-1.0, 0.8, 0.5), 34, False),
         'acu_a': (['GSE_ACU'], (1.0, -0.7, 0.5), 34, False), 'acu_b': (['GSE_ACU'], (-1.0, 0.7, 0.5), 34, False),
         'asu_a': (['GSE_ASU'], (1.0, -0.8, 0.5), 34, False), 'asu_b': (['GSE_ASU'], (-1.0, 0.6, 0.5), 34, False),
         'pca_hose': (lambda: (lowest('GSE_ACU_Hose', 0.1), 0.75), (0.7, -0.8, 0.6), 34, False),
         'asu_hose': (lambda: (lowest('GSE_ASU_Hose', 0.05), 0.45), (0.8, -0.6, 0.6), 34, False),
         'gpu_cable': (lambda: (bb(['GSE_GPU_Cable'])[0], 0.75), (-0.8, 0.6, 0.6), 34, False),
         'asu_stack': (lambda: (Vector((0.45, 27.4, 2.55)), 0.35), (0.8, -0.6, 0.55), 34, False),
         'gpu_panel': (lambda: (Vector((1.86, 2.8, 1.75)), 0.45), (-1.0, -0.15, 0.25), 34, False),
         'overview': (['GSE_GPU', 'GSE_ACU', 'GSE_ASU', 'GSE_ACU_Hose', 'GSE_ASU_Hose'], (1.0, -0.55, 0.45), 40, True)}
    base_hide = {o.name: o.hide_render for o in D.objects}
    for vn, (FR, dv, fov, ac) in V.items():
        if VSEL != 'all' and vn not in VSEL.split(','): continue
        for o in D.objects:
            o.hide_render = base_hide[o.name] if (ac or o.name in GSE_N or o.type != 'MESH' or o.name == 'GROUND') else True
        ctr, rad = FR() if callable(FR) else bb(FR)
        dist = rad * 1.15 / math.sin(math.radians(fov) * 0.5); C = ctr + Vector(dv).normalized() * dist
        cam.location = C; cam.rotation_euler = (ctr - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        for tag, after in (('before', False), ('after', True)):
            if tag not in TAGS: continue
            apply(after); t1 = time.time()
            sc.render.filepath = os.path.join(OUT, 'gsetex_%s_%s.png' % (vn, tag)); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, tag, round(time.time() - t1, 1)])
            json.dump(R, open(os.path.join(OUT, '_gsetex_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_gsetex_report.json'), 'w'), indent=1)
print('GSETEX_DONE', R.get('ok'))
