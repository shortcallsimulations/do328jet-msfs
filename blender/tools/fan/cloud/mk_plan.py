# per-loop UV_TEX for ENG_Fan_L / _R (identical topology) from the pack plan -> fan_plan_r1.npz for _fan_uv_apply.py
import sys, numpy as np, hashlib, json
Z = np.load(sys.argv[1]); P = np.load(sys.argv[2]); OUT = sys.argv[3]
nl = len(Z['L_lv']); uv = np.full((nl, 2), np.nan)
for n in P['names']:
    n = str(n); uv[P['L_' + n]] = P['UVS_' + n]
uv[P['copy_src']] = uv[P['copy_dst']]
assert not np.isnan(uv).any()
h = lambda a: hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()
np.savez(OUT, uv=uv.astype(np.float32), lv_md5=h(Z['L_lv']), ls_md5=h(Z['L_ls']), lt_md5=h(Z['L_lt']), nl=nl, old_uv_L=Z['L_uv'], old_uv_R=Z['R_uv'])
print(OUT, nl, uv.min(0), uv.max(0), h(Z['L_lv']))
