# DO328JET texture set 'DU' -> the sim (2026-10-19; the author on the Painter pass: "Looks great ... the light sensor should be almost opaque white
# other than that it's perfect" -> "Go ahead and continue"): material M_DU_Bezel_TX (Painter export, Asobo COMP) on every bezel / key /
# knob paint face of the 26 tex_set 'DU' parts (UV_TEX).  Screens, glass, key legends, tick marks and the Honeywell logo keep their own
# materials.  Idempotent; run on the open file (review copy or, after OK, the main file via a timer); returns a dict.
#   tex_base / tex_orm   = file names in PackageSources ...\Dornier328Jet\texture (msfs_export.tex_wire -> ../texture/<name>)
#   node tree            = the same PNGs from blender\tex\du for the Blender viewport (the exporter writes its own MX_ materials)
import bpy, os
TEXDIR = r"C:\dev\do328jet\blender\tex\du"
ALBD, COMP = 'DO328_DU_BEZEL_ALBD.PNG', 'DO328_DU_BEZEL_COMP.PNG'
DU_TX = ('M_DU_Face', 'M_DU_Strip', 'M_DU_Mask', 'M_DU_Cell', 'M_DU_Key', 'M_GP_Screw')
def tx_material():
    m = bpy.data.materials.get('M_DU_Bezel_TX') or bpy.data.materials.new('M_DU_Bezel_TX')
    m['tex_base'] = ALBD; m['tex_orm'] = COMP; m['tex_rough'] = 1.0
    m['detail'] = ('DU-870 bezel / keys / knob, Painter project do328jet_tex\\projects\\DU_bezels.spp (texture set DU, 2048): '
                   'albedo %s + COMP %s (R AO, G roughness, B metallic); UV_TEX' % (ALBD, COMP))
    m.diffuse_color = (0.037, 0.039, 0.045, 1.0); m.roughness = 0.6; m.metallic = 0.0
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); P = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(P.outputs[0], out.inputs[0])
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV_TEX'
    def img(fn, cs):
        p = os.path.join(TEXDIR, fn)
        i = bpy.data.images.get(fn) or (bpy.data.images.load(p) if os.path.exists(p) else None)
        if i is None: return None
        i.colorspace_settings.name = cs; n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    a = img(ALBD, 'sRGB'); c = img(COMP, 'Non-Color')
    if a: nt.links.new(a.outputs['Color'], P.inputs['Base Color'])
    if c:
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(c.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], P.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], P.inputs['Metallic'])
    return m
def assign(objs=None):
    m = tx_material(); R = {'parts': 0, 'faces': 0, 'skipped': []}
    for o in (objs or bpy.data.objects):
        if o.type != 'MESH' or o.get('tex_set') != 'DU': continue
        if 'UV_TEX' not in o.data.uv_layers: R['skipped'].append(o.name); continue
        me = o.data; names = [s.material.name if s.material else '' for s in o.material_slots]
        if 'M_DU_Bezel_TX' not in names: me.materials.append(m); names.append('M_DU_Bezel_TX')
        k = names.index('M_DU_Bezel_TX'); n = 0
        for p in me.polygons:
            if names[p.material_index] in DU_TX: p.material_index = k; n += 1
        o['du_tex'] = 1; R['parts'] += 1; R['faces'] += n
    return R
if __name__ == '__main__':
    print('DU_TEX_ASSIGN', assign())
