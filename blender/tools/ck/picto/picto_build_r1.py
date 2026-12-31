"""DO328JET cabin emergency-equipment pictogram strips - picto r1 (2026-10-30; the author: "1 and 2 yes. Textures rather than mesh").
Proposal on a copy of main, NOT deployed.  D-CIRJ pano 19 'back' (aft LH galley corner at the aisle: smoke hood (PBE) / first aid /
extinguisher / red arrow down) and pano 21 'front' (next to the FA seat: PBE / flashlight / extinguisher / arrow).
Texture: DO328_CAB_PICTO_ALBD.PNG (1024 x 1024, 4 x 4 tiles of 256 px: 0 PBE, 1 first aid, 2 extinguisher, 3 flashlight, 4 arrow), drawn
by tools\\ck\\picto\\mk_picto.py; material M_CabPicto (tex_base = the PNG, tex_rough 0.5 - exported as a baseColor texture like M_PM_Cards;
the PNG + its .PNG.xml (DECAL0, ForceNoAlpha) go to the package texture folder at deploy).
CAB_PictoStrips (static, single-sided quads 0.8 mm off the surface, UVMap):
  aft  - CAB_Galley forward face (STA 13.34) at the aisle corner, BL -0.0495, tiles 45 mm, WL 3.052 / 2.995 / 2.939 + arrow 2.895
         (positions back-projected from pano 19 onto the registered model)
  fwd  - D-CIRJ has it outboard of its EXIT sign box, where our FA seat's info panel sits -> placed on the FA seat top housing's aft face
         at its outboard edge (BL 0.619-0.647, WL 3.26-3.39, the free strip beside the attendant panel), tiles 28 mm.
Usage: blender -b <in.blend> --factory-startup --python picto_build_r1.py -- <check|save> [out.blend] <report.json> <png>
"""
import bpy, bmesh, sys, json, math, hashlib, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[2] if MODE == 'save' else argv[1]; PNG = argv[-1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
dg = bpy.context.evaluated_depsgraph_get()
m = D.materials.get('M_CabPicto') or D.materials.new('M_CabPicto')
m['tex_base'] = 'DO328_CAB_PICTO_ALBD.PNG'; m['tex_rough'] = 0.5; m.diffuse_color = (0.95, 0.95, 0.93, 1.0); m.roughness = 0.5; m.metallic = 0.0
m.use_nodes = True; nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
im = D.images.load(PNG, check_existing=True); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Smart'
nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.5
def uvrect(k, pad=0.0):
    c, r = k % 4, k // 4; u0, u1 = c / 4 + pad, (c + 1) / 4 - pad; v1, v0 = 1 - r / 4 - pad, 1 - (r + 1) / 4 + pad; return u0, v0, u1, v1
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); placed = []
def tile(c_guess, normal, right, up, w, h, k, allow, vr=None):
    n = Vector(normal).normalized(); hit, loc, nor, idx, ob, mt = sc.ray_cast(dg, Vector(c_guess) + n * 0.3, -n)
    if not hit or ob.name not in allow or nor.dot(n) < 0.98:
        R['warn'].append('tile %d at %s: hit %s' % (k, [round(x, 3) for x in c_guess], ob.name if hit else None)); return
    c = loc + n * 0.0008; r = Vector(right).normalized(); u = Vector(up).normalized()
    P = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
    u0, v0, u1, v1 = uvrect(k)
    if vr: dv = v1 - v0; v0, v1 = v1 - dv * vr[1], v1 - dv * vr[0]
    UV = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    vs = [bm.verts.new(p) for p in P]; f = bm.faces.new(vs); f.normal_update()
    if f.normal.dot(n) < 0:
        f.normal_flip()
    for lp in f.loops:
        j = vs.index(lp.vert); lp[uvl].uv = UV[j]
    placed.append((k, ob.name, [round(x, 4) for x in c]))
# aft strip: galley forward face (normal -y), viewed from the cabin: right = +x, up = +z
for k, z in ((0, 3.052), (1, 2.995), (2, 2.939)):
    tile((-0.0495, 13.34, z), (0, -1, 0), (1, 0, 0), (0, 0, 1), 0.045, 0.045, k, ('CAB_Galley',))
tile((-0.0495, 13.34, 2.903), (0, -1, 0), (1, 0, 0), (0, 0, 1), 0.045, 0.030, 4, ('CAB_Galley',), vr=(60 / 256, 206 / 256))
# fwd strip: FA seat top housing aft face (normal +y), viewed from the cabin: right = -x
for k, z in ((0, 3.375), (3, 3.343), (2, 3.311)):
    tile((0.633, 5.1065, z), (0, 1, 0), (-1, 0, 0), (0, 0, 1), 0.028, 0.028, k, ('CAB_FASeatUnit',))
tile((0.633, 5.1065, 3.285), (0, 1, 0), (-1, 0, 0), (0, 0, 1), 0.028, 0.018, 4, ('CAB_FASeatUnit',), vr=(60 / 256, 206 / 256))
me = D.meshes.new('CAB_PictoStrips'); bm.to_mesh(me); bm.free(); me.materials.append(m)
o = D.objects.new('CAB_PictoStrips', me)
gal = D.objects['CAB_Galley']
for c in gal.users_collection: c.objects.link(o)
o['single_sided'] = True; o['picto'] = 'r1 2026-10-30: emergency-equipment pictograms (textured quads, M_CabPicto)'
R['placed'] = placed; R['faces'] = len(me.polygons)
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
