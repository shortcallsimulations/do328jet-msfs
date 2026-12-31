# DO328JET step 2 (WINGS / TAIL / NACELLES texture sets) - READ-ONLY geometry dump for the UV design (cloud).  Main file in background,
# frame 0, never saved.  Per object of the three sets (texsets_draft.json): world-space vertices, polygons (loop start / count), loop
# vertex + edge indices, polygon normals (world), material names, edge seam / sharp flags, parent, animation flag, matrix.
#   usage: blender -b <main.blend> --python _wtn_dump.py -- <out.npz>
import bpy, sys, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
SETS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
sc = bpy.context.scene; sc.frame_set(0)
NAMES, SETOF = [], []
for s in ('WINGS', 'TAIL', 'NACELLES'):
    for n in SETS[s]['objects']: NAMES.append(n); SETOF.append(s)
V, PN, PLS, PLT, LV, LE, PM, ES, EH, EV = [], [], [], [], [], [], [], [], [], []
ov, op, ol, oe = [0], [0], [0], [0]; MATS = []; meta = []
def mid(name):
    if name not in MATS: MATS.append(name)
    return MATS.index(name)
for n in NAMES:
    o = bpy.data.objects[n]; me = o.data; M = np.array(o.matrix_world, dtype=np.float64)
    nv, npo, nl, ne = len(me.vertices), len(me.polygons), len(me.loops), len(me.edges)
    co = np.zeros(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    ls = np.zeros(npo, np.int64); me.polygons.foreach_get('loop_start', ls); lt = np.zeros(npo, np.int64); me.polygons.foreach_get('loop_total', lt)
    pn = np.zeros(npo * 3); me.polygons.foreach_get('normal', pn); Ni = np.linalg.inv(M[:3, :3]).T; pn = pn.reshape(-1, 3) @ Ni.T
    pn /= np.maximum(np.linalg.norm(pn, axis=1), 1e-12)[:, None]
    lv = np.zeros(nl, np.int64); me.loops.foreach_get('vertex_index', lv); le = np.zeros(nl, np.int64); me.loops.foreach_get('edge_index', le)
    mi = np.zeros(npo, np.int64); me.polygons.foreach_get('material_index', mi)
    slot = [mid(ms.material.name if ms.material else 'None') for ms in o.material_slots] or [mid('None')]
    pm = np.array([slot[k] if k < len(slot) else slot[-1] for k in mi], np.int64)
    es = np.zeros(ne, bool); me.edges.foreach_get('use_seam', es)
    sh = me.attributes.get('sharp_edge'); eh = np.zeros(ne, bool)
    if sh is not None and sh.domain == 'EDGE': sh.data.foreach_get('value', eh)
    ev = np.zeros(ne * 2, np.int64); me.edges.foreach_get('vertices', ev)
    V.append(co); PN.append(pn); PLS.append(ls + ol[-1]); PLT.append(lt); LV.append(lv + ov[-1]); LE.append(le + oe[-1]); PM.append(pm)
    ES.append(es); EH.append(eh); EV.append(ev.reshape(-1, 2) + ov[-1])
    ov.append(ov[-1] + nv); op.append(op[-1] + npo); ol.append(ol[-1] + nl); oe.append(oe[-1] + ne)
    meta.append({'name': n, 'set': SETOF[NAMES.index(n)], 'parent': o.parent.name if o.parent else None,
                 'anim': bool(o.animation_data and o.animation_data.action), 'M': M.tolist(), 'uv_layers': [u.name for u in me.uv_layers]})
np.savez_compressed(OUT, V=np.concatenate(V), PN=np.concatenate(PN), PLS=np.concatenate(PLS), PLT=np.concatenate(PLT), LV=np.concatenate(LV),
                    LE=np.concatenate(LE), PM=np.concatenate(PM), ES=np.concatenate(ES), EH=np.concatenate(EH), EV=np.concatenate(EV),
                    OV=np.array(ov), OP=np.array(op), OL=np.array(ol), OE=np.array(oe), MATS=np.array(MATS), META=np.array(json.dumps(meta)),
                    FILE=np.array(bpy.data.filepath))
print('WTN_DUMP_DONE', len(NAMES), op[-1], ol[-1])
