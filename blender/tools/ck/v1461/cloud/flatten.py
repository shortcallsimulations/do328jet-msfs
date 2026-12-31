# flatten.py <mould V/F npz> <out npz>: snap the frame's sloped face (FRAME_R slant plane) flat - vertices within the face region that sit
# up to DIN behind / DOUT in front of the plane, with normals within ~70 deg of the plane normal, are projected onto it.
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq143', '/home/claude/do328/sq147', '/home/claude/do328/sq148']
import mould7
mould7.P7.update(FRAME_R=True)
Z = np.load(sys.argv[1]); V = Z['V'].astype(np.float64); F = Z['F'].astype(np.int64); DIN, DOUT = float(sys.argv[3]) if len(sys.argv) > 3 else 0.005, 0.0015
ax = np.abs(V[:, 0]); s = mould7.slant_r(V)                                      # + = aft / below the face
# plane normal at each vertex (pointing out of the face: aft-down) from the same construction
yaft = np.interp(ax, mould7.FACE_B['bl'], mould7.FACE_B['sta']) - 0.003; zA = 1.5342 + 0.3858 * yaft; zB = mould7._zbr(np.clip(ax, 0.30, 0.80))
ny, nz = zA - zB, -(yaft - 3.285); L = np.hypot(ny, nz); N = np.stack([np.zeros_like(ax), ny / L, nz / L], 1)
Nv = np.zeros_like(V)
for k in range(3): np.add.at(Nv, F[:, k], np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-30
zt = 1.5342 + 0.3858 * V[:, 1]                                                     # glareshield underside plane
AX1 = float(__import__('os').environ.get('FLAT_AX1', '0.70')); sel = (ax > 0.50) & (ax < AX1) & (s > -DIN) & (s < DOUT) & ((Nv * N).sum(1) > (float(sys.argv[4]) if len(sys.argv) > 4 else 0.3)) & (V[:, 2] < zt - 0.002) & (V[:, 1] > 3.29)
V2 = V.copy(); V2[sel] -= s[sel, None] * N[sel]
np.savez(sys.argv[2], V=V2.astype(np.float32), F=F.astype(np.int32))
print(json.dumps({'snapped': int(sel.sum()), 'max_move_mm': round(float(np.abs(s[sel]).max() * 1e3), 2) if sel.any() else 0}))
