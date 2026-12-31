# v1.71 candidate: ENG maps = shipped v1.70 (tex_r1c) everywhere except the new fan islands (+3 px), which come from the Painter r7 re-bake
# + paint_gbe.py r2 (same pipeline as the shipped gbe final_r2; reproduced byte-exact from paint_r6b before use).
import numpy as np, json, sys
from PIL import Image
from scipy import ndimage
cov = np.load('/home/claude/do328/fan/tex_r1c/cov_new.npy')
m = cov | (ndimage.distance_transform_edt(~cov) <= 3.0)
rep = {'texels_fan_plus3': int(m.sum())}
for k in ('ALBD', 'COMP'):
    a = np.asarray(Image.open('/home/claude/do328/fan/tex_r1c/DO328_ENG_%s.PNG' % k)).copy(); b = np.asarray(Image.open('final_r7/DO328_ENG_%s.PNG' % k))
    out = a.copy(); out[m] = b[m]
    Image.fromarray(out, 'RGB').save('merged/DO328_ENG_%s.PNG' % k, compress_level=6)
    d = np.abs(out.astype(int) - a.astype(int)).max(-1)
    rep[k] = {'changed_texels': int((d > 0).sum()), 'outside_fan_changed': int((d[~m] > 0).sum()), 'fan_mean_diff_vs_r1c': round(float(d[cov].mean()), 2),
              'fan_p95_vs_r1c': float(np.percentile(d[cov], 95))}
    for c, nm in enumerate('RGB'):
        rep[k]['fan_mean_%s_r1c' % nm] = round(float(a[cov][:, c].mean()), 1); rep[k]['fan_mean_%s_r7' % nm] = round(float(out[cov][:, c].mean()), 1)
print(json.dumps(rep, indent=1)); json.dump(rep, open('merged/merge_report.json', 'w'), indent=1)
