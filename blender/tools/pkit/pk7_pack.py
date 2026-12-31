# paint kit r7 (2026-11-18, model v1.92): the r6 PSDs (still exact for v1.92 - pkcheck2) + Guide r7 -> _stage\paintkit_r7 + DO328JET_PaintKit_r7.zip
import os, shutil, hashlib, json, zipfile, time
S6 = r"C:\dev\do328jet\_stage\paintkit_r6"; S7 = r"C:\dev\do328jet\_stage\paintkit_r7"; ZP = r"C:\dev\do328jet\_stage\DO328JET_PaintKit_r7.zip"
PSD = {'DO328JET_PaintKit_FUS.psd': '89ecf359', 'DO328JET_PaintKit_NAC.psd': 'c68ba4d2', 'DO328JET_PaintKit_TAIL.psd': '5386f01b', 'DO328JET_PaintKit_WNG.psd': 'b0b3c889'}
GUIDE = ('DO328JET_PaintKit_Guide_r7.pdf', '02d246fb')
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'problems': []}
for f, m in PSD.items():
    d = os.path.join(S7, f)
    if not os.path.exists(d) or md5f(d)[:8] != m: shutil.copy2(os.path.join(S6, f), d)
want = dict(PSD); want[GUIDE[0]] = GUIDE[1]
R['files'] = {f: md5f(os.path.join(S7, f))[:8] for f in sorted(os.listdir(S7)) if os.path.isfile(os.path.join(S7, f))}
for f, m in want.items():
    if R['files'].get(f) != m: R['problems'].append('md5 ' + f)
extra = set(R['files']) - set(want)
if extra: R['problems'].append('extra files %s' % sorted(extra))
if not R['problems']:
    tmp = ZP + '.part'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in [GUIDE[0]] + sorted(PSD):
            z.write(os.path.join(S7, f), 'DO328JET_PaintKit_r7/' + f)
    with zipfile.ZipFile(tmp) as z:
        R['zip_test'] = z.testzip(); R['zip_names'] = z.namelist()
        R['zip_inner_md5'] = {n.split('/')[-1]: hashlib.md5(z.read(n)).hexdigest()[:8] for n in z.namelist()}
    if R['zip_test'] is None and all(R['zip_inner_md5'].get(f) == m for f, m in want.items()):
        if os.path.exists(ZP): os.remove(ZP)
        os.replace(tmp, ZP); R['zip'] = [os.path.getsize(ZP), md5f(ZP)[:8]]
    else: R['problems'].append('zip check failed')
R['ok'] = not R['problems']; R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(os.path.join(r"C:\dev\do328jet\_stage", 'paintkit_r7_pack.json'), 'w'), indent=1)
