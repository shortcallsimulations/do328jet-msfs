"""DO328JET Type III exit placards as textures - exitpl r1 (2026-10-30; the author: "1 and 2 yes. Textures rather than mesh").
Proposal on a copy of main, NOT deployed.  After the author's 328JET photo p64 (RH forward exit; English placards) + pano 19 (LH exit).
The cpm5 exit trims (CAB_ExitTrimR, cab5 copy CAB_ExitTrimL) carry three white plates - the raised EXIT strip, the pictogram strip and the
EMERGENCY EXIT WEIGHT placard - with the lettering / pictograms modelled as mesh (M_ExitSignRed 92 + M_PSUDark 1993 + M_PictoOrange 40
faces per side); the hatch handle cover carries mesh text (HATCH_TypeIII_<s>_CoverText, 1203 faces).
r1: the mesh lettering / pictograms and both CoverText objects are removed; the plates' cabin-facing faces get M_ExitPlacards
(tex_base DO328_EXIT_PL_ALBD.PNG, drawn by tools\\ck\\exitpl\\mk_exitpl.py) with planar UVs onto the matching atlas region:
  EXIT strip (red EXIT, stacked), pictogram strip (4 opening steps), weight placard (30.2 LBS / 13.7 KG), cover placard (REMOVE COVER AND
  PULL HANDLE, lower two thirds - the red handle bar covers the top third).
UV layer: UV_TEX where the mesh has it (texture-set objects; the exporter turns it into UVMap), else UVMap.
Usage: blender -b <in.blend> --factory-startup --python exitpl_build_r1.py -- <check|save> [out.blend] <report.json> <png>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[2] if MODE == 'save' else argv[1]; PNG = argv[-1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
m = D.materials.get('M_ExitPlacards') or D.materials.new('M_ExitPlacards')
m['tex_base'] = 'DO328_EXIT_PL_ALBD.PNG'; m['tex_rough'] = 0.55; m.diffuse_color = (0.92, 0.91, 0.86, 1.0); m.roughness = 0.55; m.metallic = 0.0
m.use_nodes = True; nt = m.node_tree; bs = nt.nodes.get('Principled BSDF')
im = D.images.load(PNG, check_existing=True); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Smart'
nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.55
A = 2048.0
REG = {'exit': (0, 0, 160, 2048), 'picto': (192, 0, 432, 2048), 'weight': (512, 0, 1024, 357), 'cover': (512, 400, 1280, 784)}
def atlas(reg, u, v):
    x0, y0, x1, y1 = REG[reg]; return ((x0 + u * (x1 - x0)) / A, 1.0 - (y1 - v * (y1 - y0)) / A)
DROP = ('M_ExitSignRed', 'M_PSUDark', 'M_PictoOrange')
def uvlayer(bm, me):
    name = 'UV_TEX' if 'UV_TEX' in me.uv_layers else 'UVMap'
    return bm.loops.layers.uv.get(name) or bm.loops.layers.uv.new(name), name
def ensure_slot(o):
    if m.name not in [s.material.name for s in o.material_slots if s.material]: o.data.materials.append(m)
    return [s.material.name if s.material else None for s in o.material_slots].index(m.name)
for side, sg in (('R', 1.0), ('L', -1.0)):
    cd = Vector((sg, 0, 0))                    # towards the cabin centre
    o = D.objects['CAB_ExitTrim' + side]
    if o.data.users > 1: o.data = o.data.copy()
    mi = ensure_slot(o); mats = [s.material.name if s.material else None for s in o.material_slots]
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; N = M.to_3x3()
    dead = [f for f in bm.faces if mats[f.material_index] in DROP]
    R['dropped_' + side] = len(dead)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.faces.ensure_lookup_table()
    # islands of the white plates
    seen = set(); isl = []
    for f in bm.faces:
        if f.index in seen or mats[f.material_index] != 'M_PlacardWhite': continue
        st = [f]; comp = []; seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and mats[h.material_index] == 'M_PlacardWhite': seen.add(h.index); st.append(h)
        isl.append(comp)
    info = []
    for comp in isl:
        P = [M @ v.co for f in comp for v in f.verts]
        info.append({'faces': comp, 'zmin': min(p.z for p in P), 'zmax': max(p.z for p in P), 'yc': sum(p.y for p in P) / len(P),
                     'ymin': min(p.y for p in P), 'ymax': max(p.y for p in P)})
    if len(info) != 3: R['warn'].append('%s: %d white plates (expected 3)' % (side, len(info)))
    wt = max(info, key=lambda q: q['zmin']); strips = [q for q in info if q is not wt]
    strips.sort(key=lambda q: q['yc'] * sg)          # R: smaller y first = EXIT strip (forward); L: larger y first
    ex, pc = strips[0], strips[1]
    uvl, uvname = uvlayer(bm, o.data); nf = {}
    for reg, pl in (('exit', ex), ('picto', pc), ('weight', wt)):
        front = [f for f in pl['faces'] if (N @ f.normal).normalized().dot(cd) > 0.3]
        if reg == 'weight':
            nrm = sum(((N @ f.normal).normalized() * f.calc_area() for f in front), Vector()).normalized()
            up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        else: up = Vector((0, 0, 1))
        P = [M @ v.co for f in front for v in f.verts]
        y0, y1 = min(p.y for p in P), max(p.y for p in P); t = [p.dot(up) for p in P]; t0, t1 = min(t), max(t)
        for f in front:
            f.material_index = mi
            for lp in f.loops:
                p = M @ lp.vert.co
                u = (p.y - y0) / (y1 - y0) if sg > 0 else (y1 - p.y) / (y1 - y0)
                v = (p.dot(up) - t0) / (t1 - t0)
                lp[uvl].uv = atlas(reg, u, v)
        nf[reg] = (len(front), round(y1 - y0, 4), round(t1 - t0, 4))
    bm.to_mesh(o.data); bm.free()
    for i, l in enumerate(o.data.uv_layers):
        if l.name == uvname: o.data.uv_layers.active_index = i; l.active_render = True
    R['trim_' + side] = {'plates': nf, 'uv': uvname}
    # hatch handle cover
    h = D.objects['HATCH_TypeIII_%s_Trim' % side]
    if h.data.users > 1: h.data = h.data.copy()
    hmi = ensure_slot(h); hm = [s.material.name if s.material else None for s in h.material_slots]
    bm = bmesh.new(); bm.from_mesh(h.data); Mh = h.matrix_world; Nh = Mh.to_3x3()
    cov = [f for f in bm.faces if hm[f.material_index] == 'M_PlacardWhite']
    fr = max(cov, key=lambda f: (Nh @ f.normal).normalized().dot(cd)) if cov else None
    if fr is None or (Nh @ fr.normal).normalized().dot(cd) < 0.7:
        R['warn'].append('%s: no cabin-facing cover plate face' % side)
    else:
        uvl, uvname = uvlayer(bm, h.data)
        P = [Mh @ v.co for v in fr.verts]; y0, y1 = min(p.y for p in P), max(p.y for p in P); z0, z1 = min(p.z for p in P), max(p.z for p in P)
        fr.material_index = hmi
        for lp in fr.loops:
            p = Mh @ lp.vert.co
            u = (p.y - y0) / (y1 - y0) if sg > 0 else (y1 - p.y) / (y1 - y0)
            lp[uvl].uv = atlas('cover', u, (p.z - z0) / (z1 - z0))
        R['cover_' + side] = {'size': (round(y1 - y0, 4), round(z1 - z0, 4)), 'uv': uvname}
    bm.to_mesh(h.data); bm.free()
    ct = D.objects.get('HATCH_TypeIII_%s_CoverText' % side)
    if ct is not None:
        me_ = ct.data; D.objects.remove(ct); R['removed_' + side] = 'HATCH_TypeIII_%s_CoverText' % side
        if me_.users == 0: D.meshes.remove(me_)
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
