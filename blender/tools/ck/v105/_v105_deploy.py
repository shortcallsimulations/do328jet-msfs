# DO328JET v1.05 deploy - r17 flat ceiling (roof pads option B; the author 10-23: "Let's go option b", then on pm_audit/10_r17_flat_ceiling
#   "Deploy looks perfect"): padded CKPT_CeilPad_L/R removed (the lining is the flush ceiling), dark round trim tubes CKPT_OH_SideTrim_L/R
#   along both overhead-console sides, reading lights re-seated 26.5 mm up on the lining (bulge lining-coloured).
#   Main f2389cf5.  Export blender\_export_v105 (check tools\ck\v105\_v105_check.py).  Interior LODs rebuilt (cloud msfs/lod).
#   Copies Interior .gltf / .bin + the 8 LOD files, moves the reading-light lightdefs 18 / 19 in systems.cfg and updates cfg/positions.py
#   to the same values (pos() of p (4.002, +-0.586, 3.311), rot -79,0,-+82).
# BASE md5 guards (= deployed v1.04).  DRY = True (default): verify only.  Backups -> blender\_deploy_v105_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v105"; LODS = r"C:\dev\do328jet\_stage\v105_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v105_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v105\_v105_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (source dir, new md5, deployed md5 now = v1.04)
    'DO328JET_Interior.gltf': (EXP, 'a4bc7ce6f241e63f3b3955974d7ca86a', '529d37bee29f22fca469e97b25a8fe4e'),
    'DO328JET_Interior.bin': (EXP, '1b396a91138eab28b8115f8df1957dc8', '90d88c76c0c5e847401e4ac60ea7bea3'),
    'DO328JET_Interior_LOD01.gltf': (LODS, 'b2232fd3a3be73ea772b029caa1901b4', '402d39eb71cc7a99273997d5f2bb1900'),
    'DO328JET_Interior_LOD01.bin': (LODS, 'cdf742cba9318e9ef7410bf3b052a911', '8dd6a2ddaf9e37261f4181859e8f7d91'),
    'DO328JET_Interior_LOD02.gltf': (LODS, 'e8f07b2062dac43fb4d10015be2cad14', 'b3645c3bbd37a786b8faffc4030055d2'),
    'DO328JET_Interior_LOD02.bin': (LODS, '30ed1a6579518e78b5e896bf0dcbbd5a', '7faf587ee25c04c25d0b32fd3954985a'),
    'DO328JET_Interior_LOD03.gltf': (LODS, 'bad7a0b06bc849524976d02d49debc22', 'f27c48657a2b50345319f913b91da924'),
    'DO328JET_Interior_LOD03.bin': (LODS, 'a04c6cc90837c37ee0022872116560e5', '641faa870721409233c4d807fc638d6f'),
    'DO328JET_Interior_LOD04.gltf': (LODS, 'f840d3849733e1ea482419ee40cb1e81', '602973e5ef1d344484c4fda8f6ab413b'),
    'DO328JET_Interior_LOD04.bin': (LODS, '2ca4a246c46e280450367988375ca41e', 'd089a18d302fa70df61da3bf24cc4060'),}
SAME = {'DO328JET_Interior.xml': '681d8ba6916d24275123068d83eaed61', 'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3',
        'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'}
SYS = PKG + r"\systems.cfg"; SYS_BASE = 'b5f8f7dcf59175ab7df50dc46d1510c0'
SYS_REP = [(b'lightdef.18 = Type:4#Index:3#LocalPosition:19.308, -1.923, 2.572#LocalRotation:-78,0,-82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:7',
            b'lightdef.18 = Type:4#Index:3#LocalPosition:19.308, -1.923, 2.661#LocalRotation:-79,0,-82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:7'),
           (b'lightdef.19 = Type:4#Index:3#LocalPosition:19.308, 1.923, 2.572#LocalRotation:-78,0,82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:8',
            b'lightdef.19 = Type:4#Index:3#LocalPosition:19.308, 1.923, 2.661#LocalRotation:-79,0,82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:8')]
POS = r"C:\dev\do328jet\cfg\positions.py"; POS_BASE = '36c8028df2f6bd7c0baa87108d1a95e8'
POS_REP = [(b"    {'type': 4, 'index': 3, 'p': (4.002, 0.586, 3.284), 'rot': '-78,0,-82', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 7},   # reading LH 2LR (v1.03 r15: ribbed spot under the outboard ceiling bulge aft of the A-post top, aimed at the lap; was 4.193 / 0.398 / 3.479, -76,0,11)",
            b"    {'type': 4, 'index': 3, 'p': (4.002, 0.586, 3.311), 'rot': '-79,0,-82', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 7},   # reading LH 2LR (v1.05 r17: re-seated 26.5 mm up on the flush ceiling lining, same plan spot / aim; v1.03 3.284, -78,0,-82; was 4.193 / 0.398 / 3.479, -76,0,11)"),
           (b"    {'type': 4, 'index': 3, 'p': (4.002, -0.586, 3.284), 'rot': '-78,0,82', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 8}, # reading RH 3LR (v1.03 r15, mirror)",
            b"    {'type': 4, 'index': 3, 'p': (4.002, -0.586, 3.311), 'rot': '-79,0,82', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 8}, # reading RH 3LR (v1.05 r17, mirror)")]
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}; bad = []
for n, (sd, mn, mb) in F.items():
    s, d = os.path.join(sd, n), os.path.join(MD, n); hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R[n] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('new ' + n)
    if hd != mb: bad.append('base ' + n)
