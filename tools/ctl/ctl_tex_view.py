# CONTROLS texture review renders r1c (from tools\\ytex\\yk_tex_view.py).  Background on the CONTROLS build (ctl_r1b.blend); nothing is saved.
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
    def mk_mat(nm='CTL_TEX', dr=FIN, pre='DO328_CTL'):
        mat = D.materials.new(nm); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
        ia = nt.nodes.new('ShaderNodeTexImage'); ia.image = D.images.load(os.path.join(dr, pre + '_ALBD.PNG')); ia.interpolation = 'Cubic'
        ic = nt.nodes.new('ShaderNodeTexImage'); ic.image = D.images.load(os.path.join(dr, pre + '_COMP.PNG')); ic.image.colorspace_settings.name = 'Non-Color'
        for t in (ia, ic): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ic.outputs['Color'], sp.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.6
        sk = lambda socks, n: [x for x in socks if x.name == n and x.type == 'RGBA'][0]
        nt.links.new(ia.outputs['Color'], sk(mx.inputs, 'A')); nt.links.new(sp.outputs['Red'], sk(mx.inputs, 'B')); nt.links.new(sk(mx.outputs, 'Result'), bs.inputs['Base Color'])
        nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
        return mat
    TAGGED = [o for o in D.objects if o.type == 'MESH' and 'texture set CONTROLS (' in str(o.get('tex_set_uv', ''))]
    R['tagged'] = sorted(o.name for o in TAGGED)
    if not TAGGED and TAGS == ['before']:            # the deployed main (no set yet): 'before' renders of the same 16 objects
        TAGGED = [D.objects[n] for n in ['CKPT_Pedal_L1', 'CKPT_Pedal_L2', 'CKPT_Pedal_R1', 'CKPT_Pedal_R2', 'CKPT_PedalArm_L1', 'CKPT_PedalArm_L2',
                  'CKPT_PedalArm_R1', 'CKPT_PedalArm_R2', 'CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R'] + ['CKPT_YK_%s_%s' % (k, s_) for s_ in 'LR' for k in ('TRIM', 'APDISC', 'TCS')]]
    if len(TAGGED) != 16: raise RuntimeError('tagged %r' % R['tagged'])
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
    NEW = mk_mat() if 'after' in TAGS else None
    # r1c: the deployed YOKE set (v1.99R2) on the yokes / columns / shakers in both looks, so the switches sit in the sim's context
    YK_TEX = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture"
    YMAT = mk_mat('YOKE_TEX', YK_TEX, 'DO328_YOKE'); R['yoke_set'] = []
    for o in [o for o in D.objects if o.type == 'MESH' and 'texture set YOKE (' in str(o.get('tex_set_uv', ''))]:
        sl = o.get('tex_slots'); sl = list(sl) if sl is not None else None
        for i, ms in enumerate(o.material_slots):
            om = ORIG[(o.name, i)]
            if sl is None or (om is not None and om.name in sl): ms.material = YMAT
        R['yoke_set'].append(o.name)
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
        if o.name.startswith(('CKPT_Seat', 'CKPT_SeatFleece', 'CKPT_SeatArm')): o.hide_render = True     # r1c: crew seats block the footwell views
    def ctr(names):
        pts = [D.objects[n].matrix_world @ Vector(c) for n in names for c in D.objects[n].bound_box]; return sum(pts, Vector()) / len(pts)
    def look(C, T, lens):
        cam.location = C; cam.rotation_euler = (T - C).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    # footwell light (preview only - the sim lights the footwell its own way)
    for s_, x_ in (('L', 0.48), ('R', -0.48)):
        fl = D.objects.new('FW' + s_, D.lights.new('FW' + s_, 'AREA')); sc.collection.objects.link(fl); fl.data.energy = 12; fl.data.size = 0.5
        fl.location = (x_, 3.35, 2.55); fl.rotation_euler = (math.radians(55), 0, 0)
        try: fl.visible_camera = False                                                   # r1d: the lamp quad showed in the footwell views
        except Exception: pass
    COLS = [o for o in D.objects if o.name.startswith(('CKPT_Column_', 'CKPT_Yoke', 'CKPT_YK_', 'CKPT_StickShaker')) and 'Click' not in o.name]   # r1c: click boxes stay hidden
    def hide_cols(h):
        for o in COLS: o.hide_render = h
    pL1, pL2 = ctr(['CKPT_Pedal_L1']), ctr(['CKPT_Pedal_L2']); pR1, pR2 = ctr(['CKPT_Pedal_R1']), ctr(['CKPT_Pedal_R2'])
    V = {}
    V['pedals_L'] = (lambda: look(Vector((0.48, 3.55, 2.42)), (pL1 + pL2) / 2, 30), True)
    V['pedal_L1'] = (lambda: look(pL1 + Vector((0.10, 0.30, 0.10)), pL1, 45), True)
    V['pedal_L2'] = (lambda: look(pL2 + Vector((0.0, 0.32, 0.12)), pL2, 45), True)         # r1c: (-0.10, ...) looked into the pedestal
    V['pedals_R'] = (lambda: look(Vector((-0.48, 3.55, 2.42)), (pR1 + pR2) / 2, 30), True)
    V['pedal_L2_front'] = (lambda: look(pL2 + Vector((0.0, 0.42, 0.06)), pL2 + Vector((0.0, 0.0, -0.02)), 50), True)   # r1e: as the author's photo
    V['boot_L'] = (lambda: look(ctr(['CKPT_ColumnBoot_L']) + Vector((-0.25, 0.45, 0.30)), ctr(['CKPT_ColumnBoot_L']), 50), False)
    V['boot_R'] = (lambda: look(ctr(['CKPT_ColumnBoot_R']) + Vector((0.25, 0.45, 0.30)), ctr(['CKPT_ColumnBoot_R']), 50), False)
    def ykh(side, off):
        y = D.objects['CKPT_Yoke_' + side]; s = 1 if side == 'L' else -1; h = y.matrix_world @ Vector((0.11 * s, 0.02, 0.12))
        look(h + y.matrix_world.to_3x3() @ Vector(off), h, 60)
    V['yk_switch_L'] = (lambda: ykh('L', (0.0, 0.15, 0.02)), False)
    V['yk_switch_R'] = (lambda: ykh('R', (0.0, 0.15, 0.02)), False)
    V['yk_tcs_L'] = (lambda: ykh('L', (0.03, -0.16, 0.04)), False)
    for vn, (fnc, hc) in V.items():
        if VSEL != 'all' and vn not in VSEL.split(','): continue
        hide_cols(hc); fnc()
        for tag, after in (('before', False), ('after', True)):
            if tag not in TAGS: continue
            apply(after); t1 = time.time()
            sc.render.filepath = os.path.join(OUT, 'ctltex_%s_%s.png' % (vn, tag)); bpy.ops.render.render(write_still=True)
            R['renders'].append([vn, tag, round(time.time() - t1, 1)])
            json.dump(R, open(os.path.join(OUT, '_ctltex_report.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(OUT, '_ctltex_report.json'), 'w'), indent=1)
print('YKTEX_DONE', R.get('ok'))
