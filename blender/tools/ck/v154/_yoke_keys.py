# DO328JET v1.54 yoke (2026-11-12, the author in cruise: "yoke very far forward in normal flight"; approved "Perfect" + "deploy everything"):
# the column's modelled pose is the PARKED photo pose (TMJ: down spring = full forward on the ground) and the clip had it at key 0 =
# neutral elevator.  New: photo pose = full forward stop, neutral 10 deg aft, full aft 20 deg aft = every yoke_pitch rotation key - 10 deg
# (glTF RX, - = top aft).  Patches the deployed Interior .bin + LOD01 .bin in place of the key data only (same size, .gltf JSON unchanged);
# writes the new .bin files to _stage\v154yk.  Main .blend: set anim_keys [-20, -10, 0] on CKPT_Column_L/R at the next model build.
#   g = {}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import json, os, struct, math, hashlib, shutil
MD = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model"
ST = r"C:\dev\do328jet\_stage\v154yk"
BASE = {'DO328JET_Interior': ('1677862c', '443d5a48'), 'DO328JET_Interior_LOD01': ('bedd2535', 'de37d205')}
SHIFT = -10.0
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'files': {}}; os.makedirs(ST, exist_ok=True)
for stem, (bg, bb) in BASE.items():
    gp = os.path.join(MD, stem + '.gltf'); g = json.load(open(gp, encoding='utf-8'))
    bp = os.path.join(MD, g['buffers'][0]['uri'])
    if md5f(gp)[:8] != bg or md5f(bp)[:8] != bb: raise RuntimeError('base md5 mismatch for ' + stem)
    buf = bytearray(open(bp, 'rb').read())
    accs = sorted({a['samplers'][c['sampler']]['output'] for a in g['animations'] if a.get('name') in ('yoke_pitch_l', 'yoke_pitch_r')
                   for c in a['channels'] if c['target']['path'] == 'rotation'})
    info = []
    for ai in accs:
        a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
        assert a['type'] == 'VEC4' and a['componentType'] == 5126 and not bv.get('byteStride') and 'min' not in a
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = a['count']
        old = []; new = []
        for k in range(n):
            x, y, z, w = struct.unpack_from('<4f', buf, off + 16 * k)
            assert abs(y) < 1e-5 and abs(z) < 1e-5, (stem, ai, k, y, z)
            th = 2 * math.degrees(math.atan2(x, w)); th2 = th + SHIFT
            q = (math.sin(math.radians(th2) / 2), 0.0, 0.0, math.cos(math.radians(th2) / 2))
            struct.pack_into('<4f', buf, off + 16 * k, *q); old.append(th); new.append(th2)
        info.append({'acc': ai, 'n': n, 'old_first_mid_last': [round(old[0], 3), round(old[n // 2], 3), round(old[-1], 3)],
                     'new_first_mid_last': [round(new[0], 3), round(new[n // 2], 3), round(new[-1], 3)]})
    out = os.path.join(ST, g['buffers'][0]['uri']); open(out, 'wb').write(buf)
    R['files'][stem] = {'bin': g['buffers'][0]['uri'], 'base': bb, 'new': md5f(out), 'size_same': os.path.getsize(out) == os.path.getsize(bp), 'acc': info}
RESULT = R
