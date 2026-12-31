# Coherent GT debugger helper (exec in Blender): ws_eval(page_id, expr) -> value ; pages() -> [(id,title)]
import socket, os, json, base64, struct, urllib.request
def pages():
    pl = json.loads(urllib.request.urlopen('http://127.0.0.1:19999/pagelist.json', timeout=5).read().decode('utf-8', 'replace'))
    return [(p.get('id'), p.get('title')) for p in pl]
def page_id(title_part):
    for i, t in pages():
        if title_part in (t or ''): return i
    return None
def ws_eval(page_id, expr, timeout=20):
    s = socket.create_connection(('127.0.0.1', 19999), timeout=timeout)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall(("GET /devtools/page/%s HTTP/1.1\r\nHost: 127.0.0.1:19999\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (page_id, key)).encode())
    buf = b''
    while b'\r\n\r\n' not in buf: buf += s.recv(4096)
    hdr, data = buf.split(b'\r\n\r\n', 1)
    msg = json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True}}).encode()
    mask = os.urandom(4); n = len(msg)
    h = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else (bytes([0x80 | 126]) + struct.pack('>H', n) if n < 65536 else bytes([0x80 | 127]) + struct.pack('>Q', n)))
    s.sendall(h + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(msg)))
    def need(k):
        nonlocal data
        while len(data) < k:
            c = s.recv(1 << 20)
            if not c: raise RuntimeError('closed')
            data += c
    payload = b''
    while True:
        need(2); b0, b1 = data[0], data[1]; ln = b1 & 0x7f; off = 2
        if ln == 126: need(4); ln = struct.unpack('>H', data[2:4])[0]; off = 4
        elif ln == 127: need(10); ln = struct.unpack('>Q', data[2:10])[0]; off = 10
        need(off+ln); frag = data[off:off+ln]; data = data[off+ln:]
        payload += frag
        if b0 & 0x80:
            try:
                j = json.loads(payload.decode('utf-8'))
                if j.get('id') == 1: break
            except Exception: pass
            payload = b''
    s.close()
    r = j.get('result', {})
    if 'exceptionDetails' in r or r.get('wasThrown'): return {'EXC': str(r)[:800]}
    return r.get('result', {}).get('value')
