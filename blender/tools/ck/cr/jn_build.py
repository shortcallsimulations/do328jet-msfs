# DO328JET cockpit junction REVIEW build (2026-10-18), re-runnable on the live session after the lift (cr_lift / cr_clip / cr_wsf) and
# jn_clip: 1) restore airframe lining meshes cut earlier from their *_pre_jn backups, 2) closeout panels from JSON (jn_closeout.py),
# 3) A-post lining ends on the shelf (faces below WL POST_Z in the foot box removed), 4) jn_cut timer job (lining / seal / reveal /
# window-frame / WSFrame faces in front of the closeout removed).  Result of the cut -> tools/ck/_jn_cut.json
import bpy, bmesh, json
JSON = globals().get('JSON'); POST_Z = globals().get('POST_Z', 2.835)
D = r"C:\dev\do328jet\blender\tools\ck\cr\\"
R = {'restored': []}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data is None or o.get('cr_dz') is not None: continue
    b = bpy.data.meshes.get(o.data.name + '_pre_jn')
    if b is None: continue
    cur = o.data; nm = cur.name; new = b.copy(); o.data = new
    if cur.users == 0: bpy.data.meshes.remove(cur)
    new.name = nm; R['restored'].append(o.name)
g = {'__name__': '__main__', 'JSON': JSON}; exec(open(D + 'jn_closeout.py', encoding='utf-8').read(), g); R['closeout'] = g['result']
R['post_cut'] = {}
for n in ('CKPT_WFAPost_L', 'CKPT_WFAPost_R'):
    o = bpy.data.objects[n]; me = o.data
    if bpy.data.meshes.get(me.name + '_pre_jn') is None:
        b = me.copy(); b.name = me.name + '_pre_jn'; b.use_fake_user = True
    M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if all((M @ v.co).z < POST_Z for v in f.verts) and all(3.30 < (M @ v.co).y < 3.70 for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free(); me.update(); R['post_cut'][n] = len(kill)
# v6: the windshield-frame bottom lip behind the closeout (BL 0.47-0.83, below WL 2.86) poked through the grey in places -> removed
R['wsf_cut'] = {}
for n in ('CKPT_WSFrame_L', 'CKPT_WSFrame_R'):
    o = bpy.data.objects[n]; me = o.data
    if bpy.data.meshes.get(me.name + '_pre_jn') is None:
        b = me.copy(); b.name = me.name + '_pre_jn'; b.use_fake_user = True
    M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if all((M @ v.co).z < globals().get('WSF_Z', 2.86) and 0.47 < abs((M @ v.co).x) < 0.83 for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free(); me.update(); R['wsf_cut'][n] = len(kill)
eyes = json.load(open(D + '_jn_eyes.json'))
CAND = ['CKPT_Liner', 'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R',
        'CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshieldSeal_R', 'CKPT_WFWindshield_L', 'CKPT_WFWindshield_R', 'CKPT_WSFrame_L', 'CKPT_WSFrame_R']
g2 = {'__name__': '__main__', 'EYES': eyes, 'REACH': 0.10, 'ITER': 4, 'CAND': CAND, 'BOX': [[0.44, 3.05, 2.60], [0.95, 3.65, 3.00]]}
exec(open(D + 'jn_cut.py', encoding='utf-8').read(), g2); R['cut'] = g2['result']
# v6: second pass - lining faces sitting within 2 cm in front of the (lifted) panel wings showed as grey stripes across the navy
g3 = {'__name__': '__main__', 'EYES': eyes, 'REACH': 0.02, 'ITER': 2, 'CAND': ['CKPT_Liner'], 'TARGET': ['CKPT_PanelWing_L', 'CKPT_PanelWing_R', 'CKPT_Panel'],
      'BOX': [[0.50, 3.00, 2.55], [0.98, 3.60, 2.86]], 'RP': r"C:\dev\do328jet\blender\tools\ck\_jn_cut2.json"}
exec(open(D + 'jn_cut.py', encoding='utf-8').read(), g3); R['cut2'] = g3['result']
result = R
