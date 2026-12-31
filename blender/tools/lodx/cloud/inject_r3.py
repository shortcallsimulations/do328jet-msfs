import sys, os, numpy as np
sys.path.insert(0, '/home/claude/do328/lodx')
from add_collision import add_to
from env_click_check import load_env
npz, src, lodd, outd = sys.argv[1:5]; os.makedirs(outd, exist_ok=True)
parts = load_env(npz); parts = {k: (V.astype(np.float32), F) for k, (V, F) in parts.items()}
order = ['FUS', 'WING_L', 'WING_R', 'HT', 'FIN', 'NAC_L', 'NAC_R']; parts = {k: parts[k] for k in order}
add_to(os.path.join(src, 'DO328JET_Exterior.gltf'), os.path.join(outd, 'DO328JET_Exterior.gltf'), parts)
for k in range(1, 7):
    f = 'DO328JET_Exterior_LOD%02d.gltf' % k; add_to(os.path.join(lodd, f), os.path.join(outd, f), parts)
print('ok')
