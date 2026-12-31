# DO328JET v1.06 deploy - r18 sun visors click + drag (the author 10-23: "Yes you can make the visors click and dragable", then on
#   pm_audit/11_r18_visors "Visor looks great deploy").  Main 56fcbb3c (r18 swap).  Export blender\_export_v106 (check
#   tools\ck\v106\_v106_check.py; byte-identical to the review export _export_r18test the LODs were built from).
#   Copies Interior .gltf / .bin + the 8 LOD files, writes the Interior XML = deployed XML + the visor behaviours (visor_components()
#   of cfg/make_cfg.py, inserted before </Behaviors>), patches the repo cfg/make_cfg.py (visor_components) and cfg/lod/make_lods.py
#   (KEEP_ANIM visors) as built.
# BASE md5 guards (= deployed v1.05).  DRY = True (default): verify only.  Backups -> blender\_deploy_v106_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v106"; LODS = r"C:\dev\do328jet\_stage\v106_lods"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v106_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v106\_v106_deploy_result%s.json" % ('_dry' if DRY else '')
F = {  # file: (source dir, new md5, deployed md5 now = v1.05)
    'DO328JET_Interior.gltf': (EXP, '76bb8083836a5b4823c430afbbb032fb', 'a4bc7ce6f241e63f3b3955974d7ca86a'),
    'DO328JET_Interior.bin': (EXP, 'da09b09564512955a891c23eeecf3e4b', '1b396a91138eab28b8115f8df1957dc8'),
    'DO328JET_Interior_LOD01.gltf': (LODS, '4628ccbfc9517c17f7126e13b2a17013', 'b2232fd3a3be73ea772b029caa1901b4'),
    'DO328JET_Interior_LOD01.bin': (LODS, '6aa57024904cb719259b13dcbe564a9c', 'cdf742cba9318e9ef7410bf3b052a911'),
    'DO328JET_Interior_LOD02.gltf': (LODS, 'cc45689f875069f1a979c19aabde0c49', 'e8f07b2062dac43fb4d10015be2cad14'),
    'DO328JET_Interior_LOD02.bin': (LODS, 'b1085873328ed20da69a6ad70f4fc525', '30ed1a6579518e78b5e896bf0dcbbd5a'),
    'DO328JET_Interior_LOD03.gltf': (LODS, '9959e08b457b7444d5422de4ed7aef66', 'bad7a0b06bc849524976d02d49debc22'),
    'DO328JET_Interior_LOD03.bin': (LODS, 'c88785d62abffd10c2bcb7636fcd70a4', 'a04c6cc90837c37ee0022872116560e5'),
    'DO328JET_Interior_LOD04.gltf': (LODS, '28ae5864f0f830ef9328558af9d77198', 'f840d3849733e1ea482419ee40cb1e81'),
    'DO328JET_Interior_LOD04.bin': (LODS, '343d20fa9a4a608271b20552d5669697', '2ca4a246c46e280450367988375ca41e'),}
SAME = {'DO328JET_Interior.xml': '681d8ba6916d24275123068d83eaed61', 'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3',
        'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'}
SYS = PKG + r"\systems.cfg"; SYS_MD5 = '315e647aff666d89cc9d9c20c10c2058'   # v1.05, unchanged
XML = MD + r"\DO328JET_Interior.xml"; XML_BASE = '681d8ba6916d24275123068d83eaed61'
XML_STAGE = r"C:\dev\do328jet\blender\tools\ck\v106\DO328JET_Interior.xml"
BLK = r"C:\dev\do328jet\blender\tools\ck\v106\visor_block.xml"; BLK_MD5 = '45d50939d8c6fe9b52ea8642c65c448a'
FN = r"C:\dev\do328jet\blender\tools\ck\v106\visor_fn.py"; FN_MD5 = '0383b361b648f84e8017518e19311646'
MCFG = r"C:\dev\do328jet\cfg\make_cfg.py"; MCFG_BASE = 'ed4dea7cd81ce39c56c34a901fbfefd4'
MLOD = r"C:\dev\do328jet\cfg\lod\make_lods.py"; MLOD_BASE = 'debd47ecf7849f100fe4330ac2fbe34c'; MLOD_NEW = 'cc7a9e4b88b857e2d8586e41dd183e59'
KEEP_OLD = b"KEEP_ANIM = [r'^CKPT_(Column|Yoke)_[LR]$', r'^CAB_Shade_[LR]\\d+$', r'^CAB_FCD_Door$', r'^CAB_BinDoor_', r'^CAB_LavDoor[AB]$']"
KEEP_NEW = (b"KEEP_ANIM = [r'^CKPT_(Column|Yoke)_[LR]$', r'^CAB_Shade_[LR]\\d+$', r'^CAB_FCD_Door$', r'^CAB_BinDoor_', r'^CAB_LavDoor[AB]$',\n"
            b"             r'^CKPT_Visor_[LR](_Mount|_Click)?$']   # v1.06: sun visors (clip visor_<s>, rest = stowed) animate in LOD01")
