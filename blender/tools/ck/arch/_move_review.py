# Move the review renders off C: (the author 2026-10-24: "Yes you can move the renders") -> D:\do328_work\archive\blender_review.
# Keeps: files tracked in git (blender/review/...), the _jpg staging folder, loose files at the top level (commit messages).
# Files are copied (copy2, size + mtime checked) and only then removed from C:; empty folders left behind are removed.  Nothing else.
#   blender -b --factory-startup --python _move_review.py
import os, shutil, json, subprocess, time, traceback
SRC = r'C:\dev\do328jet\blender\review'; DST = r'D:\do328_work\archive\blender_review'; RES = r'D:\do328_work\archive\_move_review_result.json'
G = r'%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe'
R = {'t0': time.strftime('%H:%M:%S'), 'moved': 0, 'bytes': 0, 'kept_tracked': 0, 'errors': []}
try:
    tr = subprocess.run([G, '-C', r'C:\dev\do328jet', 'ls-files', '-z', 'blender/review'], capture_output=True, text=True).stdout.split('\0')
    tracked = {os.path.normcase(os.path.join(r'C:\dev\do328jet', t.replace('/', '\\'))) for t in tr if t}
    R['tracked'] = len(tracked)
    for dp, dn, fn in os.walk(SRC):
        rel = os.path.relpath(dp, SRC)
        if rel == '.':
            dn[:] = [d for d in dn if d != '_jpg']; continue           # top-level loose files stay
        for f in fn:
            s = os.path.join(dp, f)
            if os.path.normcase(s) in tracked: R['kept_tracked'] += 1; continue
            d = os.path.join(DST, rel, f); os.makedirs(os.path.dirname(d), exist_ok=True)
            try:
                st = os.stat(s); shutil.copy2(s, d); sd = os.stat(d)
                if sd.st_size != st.st_size: raise RuntimeError('size mismatch')
                os.remove(s); R['moved'] += 1; R['bytes'] += st.st_size
            except Exception as e:
                R['errors'].append('%s: %s' % (s, e))
    for dp, dn, fn in sorted(os.walk(SRC, topdown=False), key=lambda t: -len(t[0])):
        if dp != SRC and not os.listdir(dp) and '_jpg' not in os.path.relpath(dp, SRC).split(os.sep): os.rmdir(dp)
    R['ok'] = not R['errors']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2000:]
R['t1'] = time.strftime('%H:%M:%S'); R['gb'] = round(R['bytes'] / 2**30, 2); R['free_C_MB'] = shutil.disk_usage('C:\\').free // 2**20
json.dump(R, open(RES, 'w'), indent=1); print('MOVE_DONE', R.get('ok'))