for n, m in SAME.items():
    if md5f(os.path.join(MD, n)) != m: bad.append('changed since the build: ' + n)
for n in ('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin'):
    if md5f(os.path.join(EXP, n)) != SAME[n]: bad.append('export exterior differs from the deployed one: ' + n)
# systems.cfg lightdefs 18 / 19 (CRLF) + cfg/positions.py (LF)
sysb = open(SYS, 'rb').read()
if md5f(SYS) != SYS_BASE: bad.append('systems.cfg changed since v1.04')
for o, nw in SYS_REP:
    if sysb.count(o + b'\r\n') != 1: bad.append('systems.cfg line not found once: ' + o[:12].decode())
sys_new = sysb
for o, nw in SYS_REP: sys_new = sys_new.replace(o + b'\r\n', nw + b'\r\n')
R['systems_cfg'] = {'crlf_before': sysb.count(b'\r\n'), 'crlf_after': sys_new.count(b'\r\n'), 'lf_only_after': sys_new.count(b'\n') - sys_new.count(b'\r\n')}
posb = open(POS, 'rb').read()
if md5f(POS) != POS_BASE: bad.append('cfg/positions.py changed since v1.03')
for o, nw in POS_REP:
    if posb.count(o + b'\n') != 1: bad.append('positions.py line not found once: ' + o[40:80].decode())
pos_new = posb
for o, nw in POS_REP: pos_new = pos_new.replace(o + b'\n', nw + b'\n')
R['positions_py'] = {'crlf_after': pos_new.count(b'\r\n')}
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; have = set(os.listdir(TD))
miss = sorted(u for u in uris if u not in have)
if miss: bad.append('glTF references textures not in the package: ' + ', '.join(miss[:8]))
xml = open(os.path.join(MD, 'DO328JET_Interior.xml'), encoding='utf-8').read()
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xml)) | set(re.findall(r'Node="([^"]+)"', xml)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xml))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn_ = sorted(i for i in ids if i not in nodes); ma = sorted(a for a in ans if a not in anims)
if mn_: bad.append('xml nodes missing: ' + ', '.join(mn_[:10]))
if ma: bad.append('xml anims missing: ' + ', '.join(ma[:10]))
ilt = sorted(n for n in nodes if n.startswith('ILT_')); nolit = [n for n in ilt if n not in ids]
if nolit: bad.append('ILT nodes without an XML component: ' + ', '.join(nolit))
lods = re.findall(r'<LOD minSize="([^"]+)" ModelFile="([^"]+)"', xml); R['xml_lods'] = lods
for k in range(1, 5):
    if ('DO328JET_Interior_LOD%02d.gltf' % k) not in [f for _, f in lods]: bad.append('xml <LODS> lacks LOD%02d' % k)
for k in range(1, 5):
    gl = json.load(open(os.path.join(LODS, 'DO328JET_Interior_LOD%02d.gltf' % k), encoding='utf-8'))
    if gl['buffers'][0]['uri'] != 'DO328JET_Interior_LOD%02d.bin' % k: bad.append('LOD%02d buffer uri %s' % (k, gl['buffers'][0]['uri']))
    an = {a['name'] for a in gl.get('animations', [])}
    if an - anims: bad.append('LOD%02d clips not in LOD00: %s' % (k, sorted(an - anims)[:5]))
    em = [m['name'] for m in gl['materials'] if any(x > 0 for x in m.get('emissiveFactor', [0, 0, 0]))]
    if em: bad.append('LOD%02d emissive materials %s' % (k, em[:5]))
    lu = {i.get('uri', '').split('/')[-1] for i in gl.get('images', [])}
    if lu - have: bad.append('LOD%02d textures not in the package %s' % (k, sorted(lu - have)[:5]))
    R['LOD%02d' % k] = {'nodes': len(gl['nodes']), 'materials': len(gl['materials']), 'clips': len(an), 'images': len(gl.get('images', []))}
R['xml_ids'] = [len(ids), len(ans)]; R['ilt_nodes'] = ilt; R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    shutil.copy2(SYS, os.path.join(BK, 'systems.cfg')); R['backup'].append(('systems.cfg', md5f(os.path.join(BK, 'systems.cfg'))[:8]))
    shutil.copy2(POS, os.path.join(BK, 'positions.py')); R['backup'].append(('positions.py', md5f(os.path.join(BK, 'positions.py'))[:8]))
    for n, (sd, mn, mb) in F.items(): shutil.copy2(os.path.join(sd, n), os.path.join(MD, n))
    with open(SYS, 'wb') as f: f.write(sys_new)
    with open(POS, 'wb') as f: f.write(pos_new)
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][1] for n in F}
    sb = open(SYS, 'rb').read(); R['post']['systems_cfg'] = all(sb.count(nw + b'\r\n') == 1 for _, nw in SYS_REP); R['systems_md5_after'] = md5f(SYS)
    pb = open(POS, 'rb').read(); R['post']['positions_py'] = all(pb.count(nw + b'\n') == 1 for _, nw in POS_REP); R['positions_md5_after'] = md5f(POS)
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
