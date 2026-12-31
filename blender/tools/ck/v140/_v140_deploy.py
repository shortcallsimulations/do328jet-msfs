# DO328JET v1.40 deploy - ceiling r1 (crew hatch lining panel, dome light 12LJ), overhead side trim r2d, reading light r14 (lining reshaped
#   round the lamps and back to the wall, 2LA455453-style lamp), visor rail r2 (+ visor group moved onto it).  the author 2026-10-27: "Go ahead
#   and build".
#   - Main .blend fbc7c6a7 (v1.39) -> DO328JET_Exterior_v140_new.blend (tools\ck\v140\_v140_build.py; swap with _v112_swap.py after)
#   - Interior export D:\do328_work\export\_export_v140 (-> _stage\v140\exp140); LOD01-04 (cloud) -> _stage\v140\lod140
#   - systems.cfg: lightdef.18/19 (reading lights at the new lens, photo aim) + lightdef.22 (dome light at the new diffuser); exactly 3 lines.
#   - repo cfg\positions.py: same 3 lights (backup positions.py.pre_v140); positions.json not regenerated (as v0.95 / v1.35).
#   Needs Build All + FULL sim restart (systems.cfg).
# DRY = True (default): verify only.  Backups -> D:\do328_work\deploy_backups\_deploy_v140_backup.
import os, shutil, hashlib, json, subprocess
DRY = globals().get('DRY', True)
ST = r"C:\dev\do328jet\_stage\v140"; REPO = r"C:\dev\do328jet"
PKG = r"C:\dev\msfs\DO328-Jet\PackageSources"; AC = PKG + r"\SimObjects\Airplanes\Dornier328Jet"; MD = AC + r"\model"
INS = PKG + r"\html_ui\Pages\VCockpit\Instruments\DO328"
BK = r"D:\do328_work\deploy_backups\_deploy_v140_backup"
OUT = REPO + r"\blender\tools\ck\v140\_v140_deploy_result%s.json" % ('_dry' if DRY else '')
E = ST + r"\exp140"; L = ST + r"\lod140"
F = {
     MD + r'\DO328JET_Interior.gltf': (E + r'\DO328JET_Interior.gltf', '2506153ab23064da54e4e650c86c4cb5', 'ecf923c54e2c730eb656eaa445f274dd'),
     MD + r'\DO328JET_Interior.bin': (E + r'\DO328JET_Interior.bin', '18a974cd680a720a86f549c739afb450', '9a1636e401f4eb3e477cdbf9f9489fab'),
     MD + r'\DO328JET_Interior_LOD01.gltf': (L + r'\DO328JET_Interior_LOD01.gltf', 'ff91553bd6add1f9e3404d58d2aac993', '80ad80bb3afa98f2b59c31f22a8a518d'),
     MD + r'\DO328JET_Interior_LOD01.bin': (L + r'\DO328JET_Interior_LOD01.bin', 'abcccb5e6cf8d0d31ca434e185b313b1', '55df2b0b5904f43bda105602af05d1a4'),
     MD + r'\DO328JET_Interior_LOD02.gltf': (L + r'\DO328JET_Interior_LOD02.gltf', '4c5627ca1787ff4bf9e99a87a5e86edf', '3e57a51d1bffff1b2e5cef958f61afa0'),
     MD + r'\DO328JET_Interior_LOD02.bin': (L + r'\DO328JET_Interior_LOD02.bin', 'b169ec3eb54c8d9c90161fd680579c09', '8db9440bb07a952f6239f6ee627079e7'),
     MD + r'\DO328JET_Interior_LOD03.gltf': (L + r'\DO328JET_Interior_LOD03.gltf', 'a8e53d6059659f859e56c08314f3a0d1', '1679cb513774b30a4e989b65ef20bcf3'),
     MD + r'\DO328JET_Interior_LOD03.bin': (L + r'\DO328JET_Interior_LOD03.bin', '94a0c40f4d8e9752e4c5cbb83f3748b8', '3ca3119d7874502b3ac980316b77bc06'),
     MD + r'\DO328JET_Interior_LOD04.gltf': (L + r'\DO328JET_Interior_LOD04.gltf', '73b82cbb54e59e5420c42f746e185618', '67d93b5173b8fff522d081f5e5e24e32'),
     MD + r'\DO328JET_Interior_LOD04.bin': (L + r'\DO328JET_Interior_LOD04.bin', '2a5e59a3de912995786003fa2948c6f2', 'd514c215e525295aad7f35d1f51e47b9'),
     }
SYS = AC + r"\systems.cfg"; SYS_MD5 = 'e0a4ac1a9b1088bbbf6b2c68f95ceb56'
CFG = {'lightdef.18 = Type:4#Index:3#LocalPosition:19.308, -1.923, 2.661#LocalRotation:-79,0,-82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:7':
       'lightdef.18 = Type:4#Index:3#LocalPosition:18.769, -2.100, 2.699#LocalRotation:-53,0,-39#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:7',
       'lightdef.19 = Type:4#Index:3#LocalPosition:19.308, 1.923, 2.661#LocalRotation:-79,0,82#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:8':
       'lightdef.19 = Type:4#Index:3#LocalPosition:18.769, 2.100, 2.699#LocalRotation:-53,0,39#EffectFile:LIGHT_ASOBO_CockpitSpotNarrow#PotentiometerIndex:8',
       'lightdef.22 = Type:4#Index:5#LocalPosition:16.394, -0.000, 3.589#LocalRotation:-89,0,0#EffectFile:LIGHT_ASOBO_CabinBounce#PotentiometerIndex:11':
       'lightdef.22 = Type:4#Index:5#LocalPosition:18.887, -0.000, 3.294#LocalRotation:-89,0,0#EffectFile:LIGHT_ASOBO_CabinBounce#PotentiometerIndex:11'}
