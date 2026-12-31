import json, numpy as np, collections, sys
from scipy import ndimage
from PIL import Image
B = '/mnt/user-data/uploads/do328jet/_stage/ext3/audit_base/'; C = '/mnt/user-data/uploads/do328jet/_stage/ext3/%s/' % (sys.argv[1] if len(sys.argv) > 1 else 'audit_seals1'); O = '/home/claude/do328/ext3/aud/' + (sys.argv[1] if len(sys.argv) > 1 else 'audit_seals1') + '_'
def load(D):
    a = json.load(open(D + 'audit.json')); t = np.load(D + 'tris.npz'); return a, t['TO'], t['T']
aB, TOB, _ = load(B); aC, TOC, _ = load(C)
seal = aC['OBJ'].index('FUS_DoorSeals') if 'FUS_DoorSeals' in aC['OBJ'] else -1
print('seal obj', seal, aC['TOPO'].get('FUS_DoorSeals'))
res = {}
for vn in aB['views']:
    rb = np.load(B + 'ray_%s.npz' % vn); rc = np.load(C + 'ray_%s.npz' % vn)
    cb, cc = rb['cls'], rc['cls']; tb, tc = rb['tri'], rc['tri']
    sm = (tc >= 0) & (TOC[np.maximum(tc, 0)] == seal)
    sm_front = sm & (cc == 1); sm_back = sm & (cc != 1)
    hitB = collections.Counter(aB['OBJ'][TOB[k]] for k in tb[cb == 4]).most_common(4)
    hitC = collections.Counter(aC['OBJ'][TOC[k]] for k in tc[cc == 4]).most_common(4)
    res[vn] = {'c4_base': int((cb == 4).sum()), 'c4_cand': int((cc == 4).sum()), 'seal_front_px': int(sm_front.sum()), 'seal_back_px': int(sm_back.sum()),
               'c3_base': int((cb == 3).sum()), 'c3_cand': int((cc == 3).sum()), 'changed_px': int((cb != cc).sum()), 'hitB': hitB, 'hitC': hitC}
    # overlay: grey = candidate class 1/2, red = interior visible (c4), green = seal front, magenta = seal back
    img = np.full(cc.shape + (3,), 200, np.uint8); img[cc == 0] = [150, 175, 200]; img[cc == 6] = [60, 80, 110]
    img[cc == 4] = [255, 40, 20]; img[sm_front] = [0, 200, 0]; img[sm_back] = [255, 0, 255]
    imb = np.full(cb.shape + (3,), 200, np.uint8); imb[cb == 0] = [150, 175, 200]; imb[cb == 6] = [60, 80, 110]; imb[cb == 4] = [255, 40, 20]
    Image.fromarray(np.concatenate([imb, np.full((cb.shape[0], 10, 3), 255, np.uint8), img], 1)).save(O + 'cmp_%s.png' % vn)
json.dump(res, open(O + 'cmp.json', 'w'), indent=1)
for k, v in res.items(): print(k, v)
