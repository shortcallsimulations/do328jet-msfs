# DO328JET v1.07 deploy - FUSELAGE paint set (the author 10-23: "Finish the fuselage", then on pm_audit/17_fuselage_paint "Middle option
#   and deploy" = normal map 8K, colour + shading (COMP) 4K).  Main e7cf6c8c (exit-hatch window wall + panes).  Export blender\_export_v107
#   with the repo exporter = tools/ck/v107/msfs_export_v107.py (check tools\ck\v107\_v107_check_final.py).
#   Copies the Exterior .gltf / .bin, adds DO328_FUS_ALBD / _COMP / _NORM .PNG (+ BitmapConfiguration .xml) to texture\.
#   Interior, Interior / Exterior XML, systems.cfg: md5-checked unchanged (not copied).
# BASE md5 guards (= deployed v1.06).  DRY = True (default): verify only.  Backups -> blender\_deploy_v107_backup.
#   run in the live Blender:  g = {'DRY': True}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, struct
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v107"; TEX = r"C:\dev\do328jet_tex\export"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v107_backup"
OUT = r"C:\dev\do328jet\blender\tools\ck\v107\_v107_deploy_result%s.json" % ('_dry' if DRY else '')
NEW_EXT = globals().get('NEW_EXT') or {}          # {'DO328JET_Exterior.gltf': md5, '.bin': md5} from the check, passed in by the caller
F = {'DO328JET_Exterior.gltf': '9572456265f8f779f0645484fa9c12d3', 'DO328JET_Exterior.bin': '88e0e0b98cbbc8b2dd42ce69d733f20d'}   # deployed v1.06
SAME = {'DO328JET_Interior.gltf': '76bb8083836a5b4823c430afbbb032fb', 'DO328JET_Interior.bin': 'da09b09564512955a891c23eeecf3e4b'}
TEXF = {'DO328_FUS_ALBD.PNG': (TEX + r"\_final_fus_r1_4k\FUSELAGE_hw3_FUSELAGE_BaseColor.1001.png", 4096),
        'DO328_FUS_COMP.PNG': (TEX + r"\_final_fus_r1_4k\FUSELAGE_hw3_FUSELAGE_OcclusionRoughnessMetallic.1001.png", 4096),
        'DO328_FUS_NORM.PNG': (TEX + r"\_final_fus_r1_8k\FUSELAGE_hw3_FUSELAGE_Normal.1001.png", 8192)}
XMLS = {'DO328_FUS_ALBD.PNG.xml': b'<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_DECAL0</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n',
        'DO328_FUS_COMP.PNG.xml': b'<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_METAL_ROUGH_AO</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n',
        'DO328_FUS_NORM.PNG.xml': b'<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_NORMAL</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def ihdr(p):
    with open(p, 'rb') as f: b = f.read(33)
    if b[:8] != b'\x89PNG\r\n\x1a\n' or b[12:16] != b'IHDR': return None
    w, h, bd, ct = struct.unpack('>IIBB', b[16:26]); return [w, h, bd, ct]
R = {'dry': DRY}; bad = []
# same-format XMLs as the existing AVX set (LF)
if open(TD + r"\DO328_AVX_ALBD.PNG.xml", 'rb').read() != XMLS['DO328_FUS_ALBD.PNG.xml']: bad.append('ALBD xml differs from the AVX one')
if open(TD + r"\DO328_AVX_COMP.PNG.xml", 'rb').read() != XMLS['DO328_FUS_COMP.PNG.xml']: bad.append('COMP xml differs from the AVX one')
for n, m in F.items():
    hd = md5f(os.path.join(MD, n)); hs = md5f(os.path.join(EXP, n))
    R[n] = {'deployed': hd[:8], 'new': hs[:8]}
    if hd != m: bad.append('base ' + n)
    if NEW_EXT.get(n) != hs: bad.append('export differs from the checked one: ' + n)
for n, m in SAME.items():
    if md5f(os.path.join(MD, n)) != m: bad.append('deployed changed since v1.06: ' + n)
    if md5f(os.path.join(EXP, n)) != m: bad.append('export interior differs from the deployed one: ' + n)
R['tex'] = {}
for n, (src, sz) in TEXF.items():
    if os.path.exists(os.path.join(TD, n)) or os.path.exists(os.path.join(TD, n + '.xml')): bad.append('already in the package: ' + n)
    hd = ihdr(src); R['tex'][n] = {'src': os.path.basename(os.path.dirname(src)), 'bytes': os.path.getsize(src), 'ihdr': hd, 'md5': md5f(src)}
    if not hd or hd[0] != sz or hd[1] != sz: bad.append('size %s %s' % (n, hd))
    if hd and hd[3] not in (2, 6): bad.append('colour type %s %s' % (n, hd))
g = json.load(open(os.path.join(EXP, 'DO328JET_Exterior.gltf'), encoding='utf-8'))
uris = sorted({i.get('uri', '') for i in g.get('images', [])}); R['images'] = uris
have = set(os.listdir(TD)) | set(TEXF)
miss = [u for u in uris if u.split('/')[-1] not in have or not u.startswith('../texture/')]
if miss: bad.append('glTF images not in the package: ' + ', '.join(miss))
if set(TEXF) - {u.split('/')[-1] for u in uris}: bad.append('new textures not referenced by the glTF')
# exterior XML: node / anim names it uses must still exist; no reference to a material that is gone
xe = open(MD + r"\DO328JET_Exterior.xml", 'rb').read(); R['ext_xml_md5'] = hashlib.md5(xe).hexdigest()
import re
xs = xe.decode('utf-8', 'replace')
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn_ = sorted(i for i in ids if i not in nodes and not i.startswith('#')); ma = sorted(a for a in ans if a not in anims and not a.startswith('#'))
if mn_: bad.append('exterior xml nodes missing: ' + ', '.join(mn_[:10]))
if ma: bad.append('exterior xml anims missing: ' + ', '.join(ma[:10]))
go = json.load(open(os.path.join(MD, 'DO328JET_Exterior.gltf'), encoding='utf-8'))
gone = sorted({m['name'] for m in go['materials']} - {m['name'] for m in g['materials']}); R['mats_gone'] = len(gone)
ref = [m for m in gone if m in xs or m[3:].replace('_SS', '') in xs]
if ref: bad.append('exterior xml mentions removed materials: ' + ', '.join(ref[:10]))
def emis(gg): return sorted(m['name'] for m in gg['materials'] if any(v > 0 for v in m.get('emissiveFactor', [0, 0, 0])) or 'emissiveTexture' in m)
eo, en = emis(go), emis(g); R['emissive'] = [len(eo), len(en), sorted(set(eo) - set(en)), sorted(set(en) - set(eo))]
if set(eo) - set(en): bad.append('emissive materials lost: ' + ', '.join(sorted(set(eo) - set(en))[:10]))
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for n in F: shutil.copy2(os.path.join(MD, n), os.path.join(BK, n)); R['backup'].append((n, md5f(os.path.join(BK, n))[:8]))
    for n in F: shutil.copy2(os.path.join(EXP, n), os.path.join(MD, n))
    for n, (src, sz) in TEXF.items(): shutil.copy2(src, os.path.join(TD, n))
    for n, b in XMLS.items():
        with open(os.path.join(TD, n), 'wb') as f: f.write(b)
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW_EXT[n] for n in F}
    for n in TEXF: R['post'][n] = md5f(os.path.join(TD, n)) == R['tex'][n]['md5']
    for n, b in XMLS.items(): R['post'][n] = open(os.path.join(TD, n), 'rb').read() == b
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
