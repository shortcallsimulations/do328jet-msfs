# Minimal layered PSD writer (8-bit RGB, RLE / PackBits via ./packbits), no third-party PSD library (pip is blocked).
# layers: list of dicts {name, rgba (H x W x 4 uint8 numpy), opacity 0..255, blend 'norm'|'mul '|'scrn'|'over', hidden bool}
#   r2: optional 'off' = (top, left): rgba is a crop placed at that offset in the W x H document (saves memory for small layers)
# composite: H x W x 3 uint8 (what readers show without layer support)
import struct, subprocess, os, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PB = os.path.join(HERE, 'packbits')
def rle(plane):
    H, W = plane.shape
    with tempfile.TemporaryDirectory() as td:
        fi, fo, fc = (os.path.join(td, x) for x in ('i.raw', 'o.rle', 'o.cnt'))
        np.ascontiguousarray(plane, np.uint8).tofile(fi)
        subprocess.run([PB, fi, str(W), str(H), fo, fc], check=True)
        return open(fc, 'rb').read(), open(fo, 'rb').read()
def pstr(s, pad=4):
    b = s.encode('latin-1', 'replace')[:255]; out = bytes([len(b)]) + b
    while len(out) % pad: out += b'\0'
    return out
def luni(s):
    u = s.encode('utf-16-be'); d = struct.pack('>I', len(s)) + u
    if len(d) % 4: d += b'\0' * (4 - len(d) % 4)
    return b'8BIMluni' + struct.pack('>I', len(d)) + d
def write_psd(path, W, H, layers, composite):
    recs = b''; chans = b''
    for L in layers:
        a = L['rgba']; al = a[..., 3]; oy, ox = L.get('off', (0, 0))
        ys, xs = np.nonzero(al)
        if len(ys) == 0: t, l, b, r = 0, 0, 1, 1
        else: t, l, b, r = int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1
        if L.get('full'): t, l, b, r = 0, 0, H, W
        crop = a[t:b, l:r]; t, b, l, r = t + oy, b + oy, l + ox, r + ox
        cinfo = b''; cdata = b''
        for cid, ci in ((-1, 3), (0, 0), (1, 1), (2, 2)):
            cnt, dat = rle(crop[..., ci]); blob = struct.pack('>H', 1) + cnt + dat
            cinfo += struct.pack('>hI', cid, len(blob)); cdata += blob
        flags = 0x08 | (0x02 if L.get('hidden') else 0)            # bit 3: pixel data irrelevant to appearance = 0 -> set 'bit 4 valid'
        extra = struct.pack('>I', 0) + struct.pack('>I', 0) + pstr(L['name']) + luni(L['name'])
        recs += struct.pack('>iiiiH', t, l, b, r, 4) + cinfo + b'8BIM' + L.get('blend', 'norm').encode() + \
                struct.pack('>BBBB', int(L.get('opacity', 255)), 0, flags, 0) + struct.pack('>I', len(extra)) + extra
        chans += cdata
    li = struct.pack('>h', len(layers)) + recs + chans
    if len(li) % 2: li += b'\0'
    lmi = struct.pack('>I', len(li)) + li + struct.pack('>I', 0)
    # composite (RLE, all channels' row counts first)
    cnts = b''; dats = b''
    for c in range(3):
        cn, dt = rle(composite[..., c]); cnts += cn; dats += dt
    with open(path, 'wb') as f:
        f.write(b'8BPS' + struct.pack('>H', 1) + b'\0' * 6 + struct.pack('>HIIHH', 3, H, W, 8, 3))
        f.write(struct.pack('>I', 0))                                  # colour mode data
        f.write(struct.pack('>I', 0))                                  # image resources
        f.write(struct.pack('>I', len(lmi)) + lmi)
        f.write(struct.pack('>H', 1) + cnts + dats)
def flatten(layers, W, H, bg=(255, 255, 255), block=1024):
    res = np.zeros((H, W, 3), np.uint8)
    for y0 in range(0, H, block):
        y1 = min(H, y0 + block)
        out = np.empty((y1 - y0, W, 3), np.float32); out[:] = np.array(bg, np.float32) / 255
        for L in layers:
            if L.get('hidden'): continue
            oy, ox = L.get('off', (0, 0)); h, w = L['rgba'].shape[:2]
            ya, yb = max(y0, oy), min(y1, oy + h)
            if ya >= yb: continue
            a = L['rgba'][ya - oy:yb - oy].astype(np.float32) / 255; al = a[..., 3:4] * (L.get('opacity', 255) / 255.0); c = a[..., :3]
            o = out[ya - y0:yb - y0, ox:ox + w]
            bm = L.get('blend', 'norm')
            if bm == 'mul ': mix = o * c
            elif bm == 'scrn': mix = 1 - (1 - o) * (1 - c)
            else: mix = c
            out[ya - y0:yb - y0, ox:ox + w] = o * (1 - al) + mix * al
        res[y0:y1] = np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)
    return res
