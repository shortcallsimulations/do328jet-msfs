# DO328JET v1.70 paint check (background, nothing saved): does the new LOD00 + new ENG maps show the fan as the shipped LOD00 + shipped
# maps do?  r2: per TRIANGLE (matched by its three positions; vertices sit on island borders, where any sample mixes in the gutter):
# ALBD / COMP sampled at 3 interior barycentric points with the new UVs in the new maps vs the shipped UVs in the shipped maps.
# Reports the differences (0-255) per map and COMP channel (R AO, G roughness, B metal).
#   blender -b --factory-startup --python _v170_texcheck.py -- <deployed model dir> <deployed texture dir> <staged pkg dir> <out.json>
import bpy, sys, os, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; DM, DT, SP, OUT = a[0], a[1], a[2], a[3]
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def load(gp):
    j = json.load(open(gp, encoding='utf-8')); b = open(os.path.join(os.path.dirname(gp), j['buffers'][0]['uri']), 'rb').read()
    def acc(ai):
        x = j['accessors'][ai]; bv = j['bufferViews'][x['bufferView']]; n = NC[x['type']]; dt = np.dtype(CT[x['componentType']]); isz = dt.itemsize * n
        off = bv.get('byteOffset', 0) + x.get('byteOffset', 0); st = bv.get('byteStride', 0) or isz
        buf = np.frombuffer(b, np.uint8, count=st * (x['count'] - 1) + isz, offset=off)
        return (buf.view(dt).reshape(x['count'], n) if st == isz else np.lib.stride_tricks.as_strided(buf, (x['count'], isz), (st, 1)).copy().view(dt).reshape(x['count'], n)).astype(np.float64)
    out = {}
    for m in j['meshes']:
        if m.get('name') in ('ENG_Fan_L', 'ENG_Fan_R'):
            pr = m['primitives'][0]; p = pr['attributes']; out[m['name']] = (acc(p['POSITION']), acc(p['NORMAL']), acc(p['TEXCOORD_0']), acc(pr['indices']).astype(np.int64).reshape(-1, 3))
    return out
def img(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); return px.reshape(h, w, 4)[::-1, :, :3] * 255.0   # rows top-down
def sample(I, uv):
    h, w = I.shape[:2]; x = uv[:, 0] * w - 0.5; y = uv[:, 1] * h - 0.5            # glTF uv: v down = image rows top-down
    x0 = np.clip(np.floor(x).astype(int), 0, w - 2); y0 = np.clip(np.floor(y).astype(int), 0, h - 2); fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    return I[y0, x0] * (1 - fx) * (1 - fy) + I[y0, x0 + 1] * fx * (1 - fy) + I[y0 + 1, x0] * (1 - fx) * fy + I[y0 + 1, x0 + 1] * fx * fy
R = {}
try:
    old = load(os.path.join(DM, 'DO328JET_Exterior.gltf')); new = load(os.path.join(SP, 'model', 'DO328JET_Exterior.gltf'))
    maps = {k: (img(os.path.join(DT, 'DO328_ENG_%s.PNG' % k)), img(os.path.join(SP, 'texture', 'DO328_ENG_%s.PNG' % k))) for k in ('ALBD', 'COMP')}
    BW = np.array([[4, 1, 1], [1, 4, 1], [1, 1, 4]], np.float64) / 6.0
    for mesh in ('ENG_Fan_L', 'ENG_Fan_R'):
        Po, No, Uo, To = old[mesh]; Pn, Nn, Un, Tn = new[mesh]
        def tkey(P, T):
            q = np.round(P * 1e4).astype(np.int64)[T]                       # (nt, 3, 3)
            o = np.lexsort((q[:, :, 2], q[:, :, 1], q[:, :, 0]), axis=1) if False else None
            return [tuple(sorted(map(tuple, t))) for t in q]
        ko = {}
        for i, k in enumerate(tkey(Po, To)): ko.setdefault(k, i)
        kn = tkey(Pn, Tn); io = np.array([ko.get(k, -1) for k in kn]); ok = io >= 0
        rep = {'tris_new': len(Tn), 'matched': int(ok.sum())}
        # corner order may differ: order each matched triangle's corners by position so the barycentric points coincide
        def corners(P, U, T):
            q = np.round(P * 1e4).astype(np.int64)[T]; key = q[:, :, 0] * 10**12 + q[:, :, 1] * 10**6 + q[:, :, 2]
            o = np.argsort(key, axis=1); return np.take_along_axis(U[T], o[:, :, None], 1)
        Cn = corners(Pn, Un, Tn[ok]); Co = corners(Po, Uo, To[io[ok]])
        for k, (Io, In) in maps.items():
            ds = []
            for b in BW:
                un = (Cn * b[None, :, None]).sum(1); uo = (Co * b[None, :, None]).sum(1)
                ds.append(np.abs(sample(In, un) - sample(Io, uo)))
            d = np.concatenate(ds)
            chans = ['R', 'G', 'B']
            rep[k] = {c: {'mean': round(float(d[:, i].mean()), 2), 'p95': round(float(np.percentile(d[:, i], 95)), 1), 'p99': round(float(np.percentile(d[:, i], 99)), 1),
                          'gt10': round(float((d[:, i] > 10).mean() * 100), 2)} for i, c in enumerate(chans)}
        R[mesh] = rep
    R['ok'] = True
except Exception:
    import traceback; R['ok'] = False; R['err'] = traceback.format_exc()[-2000:]
json.dump(R, open(OUT, 'w'), indent=1)
print('V170_TEXCHECK_DONE', R.get('ok'))
