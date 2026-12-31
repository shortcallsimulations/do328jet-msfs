# Review-render helper, in memory only (nothing saved): give the switch-light caps the sim's dead-front look before _ltx_rend2.py runs, so
# NOW (mesh legends) and NEW (LTX quads) compare like for like.  Mirrors msfs_export: DEADFRONT_METAL -> metallic 1, roughness 0.7
# (DEADFRONT_ROUGH: cap body 0.92); LEG_DIM -> unlit legend colour x 0.13 (linear); LTX materials with tex_metal / tex_rough -> those values.
# blender -b <file.blend> --factory-startup --python _cap_simlook.py --python _ltx_rend2.py -- <out_dir> <tag> <views.json>
import bpy
DM = {'M_OH_Lens', 'M_OH_CapBody', 'M_OH_LegW', 'M_OH_LegA', 'M_OH_LegG', 'M_OH_LegR', 'M_OH_LegB'}
DR = {'M_OH_CapBody': 0.92}
LD = {'M_OH_LegW': 0.13, 'M_OH_LegA': 0.13, 'M_OH_LegG': 0.13, 'M_OH_LegR': 0.13, 'M_OH_LegB': 0.13}
n = {'metal': 0, 'dim': 0, 'ltx': 0}
for m in bpy.data.materials:
    met = rough = None
    if m.name in DM: met, rough = 1.0, DR.get(m.name, 0.7)
    if 'tex_metal' in m.keys() and float(m['tex_metal']) > 0:
        met, rough = float(m['tex_metal']), float(m.get('tex_rough', 0.5)); n['ltx'] += 1
    if m.name in LD:
        c = m.diffuse_color; f = LD[m.name]; m.diffuse_color = (c[0] * f, c[1] * f, c[2] * f, c[3]); n['dim'] += 1
    if met is None or not m.use_nodes or not m.node_tree: continue
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED':
            if not p.inputs['Metallic'].is_linked: p.inputs['Metallic'].default_value = met
            if not p.inputs['Roughness'].is_linked: p.inputs['Roughness'].default_value = rough
    n['metal'] += 1
print('CAP_SIMLOOK', n)
