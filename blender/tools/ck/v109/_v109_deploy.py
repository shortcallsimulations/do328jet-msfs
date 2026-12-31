# DO328JET v1.09 deploy - WINGS / TAIL / NACELLES paint (the author on pm_audit/19_wtn_paint: "Deploy and continue").
#   Main 189ba7b9 (UV_TEX from v1.08), unchanged.  Export blender\_export_v109 with the repo exporter = tools/ck/v109/msfs_export_v109.py
#   (check tools\ck\v109\_v109_check.py -> _v109_check_result.json).
#   Copies the Exterior .gltf / .bin, adds DO328_{WNG,TAIL,NAC}_{ALBD,COMP}.PNG (+ BitmapConfiguration .xml) to texture\.
#   Interior, Exterior XML, systems.cfg: md5-checked unchanged (not copied).
# BASE md5 guards (= deployed v1.08).  DRY = True (default): verify only.  Backups -> blender\_deploy_v109_backup.
#   run in the live Blender:  g = {'DRY': True, 'NEW_EXT': {...}}; exec(open(p, encoding='utf-8').read(), g); result = g['RESULT']
import os, shutil, hashlib, json, struct, re
DRY = globals().get('DRY', True)
EXP = r"C:\dev\do328jet\blender\_export_v109"; TEX = r"C:\dev\do328jet_tex\export\_final_wtn_r1"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"; MD = PKG + r"\model"; TD = PKG + r"\texture"
BK = r"C:\dev\do328jet\blender\_deploy_v109_backup"
CHK = r"C:\dev\do328jet\blender\tools\ck\v109\_v109_check_result.json"
OUT = r"C:\dev\do328jet\blender\tools\ck\v109\_v109_deploy_result%s.json" % ('_dry' if DRY else '')
NEW_EXT = globals().get('NEW_EXT') or {}          # {'DO328JET_Exterior.gltf': md5, '.bin': md5} from the check, passed in by the caller
F = {'DO328JET_Exterior.gltf': 'e56980c4dc3bca392a84c81cc443ea70', 'DO328JET_Exterior.bin': '7aea51b72bcad442259551e7488005c6'}   # deployed v1.08
SAME = {'DO328JET_Interior.gltf': '76bb8083836a5b4823c430afbbb032fb', 'DO328JET_Interior.bin': 'da09b09564512955a891c23eeecf3e4b'}
EXT_XML = '657d33ae55f126b206e24493d5c04680'
TEXF = {n: TEX + '\\' + n for n in ('DO328_WNG_ALBD.PNG', 'DO328_WNG_COMP.PNG', 'DO328_TAIL_ALBD.PNG', 'DO328_TAIL_COMP.PNG',
                                    'DO328_NAC_ALBD.PNG', 'DO328_NAC_COMP.PNG')}
PXMD5 = TEX + r"\pxmd5_device.json"   # RGB pixel md5 on the device (= cloud pxmd5_final_r1.json)
PX_CLOUD = {'DO328_WNG_ALBD.PNG': '241f845ce7fb3fcffba7ffb0a162575b', 'DO328_WNG_COMP.PNG': 'dfdb8ce44a26b863bc6e42e2ca4c87b7',
            'DO328_TAIL_ALBD.PNG': '2033c505918b14411ba450ed96bb0bbe', 'DO328_TAIL_COMP.PNG': 'c662df07276657e9be30a297c055fef4',
            'DO328_NAC_ALBD.PNG': '1192c73fd6739c3ad31fefaa475b4a29', 'DO328_NAC_COMP.PNG': 'afbb420ebb712e0703f7b007c88d3b5c'}
XA = b'<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_DECAL0</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n'
XC = b'<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_METAL_ROUGH_AO</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n'
XMLS = {n + '.xml': (XA if '_ALBD' in n else XC) for n in TEXF}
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
chk = json.load(open(CHK))
if not chk.get('ok'): bad.append('check not ok')
for n in F:
    if chk.get('ext_md5', {}).get({'.gltf': 'gltf', '.bin': 'bin'}[os.path.splitext(n)[1]]) != NEW_EXT.get(n): bad.append('check ran on a different export: ' + n)
