# DO328JET - red warning panel legends as textures (v0.36, 2026-10-09; the author: annunciator panel 'Both / blurry text').
# exec() after the RWP is realized (build_mainpanel.py section 5 calls it; it can also run on its own on the built model).  Every
# CKPT_RWP_<key>_Lens becomes a plain lens block whose top face carries the unlit atlas (M_RWP_LensTex: smoked lens + grey dead-front
# lettering, tex/DO328_RWP_UNLIT_ALBD.PNG); every CKPT_RWP_<key>_Lit becomes one quad 0.18 mm above it with the lit atlas
# (M_RWP_LitTex: emissive, tex/DO328_RWP_LIT_EMIS.PNG).  The mesh lettering (cap 2.25 mm, ~0.35 mm strokes - half a screen pixel from
# the seat, smeared by the sim's TAA) is gone; node names, lit-twin visibility code and the CasLogic L:vars are unchanged.
# Atlas UVs from tex/rwp_atlas.json (tex/gen_rwp.py).  msfs_export.py tex_wire() turns the material props into glTF textures.
import bpy, bmesh, json, os
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
_AT = json.load(open(os.path.join(SCR, 'tex', 'rwp_atlas.json')))['uv']


def _mat(name, col, props, img, emis):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = col; m.metallic = 0.0; m.roughness = 0.35
    for k in ('tex_base', 'tex_emis', 'emis_k', 'tex_rough'):
        if k in m.keys(): del m[k]
    for k, v in props.items(): m[k] = v
    m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(p.outputs[0], out.inputs[0])
    path = os.path.join(SCR, 'tex', img)
    im = bpy.data.images.get(img)
    if im is None and os.path.exists(path): im = bpy.data.images.load(path); im.name = img
    elif im is not None: im.reload()
    if im is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Linear'
        if emis:
            nt.links.new(t.outputs[0], p.inputs['Emission Color'] if 'Emission Color' in p.inputs else p.inputs['Emission'])
            if 'Emission Strength' in p.inputs: p.inputs['Emission Strength'].default_value = 2.0
            p.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
        else:
            nt.links.new(t.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.35; p.inputs['Metallic'].default_value = 0.0
    return m


M_UNLIT = _mat('M_RWP_LensTex', (0.04, 0.032, 0.034, 1.0), {'tex_base': 'DO328_RWP_UNLIT_ALBD.PNG', 'tex_rough': 0.3},
               'DO328_RWP_UNLIT_ALBD.PNG', False)
M_LIT = _mat('M_RWP_LitTex', (0.5, 0.04, 0.03, 1.0), {'tex_emis': 'DO328_RWP_LIT_EMIS.PNG', 'emis_k': 1.0},
             'DO328_RWP_LIT_EMIS.PNG', True)


def _rect(ob):
    """lens rectangle (local x0, x1, y0, y1, z top) from the lens faces of a v2.8 lens part (or the quad of a rebuilt one)"""
    me = ob.data; keep = {i for i, ms in enumerate(me.materials) if ms and ms.name in ('M_RWP_Lens', 'M_RWP_LensTex')}
    vs = set()
    for f in me.polygons:
        if not keep or f.material_index in keep: vs.update(f.vertices)
    xs = [me.vertices[i].co.x for i in vs]; ys = [me.vertices[i].co.y for i in vs]; zs = [me.vertices[i].co.z for i in vs]
    return min(xs), max(xs), min(ys), max(ys), max(zs)


def _build(ob, quads, mats):
    """replace ob's mesh: quads = [(4 corners, uv corners or None, material index)]"""
    me = ob.data; bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    for corners, uvs, mi in quads:
        vv = [bm.verts.new(c) for c in corners]; f = bm.faces.new(vv); f.material_index = mi; f.smooth = False
        if uvs:
            for lp, uv in zip(f.loops, uvs): lp[uvl].uv = uv
    me.materials.clear()
    for m in mats: me.materials.append(m)
    for l in list(me.uv_layers): me.uv_layers.remove(l)
    bm.to_mesh(me); bm.free(); me.update()


def rwp_textures():
    lens_body = bpy.data.materials.get('M_RWP_Lens')
    done = []
    for ob in [o for o in bpy.data.objects if o.name.startswith('CKPT_RWP_') and o.name.endswith('_Lens')]:
        key = ob.name[len('CKPT_RWP_'):-len('_Lens')]
        if key not in _AT: continue
        x0, x1, y0, y1, zt = _rect(ob); zb = zt-0.0003; u0, v0, u1, v1 = _AT[key]
        # lens block: textured top, smoked sides / bottom
        q = [([(x0, y0, zt), (x1, y0, zt), (x1, y1, zt), (x0, y1, zt)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 0),
             ([(x0, y0, zb), (x0, y1, zb), (x1, y1, zb), (x1, y0, zb)], None, 1),
             ([(x0, y0, zb), (x1, y0, zb), (x1, y0, zt), (x0, y0, zt)], None, 1),
             ([(x1, y0, zb), (x1, y1, zb), (x1, y1, zt), (x1, y0, zt)], None, 1),
             ([(x1, y1, zb), (x0, y1, zb), (x0, y1, zt), (x1, y1, zt)], None, 1),
             ([(x0, y1, zb), (x0, y0, zb), (x0, y0, zt), (x0, y1, zt)], None, 1)]
        _build(ob, q, [M_UNLIT, lens_body or M_UNLIT])
        ob['legend_art'] = 'texture DO328_RWP_UNLIT_ALBD.PNG (v0.36 rwp_tex.py)'
        lit = bpy.data.objects.get('CKPT_RWP_%s_Lit' % key)
        if lit is not None:
            # the lit twin shares the lens frame (same matrix) - one quad 0.18 mm above the lens
            M = ob.matrix_world.inverted() @ lit.matrix_world
            if (M.translation.length > 1e-6) or abs(M.to_3x3().determinant()-1.0) > 1e-4:
                lit_local = [lit.matrix_world.inverted() @ (ob.matrix_world @ Vector(c)) for c in
                             ((x0, y0, zt+0.00018), (x1, y0, zt+0.00018), (x1, y1, zt+0.00018), (x0, y1, zt+0.00018))]
                corners = [tuple(v) for v in lit_local]
            else:
                corners = [(x0, y0, zt+0.00018), (x1, y0, zt+0.00018), (x1, y1, zt+0.00018), (x0, y1, zt+0.00018)]
            _build(lit, [(corners, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 0)], [M_LIT])
            lit['legend_art'] = 'texture DO328_RWP_LIT_EMIS.PNG (v0.36 rwp_tex.py)'
        done.append(key)
    return done


RWP_TEX_DONE = rwp_textures()
