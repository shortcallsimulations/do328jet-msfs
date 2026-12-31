"""DO328JET v1.21 - exterior glTF post-export fix: fold the de-ice boot skin into the wing-flex skin.

Why: MSFS 2024's package builder (SDK fspackagetool / DevMode Build All, sim 1.9.22) never finishes the exterior glTF while it
contains the boots skin WFX_Skin_Boots (127 joints, meshes tboot_00 / wboot_00; v1.11).  Bisected 2026-10-25 on a copy of the
project (C:\\dev\\msfs\\DO328-Jet_bisect, one exterior variant per run): full exterior -> hangs (> 4 min, one core busy; DevMode
sat 53 min); all skins removed -> builds in < 2 min; boots skin removed -> builds; this fix -> builds, no RPT errors.
What it does: every boot joint is replaced by its nearest ancestor in WFX_Skin (25 joints: WFX_Root + the wing-flex bones), the
two boot meshes are re-pointed at WFX_Skin, duplicate influences merged and renormalised, WFX_Skin_Boots dropped.  At rest and
under wing flex the boots deform exactly as before (a boot joint only differs from its parent bone while inflating); only the
boot inflation (clips boot_1..5, which now move bare nodes) is lost - the author 2026-10-25: "If the boots take too much resources we
don't need them to be animated".  JOINTS_0 / WEIGHTS_0 are rewritten in place (same type and count), so the .bin keeps its layout.
Run after EVERY exterior export, before deploying it (Blender python or any python with numpy):
    python boot_skin_fix.py <in.gltf> <out.gltf>      (writes <out>.gltf and the .bin named by its buffer uri next to it)
"""
import json, os, sys
import numpy as np

BOOT_SKIN, TARGET_SKIN = 'WFX_Skin_Boots', 'WFX_Skin'


def fix(src_gltf, dst_gltf):
    g = json.load(open(src_gltf, encoding='utf-8'))
    sdir, ddir = os.path.dirname(os.path.abspath(src_gltf)), os.path.dirname(os.path.abspath(dst_gltf))
    uri = g['buffers'][0]['uri']
    buf = bytearray(open(os.path.join(sdir, uri), 'rb').read())
    skins = g.get('skins', [])
    names = [s.get('name') for s in skins]
    if BOOT_SKIN not in names:
        raise SystemExit('no %s skin - nothing to fix (already fixed?)' % BOOT_SKIN)
    bi, ti = names.index(BOOT_SKIN), names.index(TARGET_SKIN)
    sb, st = skins[bi], skins[ti]
    parent = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}
    pos = {nd: k for k, nd in enumerate(st['joints'])}

    def anc(nd):
        while nd is not None and nd not in pos:
            nd = parent.get(nd)
        return nd
    lut = np.full(256, 255, np.int32)
    for k, nd in enumerate(sb['joints']):
        a = anc(nd)
        if a is None:
            raise SystemExit('boot joint %s has no ancestor in %s' % (g['nodes'][nd].get('name'), TARGET_SKIN))
        lut[k] = pos[a]
    rep = {}
    for n in g['nodes']:
        if n.get('skin') != bi:
            continue
        for p in g['meshes'][n['mesh']]['primitives']:
            aj = g['accessors'][p['attributes']['JOINTS_0']]; aw = g['accessors'][p['attributes']['WEIGHTS_0']]
            assert aj['componentType'] == 5121 and aw['componentType'] == 5126 and aj['count'] == aw['count']
            bj, bw = g['bufferViews'][aj['bufferView']], g['bufferViews'][aw['bufferView']]
            assert bj.get('byteStride', 4) == 4 and bw.get('byteStride', 16) == 16
            oj = bj.get('byteOffset', 0) + aj.get('byteOffset', 0); ow = bw.get('byteOffset', 0) + aw.get('byteOffset', 0)
            cnt = aj['count']
            J = np.frombuffer(bytes(buf[oj:oj + cnt * 4]), np.uint8).reshape(cnt, 4).astype(np.int32)
            W = np.frombuffer(bytes(buf[ow:ow + cnt * 16]), np.float32).reshape(cnt, 4).astype(np.float64)
            NJ = lut[J]
            if np.any((NJ == 255) & (W > 0)):
                raise SystemExit('unmapped weighted joint in %s' % n.get('name'))
            oJ = np.zeros((cnt, 4), np.int32); oW = np.zeros((cnt, 4), np.float64)
            for v in range(cnt):
                acc = {}
                for c in range(4):
                    if W[v, c] > 0:
                        acc[int(NJ[v, c])] = acc.get(int(NJ[v, c]), 0.0) + W[v, c]
                items = sorted(acc.items(), key=lambda t: (-t[1], t[0]))[:4]
                tot = sum(w for _, w in items) or 1.0
                for c, (jj, ww) in enumerate(items):
                    oJ[v, c] = jj; oW[v, c] = ww / tot
            buf[oj:oj + cnt * 4] = oJ.astype(np.uint8).tobytes()
            buf[ow:ow + cnt * 16] = oW.astype(np.float32).tobytes()
            rep[n.get('name')] = {'verts': cnt, 'joints_used': sorted(set(oJ[oW > 0].tolist()))}
        n['skin'] = ti
    # drop the boot skin and renumber the remaining skin references
    del skins[bi]
    for n in g['nodes']:
        if 'skin' in n and n['skin'] > bi:
            n['skin'] -= 1
    os.makedirs(ddir, exist_ok=True)
    json.dump(g, open(dst_gltf, 'w', encoding='utf-8'), separators=(',', ':'))
    open(os.path.join(ddir, uri), 'wb').write(bytes(buf))
    return {'boot_meshes': rep, 'skins_left': [s.get('name') for s in skins]}


if __name__ == '__main__':
    print(json.dumps(fix(sys.argv[1], sys.argv[2]), indent=1))