# same-format XMLs as the existing AVX set (LF)
if open(TD + r"\DO328_AVX_ALBD.PNG.xml", 'rb').read() != XA: bad.append('ALBD xml differs from the AVX one')
if open(TD + r"\DO328_AVX_COMP.PNG.xml", 'rb').read() != XC: bad.append('COMP xml differs from the AVX one')
for n, m in F.items():
    hd = md5f(os.path.join(MD, n)); hs = md5f(os.path.join(EXP, n))
    R[n] = {'deployed': hd[:8], 'new': hs[:8]}
    if hd != m: bad.append('base ' + n)
    if NEW_EXT.get(n) != hs: bad.append('export differs from the checked one: ' + n)
for n, m in SAME.items():
    if md5f(os.path.join(MD, n)) != m: bad.append('deployed changed since v1.08: ' + n)
    if md5f(os.path.join(EXP, n)) != m: bad.append('export interior differs from the deployed one: ' + n)
if md5f(MD + r"\DO328JET_Exterior.xml") != EXT_XML: bad.append('Exterior.xml changed since v1.08')
px = json.load(open(PXMD5)); R['tex'] = {}
for n, src in TEXF.items():
    if os.path.exists(os.path.join(TD, n)) or os.path.exists(os.path.join(TD, n + '.xml')): bad.append('already in the package: ' + n)
    hd = ihdr(src); R['tex'][n] = {'bytes': os.path.getsize(src), 'ihdr': hd, 'md5': md5f(src), 'px': px.get(n, '')[:8]}
    if not hd or hd[0] != 4096 or hd[1] != 4096: bad.append('size %s %s' % (n, hd))
    if hd and (hd[2] != 8 or hd[3] not in (2, 6)): bad.append('format %s %s' % (n, hd))
    if px.get(n) != PX_CLOUD[n]: bad.append('pixel md5 differs from the reviewed map: ' + n)
g = json.load(open(os.path.join(EXP, 'DO328JET_Exterior.gltf'), encoding='utf-8'))
uris = sorted({i.get('uri', '') for i in g.get('images', [])}); R['images'] = uris
have = set(os.listdir(TD)) | set(TEXF)
miss = [u for u in uris if u.split('/')[-1] not in have or not u.startswith('../texture/')]
if miss: bad.append('glTF images not in the package: ' + ', '.join(miss))
if set(TEXF) - {u.split('/')[-1] for u in uris}: bad.append('new textures not referenced by the glTF')
# exterior XML: node / anim names it uses must still exist; no reference to a material that is gone
xs = open(MD + r"\DO328JET_Exterior.xml", 'rb').read().decode('utf-8', 'replace')
ids = set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', xs)) | set(re.findall(r'Node="([^"]+)"', xs)); ans = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', xs))
nodes = {n['name'] for n in g['nodes']}; anims = {a['name'] for a in g.get('animations', [])}
mn_ = sorted(i for i in ids if i not in nodes and not i.startswith('#')); ma = sorted(a for a in ans if a not in anims and not a.startswith('#'))
if mn_: bad.append('exterior xml nodes missing: ' + ', '.join(mn_[:10]))
if ma: bad.append('exterior xml anims missing: ' + ', '.join(ma[:10]))
go = json.load(open(os.path.join(MD, 'DO328JET_Exterior.gltf'), encoding='utf-8'))
gone = sorted({m['name'] for m in go['materials']} - {m['name'] for m in g['materials']}); R['mats_gone'] = gone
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
    for n, src in TEXF.items(): shutil.copy2(src, os.path.join(TD, n))
    for n, b in XMLS.items():
        with open(os.path.join(TD, n), 'wb') as f: f.write(b)
    R['post'] = {n: md5f(os.path.join(MD, n)) == NEW_EXT[n] for n in F}
    for n in TEXF: R['post'][n] = md5f(os.path.join(TD, n)) == R['tex'][n]['md5']
    for n, b in XMLS.items(): R['post'][n] = open(os.path.join(TD, n), 'rb').read() == b
    R['ok'] = all(R['post'].values())
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
