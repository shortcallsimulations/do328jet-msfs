# YOKE texture review renders (from gse_tex_view.py).  Background on the YOKE UV review copy (yk_uv_*.blend); nothing is saved.
# Every view twice with the same EEVEE light rig: 'before' = the flat glTF materials the exporter writes today (diffuse colour / metal /
# rough), 'after' = DO328_YOKE_ALBD (sRGB) + DO328_YOKE_COMP (R AO / G roughness / B metallic) on UV_TEX for the slots that take the set
# (o['tex_slots'] or every slot).  AO mixed into base colour at 0.6 (MSFS: indirect light only - preview approx.).  The exterior shell
# (non-cockpit objects) is hidden so daylight reaches the flight deck.
#   blender -b yk_uv.blend --python yk_tex_view.py -- <final dir> <out dir> <views|all> <res%> [before,after]
import bpy, sys, os, math, json, time, traceback
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; FIN, OUT, VSEL, PCT = a[0], a[1], a[2], int(a[3]); TAGS = a[4].split(',') if len(a) > 4 else ['before', 'after']; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'renders': []}
try:
    def mk_mat():
        mat = D.materials.new('YOKE_TEX'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
        ia = nt.nodes.new('ShaderNodeTexImage'); ia.image = D.images.load(os.path.join(FIN, 'DO328_YOKE_ALBD.PNG')); ia.interpolation = 'Cubic'
        ic = nt.nodes.new('ShaderNodeTexImage'); ic.image = D.images.load(os.path.join(FIN, 'DO328_YOKE_COMP.PNG')); ic.image.colorspace_settings.name = 'Non-Color'
        for t in (ia, ic): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ic.outputs['Color'], sp.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.6
        sk = lambda socks, n: [x for x in socks if x.name == n and x.type == 'RGBA'][0]
        nt.links.new(ia.outputs['Color'], sk(mx.inputs, 'A')); nt.links.new(sp.outputs['Red'], sk(mx.inputs, 'B')); nt.links.new(sk(mx.outputs, 'Result'), bs.inputs['Base Color'])
        nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
        return mat
    TAGGED = [o for o in D.objects if o.type == 'MESH' and 'texture set YOKE (' in str(o.get('tex_set_uv', ''))]
    R['tagged'] = sorted(o.name for o in TAGGED)
    if len(TAGGED) != 6: raise RuntimeError('tagged %r' % R['tagged'])
    FLAT = {}
    def flat(m):
        if m is None: return None
        if m.name not in FLAT:
            f = D.materials.new('FLAT_' + m.name); f.use_nodes = True; b = f.node_tree.nodes.get('Principled BSDF')
            b.inputs['Base Color'].default_value = tuple(m.diffuse_color); b.inputs['Metallic'].default_value = m.metallic; b.inputs['Roughness'].default_value = m.roughness
            if m.diffuse_color[3] < 0.999:
                b.inputs['Alpha'].default_value = m.diffuse_color[3]
                try: f.surface_render_method = 'BLENDED'
                except Exception: pass
            FLAT[m.name] = f
        return FLAT[m.name]
    # every cockpit material -> its flat export look (the scene's own node trees may differ from the export)
    CK = [o for o in D.objects if o.type == 'MESH' and o.name.startswith(('CKPT_', 'PED_', 'OH_', 'GS_', 'MIP_', 'CAB_FD', 'FD_'))]
    ORIG = {(o.name, i): ms.material for o in D.objects if o.type == 'MESH' for i, ms in enumerate(o.material_slots)}
    for o in CK:
        for i, ms in enumerate(o.material_slots):
            if ms.material is not None and ms.material.name != 'M_OH_Click': ms.material = flat(ORIG[(o.name, i)])
    NEW = mk_mat()
    def apply(after):
        for o in TAGGED:
            sl = o.get('tex_slots'); sl = list(sl) if sl is not None else None
            for i, ms in enumerate(o.material_slots):
                om = ORIG[(o.name, i)]
                ms.material = NEW if (after and (sl is None or (om is not None and om.name in sl))) else flat(om)
    sc.frame_set(0)
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 64
    except Exception: pass
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.70, 0.80, 1); bg.inputs['Strength'].default_value = 0.9
    for o in [o for o in D.objects if o.type == 'LIGHT']: o.hide_render = True
    sun = D.objects.new('SUN', D.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.2; sun.data.angle = math.radians(2)
    sun.rotation_euler = (math.radians(35), 0, math.radians(200))
    fill = D.objects.new('FILL', D.lights.new('FILL', 'AREA')); sc.collection.objects.link(fill); fill.data.energy = 60; fill.data.size = 1.2
    fill.location = (0.0, 4.6, 3.3); fill.rotation_euler = (math.radians(-60), 0, 0)
    sc.view_settings.view_transform = 'AgX'
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = lk; break
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1000; sc.render.resolution_percentage = PCT
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.clip_end = 100
    # hide the exterior shell / cabin so the flight deck gets daylight
    for o in D.objects:
        if o.type == 'MESH' and not o.name.startswith(('CKPT_', 'PED_', 'OH_', 'GS_', 'MIP_', 'FD_')) and o.name not in {t.name for t in TAGGED}:
            o.hide_render = True
        if o.name.startswith(('CUT', 'REF_', 'BAKE_', 'COLLISION', 'PrevCam')) or 'Click' in o.name: o.hide_render = True
    def head(side):
        y = D.objects['CKPT_Yoke_' + side]; s = 1 if side == 'L' else -1
        return y.matrix_world @ Vector((0.114 * s, 0.018, 0.118)), y.matrix_world.to_3x3()
    def look(C, T, lens):
        cam.location = C; cam.rotation_euler = (T - C).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    V = {}
    hL, M3L = head('L'); hR, M3R = head('R'); yl = D.objects['CKPT_Yoke_L'].matrix_world; yr = D.objects['CKPT_Yoke_R'].matrix_world
    V['L_pilot'] = lambda: look(Vector((0.466, 4.05, 2.74)) + Vector((0, 0.05, 0.05)), yl @ Vector((0, 0, 0.05)), 40)
    V['L_head'] = lambda: look(hL + M3L @ Vector((0.02, 0.20, 0.03)), hL, 60)
    V['L_q34'] = lambda: look(yl @ Vector((0.22, 0.36, 0.20)), yl @ Vector((0.0, 0.0, 0.05)), 45)
    V['L_inboard'] = lambda: look(yl @ Vector((-0.16, 0.24, 0.16)), yl @ Vector((-0.115, 0.0, 0.10)), 55)
    V['L_pad'] = lambda: look(yl @ Vector((0.0, 0.22, 0.06)), yl @ Vector((0.0, 0.02, 0.01)), 55)
    V['R_head'] = lambda: look(hR + M3R @ Vector((-0.02, 0.20, 0.03)), hR, 60)
    V['R_pilot'] = lambda: look(Vector((-0.466, 4.05, 2.74)) + Vector((0, 0.05, 0.05)), yr @ Vector((0, 0, 0.05)), 40)
    V['pair'] = lambda: look(Vector((0.0, 4.75, 2.95)), Vector((0.0, 3.45, 2.45)), 26)
    V['col_L'] = lambda: look(Vector((0.02, 4.25, 2.45)), D.objects['CKPT_Column_L'].matrix_world @ Vector((0, 0, 0.35)), 32)
    for vn, fnc in V.items():
        if VSEL != 'all' and vn not in VSEL.split(','): continue
        fnc()
        for tag, after in (('before', False), ('after', True)):
            if tag not in TAGS: continue
            apply(after); t1 = time.time()
            sc.render.filepath = os.path.join(OUT, 'yktex_%s_%s.png' % (vn, tag)); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, tag, round(time.time() - t1, 1)])
            json.dump(R, open(os.path.join(OUT, '_yktex_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_yktex_report.json'), 'w'), indent=1)
print('YKTEX_DONE', R.get('ok'))
