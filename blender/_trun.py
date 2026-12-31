# run a script in a bpy timer (long jobs outside the 60 s call limit): exec() with P (script path), MD5 (expected md5 or None),
# OUT (json path), VAR (result global of the script), optional G (extra globals).  Writes {'running': True} first, then the result.
import bpy, hashlib, json, traceback
_md = hashlib.md5(open(P, 'rb').read()).hexdigest()
if MD5 and _md != MD5:
    result = {'stale': _md}
else:
    json.dump({'running': True}, open(OUT, 'w'))
    def _trun_job(P=P, OUT=OUT, VAR=VAR, G=dict(globals().get('G') or {})):
        try:
            g = {'__name__': '__trun__'}; g.update(G); exec(open(P, encoding='utf-8').read(), g); r = g.get(VAR)
        except Exception:
            r = {'error': traceback.format_exc()[-2500:]}
        json.dump(r, open(OUT, 'w'), default=str)
        return None
    bpy.app.timers.register(_trun_job, first_interval=0.2)
    result = {'queued': _md}
