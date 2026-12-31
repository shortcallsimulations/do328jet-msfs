# Fan-blade unwrap r1, step 1: dump the ENGINE sheet (UV_TEX triangles of all 18 ENGINE objects) and the full ENG_Fan_L / _R mesh data
# for the cloud unwrap / pack (fan_uv_plan.py).  Background on the main file, read only, nothing saved.
#   blender -b <main.blend> --factory-startup --python _fan_uv_dump.py -- <out.npz>
import bpy, sys, os, re, ast, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data
SRC = open(r"C:\dev\do328jet\blender\msfs_export.py", encoding='utf-8').read()
def lit(name):
    m = re.search(r'^' + name + r'\s*=\s*', SRC, re.M); i = m.end(); op = SRC[i]; cl = {'{': '}', '[': ']', '(': ')'}[op]; dep = 0; j = i; ins = None
    while True:
        c = SRC[j]
        if ins:
            if c == '\\': j += 1
            elif c == ins: ins = None
        elif c in '\'"': ins = c
        elif c == '#': j = SRC.index('\n', j); continue
        elif c == op: dep += 1
        elif c == cl:
            dep -= 1
            if dep == 0: break
        j += 1
    return ast.literal_eval(SRC[i:j + 1])
KEEP = set()
for nm in ('GLASS_OVR', 'GLASS_PBR', 'GAUGE_MAT', 'REG_MAT', 'ILT'): KEEP |= set(lit(nm))
KEEP |= set(re.findall(r"^GLASS_OVR\['([^']+)'\]\s*=", SRC, re.M))
def tex_keep(m):
    return m is not None and (m.name in KEEP or m.diffuse_color[3] < 0.999 or any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))
def mesh_arrays(me):
    nl, npo, nv = len(me.loops), len(me.polygons), len(me.vertices)
    uv = np.empty(nl * 2, np.float32); me.uv_layers['UV_TEX'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    ls = np.empty(npo, np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(npo, np.int32); me.polygons.foreach_get('loop_total', lt)
    mi = np.empty(npo, np.int32); me.polygons.foreach_get('material_index', mi)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    keep = np.array([tex_keep(m) for m in me.materials] or [False])
    return uv, lv, ls, lt, mi, co, keep
names = sorted(o.name for o in D.objects if 'texture set ENGINE (' in str(o.get('tex_set_uv', '')))
T = []; TO = []; TK = []; TP = []
S = {'names': names, 'mats': {}}
out = {}
for i, n in enumerate(names):
    o = D.objects[n]; me = o.data
    uv, lv, ls, lt, mi, co, keep = mesh_arrays(me)
    S['mats'][n] = [m.name if m else None for m in me.materials]
    kp = keep[np.minimum(mi, len(keep) - 1)]
    for k in range(1, int(lt.max()) - 1):
        m = lt >= k + 2
        if not m.any(): continue
        t = np.stack([uv[ls[m]], uv[ls[m] + k], uv[ls[m] + k + 1]], 1)
        T.append(t); TO.append(np.full(m.sum(), i, np.int16)); TK.append(kp[m]); TP.append(np.nonzero(m)[0].astype(np.int32))
    if n.startswith('ENG_Fan_'):
        s = n[-1]
        for k, v in zip(('uv', 'lv', 'ls', 'lt', 'mi', 'co', 'keep'), (uv, lv, ls, lt, mi, co, keep)): out['%s_%s' % (s, k)] = v
        out['%s_mw' % s] = np.array(o.matrix_world, np.float64)
out['tri_uv'] = np.concatenate(T); out['tri_obj'] = np.concatenate(TO); out['tri_keep'] = np.concatenate(TK); out['tri_poly'] = np.concatenate(TP)
np.savez_compressed(OUT, **out)
json.dump(S, open(OUT + '.json', 'w'), indent=1)
print('FAN_UV_DUMP_DONE', len(out['tri_uv']))
