# DO328JET texture sets 'PED' (pedestal avionics units) / 'EFB' (iPads + mounts) -> main file, BACKGROUND build (2026-10-22): the reviewed
# UV_TEX layout (tools/ck/<set>_uv/_<set>_uv_uvs.json, written by _<set>_uv_build.py on a copy of THIS main file) is written into the main
# file's parts by loop index (full topology signature checked per part), then material M_<SET>_TX (Painter export -> ALBD + Asobo COMP:
# R AO, G roughness, B metallic; props tex_base / tex_orm for msfs_export) goes on every TEX face (as tools/ck/avx_uv/_tex_assign.py).
# Everything else (lettering quads, lamps, screens, glass, logo faces) keeps its material.  Guard: object prop '<set>_tex' on the anchor.
#   blender -b <main.blend> --python _tex_set_apply_bg.py -- <SET> <new.blend>      -> saved next to the main file + <new>.json
import bpy, sys, os, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; SET, NEW = a[0], a[1]
CFG = {
 'PED': dict(uvs=r"C:\dev\do328jet\blender\tools\ck\ped_uv\_ped_uv_uvs.json", texdir=r"C:\dev\do328jet\blender\tex\ped", albd='DO328_PED_ALBD.PNG',
             comp='DO328_PED_COMP.PNG', spp='PED.spp', res=4096, anchor='CKPT_PED_CDU', dcol=(0.09, 0.09, 0.10, 1.0),
             tx=('M_PedKnob', 'M_PedKey', 'M_PedUnit', 'M_PedUnitFace', 'M_PedSlot', 'M_PedDzus', 'M_PedGrey', 'M_PedKeyBar', 'M_PedRecess')),   # M_PedKnobLine stays: integrally lit
 'EFB': dict(uvs=r"C:\dev\do328jet\blender\tools\ck\efb_uv\_efb_uv_uvs.json", texdir=r"C:\dev\do328jet\blender\tex\efb", albd='DO328_EFB_ALBD.PNG',
             comp='DO328_EFB_COMP.PNG', spp='EFB.spp', res=2048, anchor='CKPT_EFB_L', dcol=(0.045, 0.045, 0.05, 1.0),
             tx=('M_EFB_Case', 'M_EFB_CaseDark', 'M_EFB_Plate', 'M_EFB_Mount', 'M_EFB_Cup', 'M_EFB_Ball', 'M_EFB_Metal')),
 'OH': dict(uvs=r"C:\dev\do328jet\blender\tools\ck\oh_uv\n1\_oh_uv_uvs.json", texdir=r"C:\dev\do328jet\blender\tex\oh", albd='DO328_OH_ALBD.PNG',
            comp='DO328_OH_COMP.PNG', spp='none - procedural, tools/ck/oh_uv/cloud/build_oh_maps.py', res=4096, anchor='OH_ELEC_Panel', dcol=(0.032, 0.05, 0.117, 1.0),
            tx=('M_OH_Panel', 'M_OH_PanelBlack', 'M_OH_Bezel', 'M_OH_Back', 'M_OH_Dzus', 'M_OH_Slot', 'M_OH_Screw'))}
C = dict(CFG[SET]); D = bpy.data; R = {'set': SET, 'parts': 0, 'faces': 0, 'bad': []}
# v0.98 (Dzus notches): optional 3rd / 4th argument = UV json / texture folder of a rebuilt layout (default: the set's CFG)
if len(a) > 2: C['uvs'] = a[2]
if len(a) > 3: C['texdir'] = a[3]
R['uvs_path'] = C['uvs']; R['texdir'] = C['texdir']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def sig(me):
    h = hashlib.md5(); h.update(str([len(p.vertices) for p in me.polygons]).encode()); h.update(str([l.vertex_index for l in me.loops]).encode()); return h.hexdigest()
def tx_material():
    mn = 'M_%s_TX' % SET; m = D.materials.get(mn) or D.materials.new(mn)
    m['tex_base'] = C['albd']; m['tex_orm'] = C['comp']; m['tex_rough'] = 1.0
    m['detail'] = ('texture set %s, Painter project do328jet_tex\\projects\\%s (%d): albedo %s + COMP %s (R AO, G roughness, B metallic); UV_TEX'
                   % (SET, C['spp'], C['res'], C['albd'], C['comp']))
    m.diffuse_color = C['dcol']; m.roughness = 0.6; m.metallic = 0.0
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); P = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(P.outputs[0], out.inputs[0])
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'; ok = []
    def img(fn, cs):
        p = os.path.join(C['texdir'], fn)
        i = D.images.get(fn) or (D.images.load(p) if os.path.exists(p) else None)
        if i is None: return None
        i.colorspace_settings.name = cs; n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    ai = img(C['albd'], 'sRGB'); ci = img(C['comp'], 'Non-Color')
    if ai: nt.links.new(ai.outputs['Color'], P.inputs['Base Color'])
    if ci:
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ci.outputs['Color'], sp.inputs['Color'])
        nt.links.new(sp.outputs['Green'], P.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], P.inputs['Metallic'])
    R['img'] = [bool(ai), bool(ci)]
    return m
try:
    bpy.context.scene.frame_set(0); R['base_md5'] = md5(D.filepath)
    if D.objects[C['anchor']].get('%s_tex' % SET.lower()): raise RuntimeError('already applied')
    U = json.load(open(C['uvs'])); R['uvs_md5'] = md5(C['uvs'])
    for n, e in U.items():                       # pre-check everything before touching anything
        o = D.objects.get(n)
        if o is None: R['bad'].append((n, 'missing')); continue
        if sig(o.data) != e['sig'] or len(o.data.loops) != e['loops']: R['bad'].append((n, 'topology'))
    if R['bad']: raise RuntimeError('pre-check failed: %s' % R['bad'][:10])
    m = tx_material(); mn = m.name
    for n, e in U.items():
        o = D.objects[n]; me = o.data
        if me.users > 1: o.data = me = me.copy()
        lay = me.uv_layers.get('UV_TEX') or me.uv_layers.new(name='UV_TEX')
        lay.data.foreach_set('uv', e['uv']); me.uv_layers.active = lay
        o['tex_set'] = SET; o['tex_master'] = e['master']
        names = [s.material.name if s.material else '' for s in o.material_slots]
        if mn not in names: me.materials.append(m); names.append(mn)
        k = names.index(mn); nf = 0
        for p in me.polygons:
            if names[p.material_index] in C['tx']: p.material_index = k; nf += 1
        o['%s_tex' % SET.lower()] = 1; R['parts'] += 1; R['faces'] += nf
    D.objects[C['anchor']]['%s_tex' % SET.lower()] = '%s %s' % (SET, time.strftime('%Y-%m-%d'))
    R['ok'] = all(R['img'])
    if not R['ok']: raise RuntimeError('texture images missing in ' + C['texdir'])
    if os.path.normcase(os.path.dirname(NEW)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=NEW); R['new_md5'] = md5(NEW)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('TEXSET_APPLY_DONE', R.get('ok'), R.get('err', '')[-300:])
