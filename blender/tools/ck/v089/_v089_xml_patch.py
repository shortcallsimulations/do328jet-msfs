# v0.89 Interior XML = deployed v0.88 XML + standby OFF flag clip + ILT components reconciled with the v0.89 export (RES['ilt']).
import re, json, sys, hashlib
SRC, ILTJ, GLJ, OUT = sys.argv[1:5]
raw = open(SRC, 'rb').read(); x = raw.decode('utf-8')
assert x.count('\r\n') == x.count('\n'), 'mixed line endings'
x = x.replace('\r\n', '\n')
assert hashlib.md5(raw).hexdigest() == 'd1bd9bc6fc24889e67c07eaed9c3517a', 'source XML is not the deployed v0.88 file'
ilt = json.load(open(ILTJ))
gl = json.load(open(GLJ))['DO328JET_Interior.gltf']
def _emis(nd, code, cid=None):
    return ['\t\t<Component ID="%s" Node="%s">' % (cid or nd+'_ILT', nd), '\t\t\t<Material>', '\t\t\t\t<EmissiveFactor>', '\t\t\t\t\t<Parameter>',
            '\t\t\t\t\t\t<Code>%s</Code>' % code, '\t\t\t\t\t</Parameter>', '\t\t\t\t\t<OverrideBaseEmissive>FALSE</OverrideBaseEmissive>',
            '\t\t\t\t</EmissiveFactor>', '\t\t\t</Material>', '\t\t</Component>']
def _anim(nd, clip, code, lag=None):
    r = ['\t\t<Component ID="%s_Anim">' % nd, '\t\t\t<UseTemplate Name="ASOBO_GT_Anim_Code">', '\t\t\t\t<ANIM_NAME>%s</ANIM_NAME>' % clip,
         '\t\t\t\t<ANIM_CODE>%s</ANIM_CODE>' % code, '\t\t\t\t<ANIM_LENGTH>100</ANIM_LENGTH>']
    if lag: r.append('\t\t\t\t<ANIM_LAG>%d</ANIM_LAG>' % lag)
    return r+['\t\t\t</UseTemplate>', '\t\t</Component>']
log = {}
# 1. standby: header comment + OFF flag clip after the standby knobs
old_h = '<!-- ===== standby instruments (build_mainpanel.py v2.2 nodes CKPT_StbyADI_KNOB / CKPT_StbyAlt_KNOB) ===== -->'
new_h = ('<!-- ===== standby instruments (build_mainpanel.py v2.2 nodes CKPT_StbyADI_KNOB / CKPT_StbyAlt_KNOB; v0.89 stby3: '
         'AI-330K OFF flag CKPT_StbyADI_Flag, clip stby_adi_flag 0 behind the mask .. 100 in view, swing timed in Stby.js) ===== -->')
assert x.count(old_h) == 1; x = x.replace(old_h, new_h)
anchor = '\t\t<!-- ===== pedestal covers (build_pedestal.py v3 nodes CKPT_PED_COVER_L / _R) ===== -->'
assert x.count(anchor) == 1
flag = '\n'.join(_anim('CKPT_StbyADI_Flag', 'stby_adi_flag', '(L:DO328_STBY_ADI_FLAG, number)')) + '\n'
x = x.replace(anchor, flag + anchor)
# 2. ILT components
pat = re.compile(r'\t\t<Component ID="([^"]+)_ILT" Node="([^"]+)">\n.*?\t\t</Component>\n', re.S)
comps = [(m.group(2), m.start(), m.end()) for m in pat.finditer(x)]
have = {n for n, _, _ in comps}
stale = sorted(have - set(ilt)); add = sorted(set(ilt) - have)
for n in stale:
    m = re.search(r'\t\t<Component ID="%s_ILT" Node="%s">\n.*?\t\t</Component>\n' % (re.escape(n), re.escape(n)), x, re.S)
    x = x[:m.start()] + x[m.end():]
for n in add:
    comps = [(m.group(2), m.start(), m.end()) for m in pat.finditer(x)]
    after = [c for c in comps if c[0] < n]
    pos = (after[-1][2] if after else comps[0][1])
    x = x[:pos] + '\n'.join(_emis(n, '(L:DO328_ILT_%s, number)' % ilt[n])) + '\n' + x[pos:]
log['ilt_removed'] = stale; log['ilt_added'] = {n: ilt[n] for n in add}
comps = [(m.group(2)) for m in pat.finditer(x)]
log['ilt_count'] = len(comps); log['ilt_sorted'] = comps == sorted(comps)
codes = dict(re.findall(r'<Component ID="([^"]+)_ILT" Node="[^"]+">\s*<Material>\s*<EmissiveFactor>\s*<Parameter>\s*<Code>\(L:DO328_ILT_(\w+), number\)', x))
log['ilt_match'] = (set(codes) == set(ilt)) and all(codes[n] == ilt[n] for n in ilt)
# 3. sanity: every node / clip the XML names exists in the v0.89 gltf
nodes = set(gl['nodes']); anims = set(gl['anims'])
refs = set(re.findall(r'Node="([^"]+)"', x)) | set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', x))
clips = set(re.findall(r'<ANIM_NAME>([^<]+)</ANIM_NAME>', x))
log['missing_nodes'] = sorted(r for r in refs if r not in nodes and '#' not in r and '(' not in r)
log['missing_clips'] = sorted(c for c in clips if c not in anims and '#' not in c)
log['clips_unused'] = len(anims - clips)
x8 = raw.decode('utf-8')
log['v088_missing_nodes'] = sorted(r for r in set(re.findall(r'Node="([^"]+)"', x8)) | set(re.findall(r'<NODE_ID>([^<]+)</NODE_ID>', x8)) if r not in nodes and '#' not in r and '(' not in r)
ob = x.replace('\n', '\r\n').encode('utf-8'); open(OUT, 'wb').write(ob)
log['md5'] = hashlib.md5(ob).hexdigest(); log['bytes'] = len(ob)
print(json.dumps(log, indent=1))
