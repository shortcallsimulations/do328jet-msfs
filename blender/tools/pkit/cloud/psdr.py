# Minimal layered-PSD READER for checking psdw.py output independently (8-bit RGB, RLE / raw channels).
#   records(path) -> list of layer dicts (name, bounds, channels, blend, opacity, flags);  layer_rgba(path, i) -> (H x W x 4 uint8, (top, left))
import struct, numpy as np
def _packbits(buf, n):
    out = bytearray(); i = 0
    while len(out) < n:
        c = buf[i]; i += 1
        if c < 128: out += buf[i:i + c + 1]; i += c + 1
        elif c > 128: out += bytes([buf[i]]) * (257 - c); i += 1
    return bytes(out[:n])
def _parse(path):
    f = open(path, 'rb'); d = f.read(); f.close()
    assert d[:4] == b'8BPS'; ver, = struct.unpack('>H', d[4:6]); nc, H, W, depth, mode = struct.unpack('>HIIHH', d[12:26]); p = 26
    l, = struct.unpack('>I', d[p:p + 4]); p += 4 + l                     # colour mode data
    l, = struct.unpack('>I', d[p:p + 4]); p += 4 + l                     # image resources
    lmi, = struct.unpack('>I', d[p:p + 4]); p += 4; li_len, = struct.unpack('>I', d[p:p + 4]); p += 4
    n, = struct.unpack('>h', d[p:p + 2]); p += 2; n = abs(n); recs = []
    for _ in range(n):
        t, l_, b, r, ch = struct.unpack('>iiiiH', d[p:p + 18]); p += 18
        chans = [struct.unpack('>hI', d[p + 6 * k:p + 6 * k + 6]) for k in range(ch)]; p += 6 * ch
        sig, key = d[p:p + 4], d[p + 4:p + 8]; op, clip, flags, _f = d[p + 8], d[p + 9], d[p + 10], d[p + 11]; p += 12
        el, = struct.unpack('>I', d[p:p + 4]); e0 = p + 4; p = e0 + el
        q = e0; ml, = struct.unpack('>I', d[q:q + 4]); q += 4 + ml; bl, = struct.unpack('>I', d[q:q + 4]); q += 4 + bl
        nl = d[q]; name = d[q + 1:q + 1 + nl].decode('latin-1')
        recs.append({'name': name, 'bounds': (t, l_, b, r), 'channels': chans, 'sig': sig, 'blend': key.decode(), 'opacity': op, 'flags': flags})
    for rec in recs:                                                       # channel data follows the records, in order
        rec['data'] = []
        for cid, ln in rec['channels']: rec['data'].append((cid, p, ln)); p += ln
    return d, (W, H, nc, depth, mode, ver), recs
def records(path):
    d, info, recs = _parse(path)
    return info, [{k: v for k, v in r.items() if k != 'data'} for r in recs]
def layer_rgba(path, i):
    d, info, recs = _parse(path); r = recs[i]; t, l, b, rr = r['bounds']; h, w = b - t, rr - l
    out = np.zeros((h, w, 4), np.uint8); idx = {-1: 3, 0: 0, 1: 1, 2: 2}
    for cid, p, ln in r['data']:
        comp, = struct.unpack('>H', d[p:p + 2]); q = p + 2
        if comp == 0: plane = np.frombuffer(d[q:q + h * w], np.uint8).reshape(h, w)
        elif comp == 1:
            cnt = np.frombuffer(d[q:q + 2 * h], '>u2').astype(int); q += 2 * h; rows = []
            for c in cnt: rows.append(np.frombuffer(_packbits(d[q:q + c], w), np.uint8)); q += c
            plane = np.stack(rows)
        else: raise ValueError('compression %d' % comp)
        out[..., idx[cid]] = plane
    return out, (t, l)
