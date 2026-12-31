# cabin look-alike scene: interior as scene113 (lit-state nodes out), exterior WITHOUT skinned meshes (wing-flex parts: gltf_io does not
# skin, so their bind-space vertices land round the glTF origin = inside the cabin at STA ~9.9).  -> /tmp/claude-0/cab/scene
import sys, os, json, shutil
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
from dump_scene import mat_info, dump
SRC = '/tmp/claude-0/lod/scene113'; OUT = '/tmp/claude-0/cab/scene'; EXP = '/mnt/user-data/uploads/do328jet/_xfer/exp113'
for f in ('int_pos.f32', 'int_mat.u16'):
    if not os.path.exists(os.path.join(OUT, f)): os.symlink(os.path.join(SRC, f), os.path.join(OUT, f))
sc = json.load(open(os.path.join(SRC, 'scene.json')))
ge = Gltf(os.path.join(EXP, 'DO328JET_Exterior.gltf')); me = mat_info(ge)
skin = {i for i, n in enumerate(ge.j['nodes']) if 'skin' in n}
print('skinned exterior nodes', len(skin), [ge.j['nodes'][i]['name'] for i in sorted(skin)][:12])
re_, ne_ = dump(ge, me, 'ext', OUT, skin)
sc['ext_runs'] = re_; sc['ext_tris'] = ne_; sc['ext_mats'] = me
json.dump(sc, open(os.path.join(OUT, 'scene.json'), 'w')); print('ext tris', ne_)
# interior skinned nodes?
gi = Gltf(os.path.join(EXP, 'DO328JET_Interior.gltf')); print('skinned interior nodes', sum('skin' in n for n in gi.j['nodes']))
