# split the QRH text extract into pages: [(footer_section, page_label, start_line, end_line)]
import re, json, sys
L = open('/tmp/claude-0/qrh/qrh.txt', encoding='utf-8').read().split('\n')
pages = []; start = 0
for i, s in enumerate(L):
    m = re.match(r"^\s+Page\s+(\S+(?:\s*–\s*\S+)?)\s*$", s)
    if m:
        sec = L[i-1].strip() if i > 0 else ''
        sec = re.sub(r'^EFFECTIVITY\s*:\s*ALL\s+', '', sec)
        pages.append(dict(sec=sec, page=m.group(1), a=start, b=i+1))
        start = i + 2  # skip date line
for p in pages:
    # chapter header (3rd line of page) e.g. "Electric Abnormal Procedures"
    hdr = [x.strip() for x in L[p['a']:p['a']+4] if x.strip()]
    p['hdr'] = hdr[2] if len(hdr) > 2 else ''
json.dump(pages, open('pages.json', 'w'), indent=0)
for p in pages: print(p['a'], p['b'], p['sec'], p['page'], '|', p['hdr'])
