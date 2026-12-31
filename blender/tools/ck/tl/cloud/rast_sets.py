import numpy as np, subprocess, sys, time
N = 4096
for k in ('FUS', 'TAIL', 'NAC', 'WNG'):
    d = np.load('set_%s.npz' % k)
    T = np.concatenate([d['UV'], d['P'], d['N']], -1).astype(np.float32)   # (m, 3, 8)
    T.tofile('/tmp/claude-0/tl_%s_tris.f32' % k); t0 = time.time()
    subprocess.run(['./rast', str(N), '/tmp/claude-0/tl_%s_tris.f32' % k, str(len(T)), '/tmp/claude-0/tl_%s' % k], check=True)
    tid = np.fromfile('/tmp/claude-0/tl_%s_tid.i32' % k, np.int32); cfl = np.fromfile('/tmp/claude-0/tl_%s_cfl.u8' % k, np.uint8)
    print(k, 'tris', len(T), 'covered %.1f %%' % (100 * (tid >= 0).mean()), 'conflict texels', int(cfl.sum()), '%.1f s' % (time.time() - t0))
