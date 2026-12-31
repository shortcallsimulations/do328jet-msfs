# DO328JET - pull the in-memory flight recorder (window.__ftRec in the SystemsHost page) through the Coherent GT debugger (127.0.0.1:19999).
# Run in Blender (or any Python): exec(open(TOOL).read(), g); g['pull'](out_path) -> dict.  Stdlib websocket client, read-only.
import json, socket, os, base64, struct, hashlib, urllib.request
def ws_eval(page_id, expr, timeout=180):
    s = socket.create_connection(('127.0.0.1', 19999), timeout=timeout)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall(('GET /devtools/page/%s HTTP/1.1\r\nHost: 127.0.0.1:19999\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
               'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (page_id, key)).encode())
    hdr = b''
    while b'\r\n\r\n' not in hdr: hdr += s.recv(1)
    if b' 101 ' not in hdr.split(b'\r\n')[0]: raise RuntimeError(hdr[:200])
    msg = json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True}}).encode()
    mask = os.urandom(4); L = len(msg)
    h = bytes([0x81]) + (bytes([0x80 | L]) if L < 126 else bytes([0x80 | 126]) + struct.pack('>H', L) if L < 65536 else bytes([0x80 | 127]) + struct.pack('>Q', L))
    s.sendall(h + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(msg)))
    def rx(n):
        b = bytearray()
        while len(b) < n:
            c = s.recv(min(1 << 20, n - len(b)))
            if not c: raise RuntimeError('closed')
            b += c
        return bytes(b)
    data = bytearray()
    while True:
        b0, b1 = rx(2); ln = b1 & 0x7f
        if ln == 126: ln = struct.unpack('>H', rx(2))[0]
        elif ln == 127: ln = struct.unpack('>Q', rx(8))[0]
        if b1 & 0x80: rx(4)
        payload = rx(ln); op = b0 & 0x0f
        if op in (0, 1, 2): data += payload
        if b0 & 0x80 and op in (0, 1, 2):
            try: j = json.loads(data.decode('utf-8'))
            except Exception: data = bytearray(); continue
            if j.get('id') == 1: s.close(); return j
            data = bytearray()
def page(name):
    pages = json.loads(urllib.request.urlopen('http://127.0.0.1:19999/pagelist.json', timeout=5).read().decode('utf-8', 'ignore'))
    return [p['id'] for p in pages if name in (p.get('title') or '')][0]
def pull(out, expr='JSON.stringify(window.__ftRec)', name='Do328SystemsHost'):
    j = ws_eval(page(name), expr)
    v = j['result']['result']['value']
    open(out, 'w', encoding='utf-8').write(v)
    d = json.loads(v)
    return {'out': out, 'rows': len(d['rows']), 'cols': len(d['cols']), 'bytes': len(v), 'md5': hashlib.md5(v.encode('utf-8')).hexdigest()}
