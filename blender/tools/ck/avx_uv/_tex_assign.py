# DO328JET texture sets 'AVX' (GP-300 / LC-60 / CD-850) and 'STBY' (standby ADI / altimeter / compass) -> the sim (2026-10-20; the author on the
# pass-1 sheets: "Looks great you can deploy").  Same as tools/ck/du_uv/_du_tex_assign.py: material M_<SET>_TX (Painter export, Asobo COMP) on
# every TEX face of the tex_set parts (UV_TEX).  Legends, lit parts, glass, LCDs, gauge dials, markings keep their own materials.
# Idempotent; run on the open file (via a timer in the live session); assign_all() returns a dict.
import bpy, os
SETS = {
 'AVX': dict(texdir=r"C:\dev\do328jet\blender\tex\avx", albd='DO328_AVX_ALBD.PNG', comp='DO328_AVX_COMP.PNG', spp='AVX_panel_units.spp',
             tx=('M_FGP_Body', 'M_FGP_Bezel', 'M_OH_Back', 'M_FGP_Btn', 'M_OH_Knob', 'M_OH_KnobLine', 'M_FGP_Arrow', 'M_LC60_Body', 'M_LC60_Face',
                 'M_LC60_Btn', 'M_CDH_Body', 'M_CDH_Frame', 'M_CDH_Btn'), dcol=(0.10, 0.10, 0.11, 1.0)),
 'STBY': dict(texdir=r"C:\dev\do328jet\blender\tex\stby", albd='DO328_STBY_ALBD.PNG', comp='DO328_STBY_COMP.PNG', spp='STBY_instruments.spp',
              tx=('M_IN_Case', 'M_STBY_BezelA', 'M_STBY_BezelB', 'M_STBY_Ring', 'M_STBY_Mask', 'M_GP_Screw', 'M_STBY_Plane', 'M_STBY_PlaneK',
                  'M_STBY_Flag', 'M_STBY_Knob', 'M_OH_KnobLine', 'M_CMP_Body', 'M_CMP_Interior', 'M_OH_Back', 'M_OH_Chrome', 'M_CMP_Plate',
                  'M_CMP_Bayonet', 'M_CMP_CardBlk'), dcol=(0.05, 0.05, 0.055, 1.0))}
def tx_material(S, C):
    mn = 'M_%s_TX' % S
    m = bpy.data.materials.get(mn) or bpy.data.materials.new(mn)
    m['tex_base'] = C['albd']; m['tex_orm'] = C['comp']; m['tex_rough'] = 1.0
    m['detail'] = ('texture set %s, Painter project do328jet_tex\\projects\\%s (2048): albedo %s + COMP %s (R AO, G roughness, B metallic); UV_TEX'
                   % (S, C['spp'], C['albd'], C['comp']))
    m.diffuse_color = C['dcol']; m.roughness = 0.6; m.metallic = 0.0
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); P = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(P.outputs[0], out.inputs[0])
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'
    def img(fn, cs):
        p = os.path.join(C['texdir'], fn)
        i = bpy.data.images.get(fn) or (bpy.data.images.load(p) if os.path.exists(p) else None)
        if i is None: return None
        i.colorspace_settings.name = cs; n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    a = img(C['albd'], 'sRGB'); c = img(C['comp'], 'Non-Color')
    if a: nt.links.new(a.outputs['Color'], P.inputs['Base Color'])
    if c:
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(c.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], P.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], P.inputs['Metallic'])
    return m, bool(a), bool(c)
def assign(S):
    C = SETS[S]; m, ha, hc = tx_material(S, C); mn = m.name; R = {'parts': 0, 'faces': 0, 'skipped': [], 'img': [ha, hc]}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.get('tex_set') != S: continue
        if 'UV_TEX' not in o.data.uv_layers: R['skipped'].append(o.name); continue
        me = o.data
        if me.users > 1: R['skipped'].append(o.name + ' (shared mesh)'); continue
        names = [s.material.name if s.material else '' for s in o.material_slots]
        if mn not in names: me.materials.append(m); names.append(mn)
        k = names.index(mn); n = 0
        for p in me.polygons:
            if names[p.material_index] in C['tx']: p.material_index = k; n += 1
        o['%s_tex' % S.lower()] = 1; R['parts'] += 1; R['faces'] += n
    return R
def assign_all():
    return {S: assign(S) for S in SETS}
if __name__ == '__main__':
    print('TEX_ASSIGN', assign_all())
