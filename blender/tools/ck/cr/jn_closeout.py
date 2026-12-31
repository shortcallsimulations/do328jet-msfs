# DO328JET cockpit junction REVIEW (2026-10-18): build CKPT_GSCloseout_L/_R from tools/ck/cr/_jn_closeout_L.json (cloud jn/closeout.py),
# RH mirrored; hide the old glareshield end pieces (GSEnd / GSEar, hide_render + viewport, original state in ['jn_hid']).  Review only.
import bpy, json, hashlib
P = globals().get('JSON', r"C:\dev\do328jet\blender\tools\ck\cr\_jn_closeout_L.json")
J = json.load(open(P)); R = {'md5': hashlib.md5(open(P, 'rb').read()).hexdigest()}
mat = bpy.data.materials.get('M_CkLiner')
coll = bpy.data.collections.get('INT_Cockpit')
for side, sg in (('L', 1), ('R', -1)):
    name = 'CKPT_GSCloseout_' + side
    V = [(sg*x, y, z) for x, y, z in J['verts']]
    Fc = [list(f) if sg > 0 else list(reversed(f)) for f in J['faces']]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], Fc); me.update()
    if J.get('matnames'):
        for mn in J['matnames']: me.materials.append(bpy.data.materials.get(mn))
        me.polygons.foreach_set('material_index', J['mats'])
    else: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    import bmesh as _bm
    _b = _bm.new(); _b.from_mesh(me); _bm.ops.remove_doubles(_b, verts=_b.verts, dist=2e-5); _b.to_mesh(me); _b.free(); me.update()
    o = bpy.data.objects.get(name)
    if o: old = o.data; o.data = me; bpy.data.meshes.remove(old) if old.users == 0 else None
    else: o = bpy.data.objects.new(name, me); coll.objects.link(o)
    me.name = name
    # normals toward the cabin (toward -|x| / +y / +z roughly): check the mean normal of the middle row
    import numpy as np
    n = np.array([list(p.normal) for p in me.polygons]).mean(0)
    if not J.get('oriented') and n[0]*sg > 0.0:   # pointing outboard -> flip (v6 JSON comes pre-oriented)
        for p in me.polygons: p.flip()
        me.update(); n = -n
    o['jn_review'] = 'closeout ' + ('v6' if J.get('oriented') else 'v1'); R[name] = [len(V), len(Fc), [round(float(v), 2) for v in n]]
hid = []
for n in ('CKPT_GSEnd_L', 'CKPT_GSEnd_R', 'CKPT_GSEar_L', 'CKPT_GSEar_R') + (('CKPT_GSBead_L', 'CKPT_GSBead_R') if J.get('bead_path') else ()):
    o = bpy.data.objects.get(n)
    if o is None: continue
    if o.get('jn_hid') is None: o['jn_hid'] = [o.hide_render, o.hide_viewport]
    o.hide_render = True; o.hide_viewport = True; hid.append(n)
R['hidden'] = hid
result = R