POS = REPO + r"\cfg\positions.py"
POSR = {"{'type': 4, 'index': 3, 'p': (4.002, 0.586, 3.311), 'rot': '-79,0,-82', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 7},   # reading LH 2LR (":
        "{'type': 4, 'index': 3, 'p': (4.1661, 0.6402, 3.3225), 'rot': '-53,0,-39', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 7},   # reading LH 2LR (v1.40 r14: 5 mm in front of the new lens on the photo aim, 2LA455453-style lamp; was 4.002 / 0.586 / 3.311, -79,0,-82; ",
        "{'type': 4, 'index': 3, 'p': (4.002, -0.586, 3.311), 'rot': '-79,0,82', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 8}, # reading RH 3LR (":
        "{'type': 4, 'index': 3, 'p': (4.1661, -0.6402, 3.3225), 'rot': '-53,0,39', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 8}, # reading RH 3LR (v1.40 r14 mirror; ",
        "{'type': 4, 'index': 5, 'p': (4.890, 0.0, 3.594), 'rot': '-89,0,0', 'fx': 'LIGHT_ASOBO_CabinBounce', 'pot': 11},     # dome 12LJ (":
        "{'type': 4, 'index': 5, 'p': (4.130, 0.0, 3.504), 'rot': '-89,0,0', 'fx': 'LIGHT_ASOBO_CabinBounce', 'pot': 11},     # dome 12LJ (v1.40 ceiling r1: frosted diffuser between the vent grilles at the overhead aft end; was 4.890 / 3.594; "}
SAME = {MD + r"\DO328JET_Exterior.gltf": '6bca1b39dc38d03d5ee2ffdbefb0b4bc', MD + r"\DO328JET_Exterior.bin": 'be7e08c1bedd57651b985afbc3d91f17',
        MD + r"\DO328JET_Exterior.xml": '5dacab2843273c2a37cfe24a98d8a5dd', MD + r"\DO328JET_Interior.xml": '8ff8a17836780746e13ce29439123fad',
        INS + r"\Fms\Fms.js": 'd44928c31e98889f8478ec2102697237', INS + r"\Systems\SystemsHost.js": 'abb8fd9dbc74ebeb0ba469be48876b4f'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY, 'files': {}}; bad = []
tl = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
if 'fspackagetool.exe' in tl: bad.append('a command-line package build is running')
if 'flightsimulator2024.exe' in tl: bad.append('the sim is running')
for d, (s, mn, mb) in F.items():
    hs = md5f(s) if os.path.exists(s) else None; hd = md5f(d) if os.path.exists(d) else None
    R['files'][os.path.basename(d)] = {'new': (hs or 'missing')[:8], 'deployed': (hd or 'missing')[:8]}
    if hs != mn: bad.append('source ' + os.path.basename(d))
    if hd != mb: bad.append('base ' + os.path.basename(d))
for p, m in SAME.items():
    if not os.path.exists(p) or md5f(p) != m: bad.append('changed since v1.39: ' + os.path.basename(p))
# systems.cfg: exactly the 3 lines
sys_raw = open(SYS, 'rb').read(); sys_txt = sys_raw.decode('utf-8')
if md5f(SYS) != SYS_MD5: bad.append('systems.cfg changed since v1.39')
lines = sys_txt.split('\n'); hit = 0
for i, l in enumerate(lines):
    k = l.rstrip('\r').strip()
    if k in CFG:
        lines[i] = l.replace(k, CFG[k]); hit += 1
if hit != 3: bad.append('systems.cfg: %d of 3 lightdef lines found' % hit)
new_sys = '\n'.join(lines).encode('utf-8')
R['systems_cfg'] = {'lines': hit, 'new_md5': hashlib.md5(new_sys).hexdigest()[:8], 'len': [len(sys_raw), len(new_sys)]}
pos_txt = open(POS, encoding='utf-8').read(); ph = sum(1 for k in POSR if k in pos_txt)
if ph != 3: bad.append('positions.py: %d of 3 entries found' % ph)
R['problems'] = bad
if not bad and not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for d, (s, mn, mb) in F.items():
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5f(b) == mb))
    shutil.copy2(SYS, os.path.join(BK, 'systems.cfg')); R['backup'].append(('systems.cfg', md5f(os.path.join(BK, 'systems.cfg')) == SYS_MD5))
    shutil.copy2(POS, POS + '.pre_v140')
    for d, (s, mn, mb) in F.items():
        shutil.copy2(s, d)
    open(SYS, 'wb').write(new_sys)
    for k, v in POSR.items(): pos_txt = pos_txt.replace(k, v)
    open(POS, 'w', encoding='utf-8').write(pos_txt)
    R['post'] = {os.path.basename(d): md5f(d) == mn for d, (s, mn, mb) in F.items()}
    R['post']['systems.cfg'] = md5f(SYS)[:8] == R['systems_cfg']['new_md5']
    R['ok'] = all(R['post'].values()) and all(x[1] for x in R['backup'])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, 'w'), indent=1)
RESULT = R
