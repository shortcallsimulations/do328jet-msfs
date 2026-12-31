# DO328JET - flight-recorder scan for the LOC-capture pitch jolt (v0.84 squawk work, 2026-10-19).
# Every engagement of the sim's approach hold (apbits gains APR with the AP on): the sim modes and our FMA codes just before,
# the elevator-trim step in the first sample, and trim / load factor over the next 4 s.
#   python3 ftrec_apr_events.py <ftrec_*.json> [...]
# A jolt = trim step >= 4 % in one sample or nz outside 0.92..1.08 within 4 s.
import json, sys

BITS = [('HDG', 1), ('NAV', 2), ('APR', 4), ('GSarm', 8), ('GS', 16), ('FLC', 32), ('VS', 64), ('ALTlk', 128), ('ALTarm', 256), ('AP', 512), ('FD', 1024)]


def names(b):
    return '+'.join(k for k, v in BITS if b & v)


def scan(path):
    j = json.load(open(path))
    if not isinstance(j, dict) or 'rows' not in j:
        print(path, ': segment format, skipped'); return
    ix = {c: i for i, c in enumerate(j['cols'])}
    if 'apbits' not in ix or 'trim' not in ix or 'nz_x100' not in ix:
        print(path, ': no apbits / trim / nz columns, skipped'); return
    R = j['rows']
    print(path)
    for i in range(1, len(R)):
        a, b = R[i - 1][ix['apbits']], R[i][ix['apbits']]
        if not (b & 4) or (a & 4) or not (b & 512):
            continue
        t = R[i][0]
        win = [r for r in R if t <= r[0] <= t + 4]
        tr0 = R[i - 1][ix['trim']]
        step = R[i][ix['trim']] - tr0
        nz = [r[ix['nz_x100']] / 100 for r in win]
        jolt = abs(step) >= 4 or min(nz) < 0.92 or max(nz) > 1.08
        g = lambda c: R[i - 1][ix[c]] if c in ix else '-'
        print('  t %7.1f  %5d ft  V/S %5d  sim %-28s -> %-34s  FMA lat %s vert %s  trim %s step %+d [%d..%d]  nz %.2f..%.2f  %s'
              % (t, R[i][ix['palt']], g('vs'), names(a), names(b), g('fma_lat'), g('fma_vert'), tr0, step,
                 min(r[ix['trim']] for r in win), max(r[ix['trim']] for r in win), min(nz), max(nz), 'JOLT' if jolt else 'smooth'))


for p in sys.argv[1:]:
    scan(p)
