# DO328JET ext6 deploy (the author 2026-10-21: "Wiper and lights look good. Deploy." + R4 lights "Flush with the fuselage with no rim") - main .blend 25744424 = ext5 (texture-prep freeze/clean,
# small items, toe board) + ext6 (wiper v2, flush emergency lights, RH wing light moved).  Globals: DRY (default True).
#   model\   : Exterior / Interior .gltf + .bin from blender\_export_ext6 that differ from the deployed files
#   texture\ : DO328_WIPER_MASK.PNG (+ .xml if different) from blender\_export_ext6_tex (79 deg sweep)
#   systems.cfg : lightdef.12 (RH wing inspection light) LocalPosition 16.985, 3.970, 0.033 -> 16.427, 3.970, -0.066 (STA 4.71 -> 4.88,
#                 WL 2.51 -> 2.48; datum STA 9.887 / WL 2.500 as make_cfg)
# Refuses on any drift of the deployed base files; checks every NODE_ID / ANIM_NAME of the deployed model XMLs exists in the new glTFs.
# Backups -> blender\_deploy_ext6_backup.  Result -> blender\tools\ext5\_ext6_deploy_result.json
import os, shutil, hashlib, json, re
DRY = globals().get('DRY', True)
B = r"C:\dev\do328jet\blender"; PS = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
M = os.path.join(PS, 'model'); TX = os.path.join(PS, 'texture'); SYS = os.path.join(PS, 'systems.cfg')
EXP = os.path.join(B, globals().get('EXPORT', '_export_ext6')); EXT = os.path.join(B, '_export_ext6_tex'); BK = os.path.join(B, '_deploy_ext6_backup')
BASE = {os.path.join(M, 'DO328JET_Exterior.gltf'): 'ce95229d0f358a8294c596a9baf750a9', os.path.join(M, 'DO328JET_Exterior.bin'): '59c99d4d721ac40a914319ed0a6bd8f4',
        os.path.join(M, 'DO328JET_Interior.gltf'): '1057e662421506cdf52c57afb01c503b', os.path.join(M, 'DO328JET_Interior.bin'): 'f8b3af2d5a4dd188d9baad7f84bf47c4',
        os.path.join(TX, 'DO328_WIPER_MASK.PNG'): 'd08543fc74386d2c880c800e1dccf113', os.path.join(TX, 'DO328_WIPER_MASK.PNG.xml'): '43f50673a1483861d514abab0e44cab8',
        SYS: '39cfb4b6c5280494883228fc6b230398'}
OLD = b"lightdef.12 = Type:8#Index:1#LocalPosition:16.985, 3.970, 0.033#LocalRotation:6,0,-124#EffectFile:LIGHT_ASOBO_Wing"
NEW = b"lightdef.12 = Type:8#Index:1#LocalPosition:16.427, 3.970, -0.066#LocalRotation:6,0,-124#EffectFile:LIGHT_ASOBO_Wing"
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'dry': DRY}
drift = {p: md5(p)[:8] for p, m in BASE.items() if md5(p) != m}
R['base_drift'] = drift
if drift: raise RuntimeError('deployed files changed since the check: %s' % drift)
# node / clip references of the deployed XMLs in the new glTFs
chk = {}
for part in ('Exterior', 'Interior'):
    g = json.load(open(os.path.join(EXP, 'DO328JET_%s.gltf' % part), encoding='utf-8'))
    nodes = {n.get('name') for n in g.get('nodes', [])}; anims = {a.get('name') for a in g.get('animations', [])}
    x = open(os.path.join(M, 'DO328JET_%s.xml' % part), encoding='utf-8', errors='replace').read()
    nid = set(re.findall(r'<NODE_ID>\s*([^<\s]+)\s*</NODE_ID>', x)); an = set(re.findall(r'<ANIM_NAME>\s*([^<\s]+)\s*</ANIM_NAME>', x))
    chk[part] = {'nodes': len(nodes), 'anims': len(anims), 'xml_node_ids': len(nid), 'xml_anim_names': len(an),
                 'missing_nodes': sorted(nid - nodes)[:20], 'missing_anims': sorted(an - anims)[:20]}
R['xml_check'] = chk
if any(c['missing_nodes'] or c['missing_anims'] for c in chk.values()): raise RuntimeError('XML references missing in the new glTF: %s' % chk)
# what changes
todo = []
for n in ('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin', 'DO328JET_Interior.gltf', 'DO328JET_Interior.bin'):
    s, d = os.path.join(EXP, n), os.path.join(M, n)
    if md5(s) != md5(d): todo.append((s, d))
for n in ('DO328_WIPER_MASK.PNG', 'DO328_WIPER_MASK.PNG.xml'):
    s, d = os.path.join(EXT, n), os.path.join(TX, n)
    if md5(s) != md5(d): todo.append((s, d))
sysb = open(SYS, 'rb').read()
if sysb.count(OLD) != 1: raise RuntimeError('systems.cfg lightdef.12 line not found exactly once')
R['todo'] = [(os.path.basename(s), md5(s)[:8], md5(d)[:8]) for s, d in todo] + [('systems.cfg', 'patch lightdef.12', md5(SYS)[:8])]
if not DRY:
    if os.path.exists(BK): raise RuntimeError('backup folder exists: ' + BK)
    os.makedirs(BK); R['backup'] = []
    for s, d in todo + [(None, SYS)]:
        b = os.path.join(BK, os.path.basename(d)); shutil.copy2(d, b); R['backup'].append((os.path.basename(d), md5(b)[:8]))
    R['post'] = []
    for s, d in todo:
        shutil.copy2(s, d); R['post'].append((os.path.basename(d), md5(d), md5(d) == md5(s)))
    newsys = sysb.replace(OLD, NEW)
    with open(SYS, 'wb') as f: f.write(newsys)
    R['post'].append(('systems.cfg', md5(SYS), md5(SYS) == hashlib.md5(newsys).hexdigest()))
    R['ok'] = all(x[2] for x in R['post'])
json.dump(R, open(os.path.join(B, r"tools\ext5\_ext6_deploy_result.json"), 'w'), indent=1)
RESULT = R
