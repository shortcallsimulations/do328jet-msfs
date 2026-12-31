# setup_lin.py (exec in Blender's python): build-test project D:\do328_work\build\proj_lin = proj_bisect project files + the real aircraft
# folder (cfgs, textures, sound) + model folder: TEST_LIN (variants) as 'exterior', the deployed interior + LODs as 'interior'.
import os, shutil, subprocess, json, hashlib
B = r"D:\do328_work\build"; P = B + r"\proj_lin"; REAL = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet"
PY = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"; T = r"C:\dev\do328jet\blender\tools\ck\lin1"
if os.path.exists(P): shutil.rmtree(P)
os.makedirs(P)
shutil.copy2(B + r"\proj_bisect\DO328-Jet.xml", P + r"\DO328-Jet.xml")
shutil.copytree(B + r"\proj_bisect\PackageDefinitions", P + r"\PackageDefinitions")
A = P + r"\PackageSources\SimObjects\Airplanes\Dornier328Jet"
shutil.copytree(REAL, A, ignore=shutil.ignore_patterns('model'))
M = A + r"\model"; os.makedirs(M)
for f in os.listdir(REAL + r"\model"):
    if f.startswith('DO328JET_Interior'): shutil.copy2(os.path.join(REAL, 'model', f), os.path.join(M, f))
r = subprocess.run([PY, T + r"\mk_lintest.py", REAL + r"\model\DO328JET_Interior.gltf", M], capture_output=True, text=True, creationflags=0x08000000)
cfg = open(REAL + r"\model\model.cfg").read()
open(M + r"\model.cfg", 'w').write(cfg.split('[models]')[0] + '[models]\nexterior = TEST_LIN.xml\ninterior = DO328JET_Interior.xml\n')
RESULT = {'mk': (r.returncode, r.stdout[-1500:], r.stderr[-1500:]), 'model': sorted(os.listdir(M)), 'cfg': open(M + r"\model.cfg").read()[-200:]}
