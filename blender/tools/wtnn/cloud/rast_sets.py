# Raster the WINGS / TAIL / NACELLES sets at 4K from the per-object dump (Blender UV_TEX, v up -> image row = (1 - v) * N, the same
# texel grid as the deployed maps / set_<K>.npz).  Out /tmp/claude-0/wtnn_<K>_{tid,pos,nrm}.
import numpy as np, subprocess, sys
N = 4096
d = np.load('/home/claude/do328/wtnn/wtn_objdump.npz'); P = d['P'].astype(np.float64); UV = d['UV']; SET = d['SET']
for si, K in enumerate(('WNG', 'TAIL', 'NAC')):
    m = np.nonzero(SET == si)[0]
    Q = P[m]; nrm = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    TT = np.zeros((len(m), 3, 8), np.float32); TT[:, :, 0] = UV[m][:, :, 0]; TT[:, :, 1] = 1.0 - UV[m][:, :, 1]; TT[:, :, 2:5] = Q; TT[:, :, 5:8] = nrm[:, None, :]
    pre = '/tmp/claude-0/wtnn_%s' % K; TT.tofile(pre + '_tris.f32'); np.save(pre + '_idx.npy', m)
    subprocess.run(['/home/claude/do328/liv5/rast', str(N), pre + '_tris.f32', str(len(TT)), pre], check=True)
    tid = np.fromfile(pre + '_tid.i32', np.int32).reshape(N, N)
    k = np.fromfile('/tmp/claude-0/kit_%s_tid.i32' % K, np.int32).reshape(N, N)
    a, b = tid >= 0, k >= 0
    print(K, 'tris', len(m), 'covered', int(a.sum()), 'kit covered', int(b.sum()), 'both', int((a & b).sum()), flush=True)
