# DO328JET v1.03 deploy - photo-match r15 (audit items 5-9, 12-14; the author 10-23 morning: "deploy everything except number 10",
#   "Black is good for ldg emg"): sun visors, reading lights moved under an outboard ceiling bulge, A-post cards / button / fitting, light
#   ceiling-pad seam, LDG EMG handle flush in a pocket (new clip), flap cap lower / grey, TOGA dark green, NWS HIGH bigger black lens.
#   Main f2c60a1e.  Export blender\_export_v103 (check tools\ck\v103\_v103_check.py).  Interior LODs rebuilt (cloud msfs/lod).
#   Copies Interior .gltf / .bin + the 8 LOD files, adds texture DO328_PM_CARDS_ALBD.PNG (+ .PNG.xml as DO328_RWP_UNLIT_ALBD.PNG.xml),
#   moves the reading-light lightdefs 18 / 19 in systems.cfg (same values as cfg/positions.py v1.03).
# BASE md5 guards (= deployed v1.02).  DRY = True (default): verify only.  Backups -> blender\_deploy_v103_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v103"; LODS = r"C:\dev\do328jet\_stage\v103_lods"; BTEX = r"C:\dev\do328jet\blender\tex"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v103_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v103\_v103_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (source dir, new md5, deployed md5 now)
    'DO328JET_Interior.gltf': (EXP, '93c36814f982c205e10addddc3a726c6', 'e0256ff1558b50a5f643888d96c3fc2f'),
    'DO328JET_Interior.bin': (EXP, '81f127a7070f1c7c6b0e3b7e81e4ac82', '05ec72300056de3d905c98258a775e68'),
    'DO328JET_Interior_LOD01.gltf': (LODS, 'dfc2e8709bd29ee5ef8e966cf596ae69', 'bbafdbac0e0e6f9fa2520e41a692631c'),
    'DO328JET_Interior_LOD01.bin': (LODS, '1f9b6f3a26599a056da596a6b827eba3', '993575973d6366ce637976f2545c1b25'),
    'DO328JET_Interior_LOD02.gltf': (LODS, 'c393ab5660777c6903966c785bef5f93', 'f5a2961aa2a274bf4203c1fcbe13a54d'),
    'DO328JET_Interior_LOD02.bin': (LODS, '62422e7a40f5416ce1b97237ff659180', 'b222e40ba56a4faa510750a0afc1fe4b'),
    'DO328JET_Interior_LOD03.gltf': (LODS, '0320470cf9a974f577341f6281703c18', 'b23978203b37e2132478002f6bf13c55'),
    'DO328JET_Interior_LOD03.bin': (LODS, '1a03f62905fd23195a616df1036d695d', '74c61550902e99a61115a75a5c92589b'),
    'DO328JET_Interior_LOD04.gltf': (LODS, '3a217dd77eaca560a8299e2eb5f76870', '4c1eadb35fd7a315bbc34945d781befb'),
    'DO328JET_Interior_LOD04.bin': (LODS, '364a9e6b809f721271fbbacc27640dc5', '733fb4fdaf5a6cdd6fae6c4c612565bd'),}
SAME = {'DO328JET_Interior.xml': '681d8ba6916d24275123068d83eaed61', 'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3',
        'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'}
TEXN = 'DO328_PM_CARDS_ALBD.PNG'; TEX_MD5 = '36cabc52cdd155fe5a3d3f83fc9d56a1'; XML_SRC = 'DO328_RWP_UNLIT_ALBD.PNG.xml'; XML_MD5 = 'a07e77538e59951da9031d2ac3d34b2c'
SYS = PKG + r"\systems.cfg"; SYS_BASE = '7d27c28ad3bc5fdbe3d3c42d6188c2da'
SYS_REP = [(b'lightdef.18 = Type:4#Index:3#LocalPosition:18.681, -1.306, 3.212#LocalRotation:-76,0,11#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:7',
            b'lightdef.18 = Type:4#Index:3#LocalPosition:19.308, -1.923, 2.572#LocalRotation:-78,0,-82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:7'),
           (b'lightdef.19 = Type:4#Index:3#LocalPosition:18.681, 1.306, 3.212#LocalRotation:-76,0,-11#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:8',
            b'lightdef.19 = Type:4#Index:3#LocalPosition:19.308, 1.923, 2.572#LocalRotation:-78,0,82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:8')]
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
# texture + xml (new files)
if md5f(os.path.join(BTEX, TEXN)) != TEX_MD5: bad.append('cards texture source changed')
if md5f(os.path.join(TD, XML_SRC)) != XML_MD5: bad.append('xml template changed')
for n in (TEXN, TEXN + '.xml'):
    if os.path.exists(os.path.join(TD, n)): bad.append('texture already in the package: ' + n)
# systems.cfg lightdefs 18 / 19
sysb = open(SYS, 'rb').read()
if md5f(SYS) != SYS_BASE: bad.append('systems.cfg changed since the build')
for o, nw in SYS_REP:
    if sysb.count(o + b'\r\n') != 1: bad.append('systems.cfg line not found once: ' + o[:12].decode())
sys_new = sysb
for o, nw in SYS_REP: sys_new = sys_new.replace(o + b'\r\n', nw + b'\r\n')
R['systems_cfg'] = {'crlf_before': sysb.count(b'\r\n'), 'crlf_after': sys_new.count(b'\r\n'), 'lf_only_after': sys_new.count(b'\n') - sys_new.count(b'\r\n')}
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; have = set(os.listdir(TD)) | {TEXN}
miss = sorted(u for u in uris if u not in have)
if miss: bad.append('glTF references textures not in the package: ' + ', '.join(miss[:8]))
R['cards_in_gltf'] = TEXN in uris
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
    shutil.copy2(os.path.join(BTEX, TEXN), os.path.join(TD, TEXN)); shutil.copy2(os.path.join(TD, XML_SRC), os.path.join(TD, TEXN + '.xml'))
    for n, (sd, mn, mb) in F.items(): shutil.copy2(os.path.join(sd, n), os.path.join(MD, n))
    with open(SYS, 'wb') as f: f.write(sys_new)
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][1] for n in F}
    R['post']['texture'] = md5f(os.path.join(TD, TEXN)) == TEX_MD5; R['post']['texture_xml'] = md5f(os.path.join(TD, TEXN + '.xml')) == XML_MD5
    sb = open(SYS, 'rb').read(); R['post']['systems_cfg'] = all(sb.count(nw + b'\r\n') == 1 for _, nw in SYS_REP); R['systems_md5_after'] = md5f(SYS)
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
