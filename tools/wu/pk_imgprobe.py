# read-only: image datablocks + the image nodes of the PK set materials (paint-kit model r2)
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--') + 1:][0]
R = {'images': [{'name': i.name, 'filepath': i.filepath, 'raw': i.filepath_raw, 'packed': bool(i.packed_file), 'src': i.source,
                 'cs': i.colorspace_settings.name, 'size': list(i.size)} for i in bpy.data.images], 'mats': {}}
def walk(nt, depth=0):
    out = []
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE': out.append({'node': n.name, 'img': n.image.name if n.image else None, 'depth': depth})
        if n.type == 'GROUP' and n.node_tree: out += walk(n.node_tree, depth + 1)
    return out
for m in bpy.data.materials:
    if m.node_tree: R['mats'][m.name] = walk(m.node_tree)
json.dump(R, open(OUT, 'w'), indent=1); print('IMGPROBE done')
