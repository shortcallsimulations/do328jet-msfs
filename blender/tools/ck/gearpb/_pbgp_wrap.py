# review wrapper: run several patch files in order with one ARGS dict (ARGS['files'] = [paths], the rest passed through)
import os
A0 = globals().get('ARGS', {}) or {}
RES = {}
for f in A0.get('files', []):
    g = {'__name__': '__pbgp__', 'ARGS': A0}
    exec(compile(open(f, encoding='utf-8').read(), f, 'exec'), g); RES[os.path.basename(f)] = g.get('RESULT')
RESULT = RES