CALL_OLD = b"docdoor_components()+efb_components()\n"; CALL_NEW = b"docdoor_components()+efb_components()+visor_components()\n"
DEF_ANCHOR = b"\ndef units_components():"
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
if not md5f(SYS) == SYS_MD5: bad.append('systems.cfg changed since v1.05')
xb = open(XML, 'rb').read(); blk = open(BLK, 'rb').read(); fnb = open(FN, 'rb').read()
if md5f(XML) != XML_BASE: bad.append('Interior.xml changed since v1.05')
if hashlib.md5(blk).hexdigest() != BLK_MD5: bad.append('visor block changed')
if hashlib.md5(fnb).hexdigest() != FN_MD5: bad.append('visor_fn changed')
anchor = b'\t</Behaviors>\r\n'
if xb.count(anchor) != 1: bad.append('</Behaviors> not found once')
xml_new = xb.replace(anchor, blk + anchor)
R['xml'] = {'crlf_before': xb.count(b'\r\n'), 'crlf_after': xml_new.count(b'\r\n'), 'lf_only_after': xml_new.count(b'\n') - xml_new.count(b'\r\n'),
            'new_md5': hashlib.md5(xml_new).hexdigest()}
mc = open(MCFG, 'rb').read(); ml = open(MLOD, 'rb').read()
if md5f(MCFG) != MCFG_BASE: bad.append('make_cfg.py changed')
if md5f(MLOD) != MLOD_BASE: bad.append('make_lods.py changed')
if mc.count(CALL_OLD) != 1 or mc.count(DEF_ANCHOR) != 1: bad.append('make_cfg anchors not found once')
if ml.count(KEEP_OLD) != 1: bad.append('make_lods KEEP_ANIM not found once')
mc_new = mc.replace(CALL_OLD, CALL_NEW).replace(DEF_ANCHOR, b'\n' + fnb.rstrip(b'\n') + DEF_ANCHOR)
ml_new = ml.replace(KEEP_OLD, KEEP_NEW)
if hashlib.md5(ml_new).hexdigest() != MLOD_NEW: bad.append('make_lods patch differs from the cloud copy the LODs were built with')
R['make_cfg_new'] = hashlib.md5(mc_new).hexdigest(); R['make_cfg_crlf'] = mc_new.count(b'\r\n')
g = json.load(open(os.path.join(EXP, 'DO328JET_Interior.gltf'), encoding='utf-8'))
uris = {i.get('uri', '').split('/')[-1] for i in g.get('images', [])}; have = set(os.listdir(TD))
miss = sorted(u for u in uris if u not in have)
if miss: bad.append('glTF references textures not in the package: ' + ', '.join(miss[:8]))
xml = xml_new.decode('utf-8')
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
g1 = json.load(open(os.path.join(LODS, 'DO328JET_Interior_LOD01.gltf'), encoding='utf-8'))
if not {'visor_l', 'visor_r'} <= {a['name'] for a in g1.get('animations', [])}: bad.append('LOD01 lacks the visor clips')
for nd in ('CKPT_Visor_L_Click', 'CKPT_Visor_R_Click'):
    if nd not in ids: bad.append('xml lacks ' + nd)
R['xml_ids'] = [len(ids), len(ans)]; R['ilt_nodes'] = ilt; R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for p_ in (XML, MCFG, MLOD): shutil.copy2(p_, os.path.join(BK, os.path.basename(p_))); R['backup'].append((os.path.basename(p_), md5f(os.path.join(BK, os.path.basename(p_)))[:8]))
    with open(XML_STAGE, 'wb') as f: f.write(xml_new)
    for n, (sd, mn, mb) in F.items(): shutil.copy2(os.path.join(sd, n), os.path.join(MD, n))
    shutil.copy2(XML_STAGE, XML)
    with open(MCFG, 'wb') as f: f.write(mc_new)
    with open(MLOD, 'wb') as f: f.write(ml_new)
    R['post'] = {n: md5f(os.path.join(MD, n)) == F[n][1] for n in F}
    R['post']['xml'] = md5f(XML) == R['xml']['new_md5']; R['post']['make_cfg'] = md5f(MCFG) == R['make_cfg_new']; R['post']['make_lods'] = md5f(MLOD) == MLOD_NEW
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
