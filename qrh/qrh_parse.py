#!/usr/bin/env python3
"""DO328JET QRH - parse the .qrh checklist sources (QRH_DSL.md) into qrh.json for the EFB, and validate them.

usage: python3 qrh_parse.py [files...]      (default: src/*.qrh)  -> writes qrh.json, prints problems, exit 1 on errors

Line encoding in qrh.json (compact arrays):
  ["s", num, challenge, response, who, ref]   step (num '' when un-numbered, response '' when none, who '' unless normal checklist)
  ["i", text, ref]                             instruction / timing line
  ["c", level, text]                           branch condition (level 1 = square bullet, 2 = nested)
  ["n", text, ref] note   ["k", text, ref] caution   ["w", text, ref] warning   ["e"] END   (c level 1..3: ? ?? ???)
  ["t", title, [header...], [[cell...], ...]]  table
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAS = set()
for l in open(os.path.join(HERE, 'cas_texts.txt'), encoding='utf-8'):
    if l.startswith('#') or '|' not in l: continue
    CAS.add(l.rsplit('|', 1)[1].strip())

KIND = {'normal': 'normal', 'emer': 'emergency'}
LINK = re.compile(r'\s*\[\[([^\]]+)\]\]\s*$')


def norm(s):
    s = s.replace('”', '"').replace('“', '"').replace('’', "'").replace('‘', "'")
    return re.sub(r'\s+', ' ', s).strip()


def parse(path, errs, warns):
    chap = None; proc = None; table = None
    for no, raw in enumerate(open(path, encoding='utf-8'), 1):
        s = raw.strip()
        where = f'{os.path.basename(path)}:{no}'
        if not s or s.startswith('//'):
            if s.startswith('// CAS?') or s.startswith('// TODO') or s.startswith('// FIGURE'): warns.append(f'{where}: {s}')
            continue
        if s.startswith('# CHAPTER'):
            m = re.match(r'# CHAPTER\s+([a-z0-9-]+)\s*\|\s*(.+)$', s)
            if not m: errs.append(f'{where}: bad chapter header'); continue
            chap = {'id': m.group(1), 'title': norm(m.group(2)), 'kind': KIND.get(m.group(1), 'abnormal'), 'procs': []}
            continue
        if chap is None: errs.append(f'{where}: text before # CHAPTER'); continue
        if s.startswith('## '):
            proc = {'id': '', 'title': norm(s[3:]), 'sub': '', 'cas': [], 'casAll': [], 'alert': '', 'page': '', 'lines': [], '_at': where}
            chap['procs'].append(proc); table = None
            continue
        if proc is None: errs.append(f'{where}: text before the first ## procedure'); continue
        if s.startswith('@'):
            m = re.match(r'@(\w+):\s*(.*)$', s)
            if not m: errs.append(f'{where}: bad attribute'); continue
            k, v = m.group(1), m.group(2).strip()
            if k == 'id':
                if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', v): errs.append(f'{where}: bad id {v!r}')
                proc['id'] = v
            elif k in ('cas', 'casall'):   # cas: any of these messages; casall: only when ALL are active (double failures)
                for c in [norm(x) for x in v.split(';') if x.strip()]:
                    if c not in CAS: errs.append(f'{where}: CAS {c!r} not in cas_texts.txt')
                    else: proc['cas' if k == 'cas' else 'casAll'].append(c)
            elif k == 'alert':
                if v not in ('W', 'C', 'S'): errs.append(f'{where}: alert must be W/C/S')
                proc['alert'] = v
            elif k in ('sub', 'page'): proc[k] = norm(v)
            else: errs.append(f'{where}: unknown attribute @{k}')
            continue
        ref = ''
        m = LINK.search(s)
        if m: ref = norm(m.group(1)); s = s[:m.start()].rstrip()
        L = proc['lines']
        if s == 'END':
            L.append(['e']); table = None; continue
        if s.startswith('TABLE:'):
            table = ['t', norm(s[6:]), [], []]; L.append(table); continue
        if s.startswith('TH:') or s.startswith('T:'):
            if table is None: table = ['t', '', [], []]; L.append(table)
            cells = [norm(c) for c in s.split(':', 1)[1].split('|')]
            if s.startswith('TH:'): table[2] = cells
            else: table[3].append(cells)
            continue
        table = None
        for pre, code in (('NOTE:', 'n'), ('CAUTION:', 'k'), ('WARNING:', 'w')):
            if s.startswith(pre):
                L.append([code, norm(s[len(pre):]), ref]); break
        else:
            if s.startswith('?'):
                lv = len(s) - len(s.lstrip('?'))
                if lv > 3: errs.append(f'{where}: max 3 condition levels')
                L.append(['c', min(lv, 3), norm(s[lv:])])
            elif s.startswith('*'):
                L.append(['i', norm(s[1:]), ref])
            else:
                m = re.match(r'^(\d+[a-z]?)\.\s*(.*)$', s) or re.match(r'^(-)\s+(.*)$', s)
                if not m:
                    errs.append(f'{where}: unrecognised line {s[:60]!r}'); continue
                num = '' if m.group(1) == '-' else m.group(1)
                parts = [norm(p) for p in m.group(2).split('|')]
                if len(parts) > 3: errs.append(f'{where}: too many | fields')
                ch = parts[0]; rs = parts[1] if len(parts) > 1 else ''; who = parts[2] if len(parts) > 2 else ''
                if not ch: errs.append(f'{where}: empty challenge')
                if len(parts) > 1 and not rs: errs.append(f'{where}: empty response after |')
                if '. . .' in ch or '....' in ch: errs.append(f'{where}: dotted leader left in text')
                L.append(['s', num, ch, rs, who, ref])
    return chap


def main(files):
    errs, warns = [], []
    chaps = [c for c in (parse(f, errs, warns) for f in files) if c]
    ORDER = ['normal', 'emer', 'ecs', 'afcs', 'elec', 'fire', 'fctl', 'fuel', 'hyd', 'ice', 'ind', 'gear', 'nav', 'pneu', 'apu', 'doors', 'eng']
    chaps.sort(key=lambda c: ORDER.index(c['id']) if c['id'] in ORDER else 99)
    ids = {}; titles = {}
    for c in chaps:
        for p in c['procs']:
            if not p['id']: errs.append(f"{p['_at']}: procedure {p['title']!r} has no @id")
            elif p['id'] in ids: errs.append(f"{p['_at']}: duplicate id {p['id']} (also {ids[p['id']]})")
            elif not p['id'].startswith(c['id'] + '-'): errs.append(f"{p['_at']}: id {p['id']} should start with {c['id']}-")
            ids[p['id']] = p['_at']
            titles.setdefault(p['title'].lower(), p['id'])
            if not p['lines']: errs.append(f"{p['_at']}: procedure {p['title']!r} is empty")
    # resolve cross references by title (exact, then prefix)
    for c in chaps:
        for p in c['procs']:
            for ln in p['lines']:
                r = ln[5] if ln[0] == 's' else (ln[2] if ln[0] in ('i', 'n', 'k', 'w') else '')
                if not r: continue
                key = r.lower(); tid = titles.get(key) or (key if key in ids else None)
                if not tid:
                    cand = [v for k, v in titles.items() if k.startswith(key) or key.startswith(k)]
                    tid = cand[0] if len(cand) == 1 else None
                if not tid: warns.append(f"{p['_at']}: unresolved link [[{r}]]"); tid = ''
                if ln[0] == 's': ln[5] = tid
                else: ln[2] = tid
    cas_used = {}
    for c in chaps:
        for p in c['procs']:
            for m in p['cas'] + p['casAll']: cas_used.setdefault(m, []).append(p['id'])
            if not p['casAll']: del p['casAll']
            del p['_at']
    out = {'version': 1, 'chapters': chaps}
    txt = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(HERE, 'qrh.json'), 'w', encoding='utf-8').write(txt)
    # the EFB bundles the data as one JSON string (JSON.parse is quicker than a 200 kB object literal); ASCII-escaped for the sim
    for base in ('gauges', 'sys'):
        d = os.path.join(HERE, '..', base, 'ts', 'src', 'efb', 'qrh')
        if os.path.isdir(d) and len(files) > 1:
            open(os.path.join(d, 'qrhData.ts'), 'w', encoding='ascii').write(
                '// GENERATED by qrh/qrh_parse.py from qrh/src/*.qrh (328JET QRH) - do not edit by hand.\n'
                '/* eslint-disable */\nexport const QRH_JSON = ' + json.dumps(txt, ensure_ascii=True) + ';\n')
            print('wrote', os.path.normpath(os.path.join(d, 'qrhData.ts')))
            break
    n = sum(len(c['procs']) for c in chaps)
    for w in warns: print('WARN ', w)
    for e in errs: print('ERROR', e)
    print(f'{len(chaps)} chapters, {n} procedures, {len(cas_used)} CAS messages linked, {len(errs)} errors, {len(warns)} warnings')
    return 1 if errs else 0


if __name__ == '__main__':
    fs = sys.argv[1:] or sorted(glob.glob(os.path.join(HERE, 'src', '*.qrh')))
    sys.exit(main(fs))
