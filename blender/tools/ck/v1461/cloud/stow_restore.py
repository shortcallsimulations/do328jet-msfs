# v1.46.1 option B: put back the v1.46 stow walls (incl. the forward strip from the panel edge) - the blue airline cockpit photos
# (Hainan, missing-parts) show light side wall running from the panel edge back to the stow door; removing the strip opened a pocket.
#   stow_restore.py <in dump> <deployed v1.46 dump> <out>
import sys; sys.path[:0] = ['/home/claude/do328/sq142']
from dumpedit import Dump
D = Dump(sys.argv[1]); S = Dump(sys.argv[2])
for n in ('CKPT_StowWall_L', 'CKPT_StowWall_R'):
    T, mi = S.tris(n); D.set(n, T, mi, S.mats(n)); print(n, len(T))
D.save(sys.argv[3])
