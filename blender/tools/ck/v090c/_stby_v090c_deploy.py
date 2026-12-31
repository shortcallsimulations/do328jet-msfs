# v0.90c Stby.js deploy (the author: 'standby attitude indicator still black with battery off'): ADI ball redrawn every update so the unpowered,
# motionless ball keeps the VCockpit texture painted.  Backup -> blender\_deploy_v090c_stby_backup; md5 checks.
import os, shutil, hashlib, json
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
SRC = r"C:\dev\do328jet\blender\tools\ck\v090c\Stby_v090c.js"
DST = r"C:\dev\msfs\DO328-Jet\PackageSources\html_ui\Pages\VCockpit\Instruments\DO328\Stby\Stby.js"
BK = r"C:\dev\do328jet\blender\_deploy_v090c_stby_backup"
assert md5(SRC).startswith('08ff7fc1'), md5(SRC)
assert md5(DST).startswith('8e8dff6c'), 'deployed Stby.js changed ' + md5(DST)
os.makedirs(BK, exist_ok=True); shutil.copy2(DST, os.path.join(BK, 'Stby.js')); shutil.copy2(SRC, DST)
RESULT = {'ok': md5(DST) == md5(SRC), 'deployed': md5(DST)[:8], 'backup': md5(os.path.join(BK, 'Stby.js'))[:8]}
json.dump(RESULT, open(r"C:\dev\do328jet\blender\tools\ck\v090c\_stby_v090c_deploy_result.json", 'w'))
