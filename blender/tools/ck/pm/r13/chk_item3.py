import json, numpy as np
exec(open('rtcheck.py').read())
names = ['CKPT_APost_L', 'CKPT_WFSideWinSeal_L', 'CKPT_WFSideWin_L', 'CKPT_WFAPost_L', 'GLASS_Cockpit', 'CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshield_L']
OV = json.load(open('item3_out.json'))
edge = {450: 115, 525: 150, 600: 185, 675: 221, 750: 256, 825: 292, 900: 328, 975: 363, 1050: 397, 1125: 433}
for tag, over in (('before', None), ('after', OV)):
    T, O = tris(names, over); row = []
    for y, xe in edge.items():
        o, d0 = CAM.ray(xe-300, y); o, d1 = CAM.ray(xe+50, y); nrm = np.cross(d0, d1); nrm /= np.linalg.norm(nrm)
        s = (T-o)@nrm; keep = (s.min(1) < 0.01) & (s.max(1) > -0.01); Tk, Ok = T[keep], O[keep]
        first = None
        for off in range(-40, 320, 8):
            k, P = cast(Tk, Ok, xe-off, y)
            nm = names[k] if k is not None else 'none'
            if nm not in ('CKPT_APost_L', 'CKPT_WFAPost_L'): first = off; break
        row.append('%d:%s' % (y, first))
    print(tag, ' '.join(row), flush=True)
