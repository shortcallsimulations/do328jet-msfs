# Memphis FUS ALBD: door hardware back to the default colours (2026-11-13; the author: "the splash of purple on the airstairs").
# r2: also the baggage (L) and service (R) doors: their arms / brackets / fittings and the panels' inside / edge faces.
# The Memphis bake's keep rules missed the airstair hardware (stairs, door structure, frame / jamb, flip step, step lights, stowed
# rails) and the inside / edge faces of the door panel: their texels took the belly band / confetti (purple).  Here every texel of those
# faces is set back to the default FUS ALBD; texels that any other face also uses (skin, door outer skin, other parts) are never touched.
#   python3 mem_doorfix.py <dump fus_tex_v157.npz> <memphis ALBD> <default ALBD> <out ALBD> <report.json> [scan]
import sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
NPZ, MEM, DEF, OUTP, REP = sys.argv[1:6]; SCAN = len(sys.argv) > 6
z = np.load(NPZ, allow_pickle=True); P = z['P'].astype(np.float64); UV = z['UV'].astype(np.float64); PART = z['PART']; MAT = z['MAT']
names = [str(x) for x in z['names']]; mats = [str(x) for x in z['mats']]; pn = np.array(names)[PART]
M = np.array(Image.open(MEM).convert('RGB')); Dm = np.array(Image.open(DEF).convert('RGB')); N = M.shape[0]; assert Dm.shape == M.shape
INT = ['DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_MainFlipStep_L', 'DOOR_MainStepLights_L', 'DOOR_MainRailsStowed_L', 'FUS_DoorFrameMain_L',
       'DOOR_BaggageArmBracket_L', 'DOOR_BaggageArmFitting_L', 'DOOR_BaggageArm_L', 'DOOR_ServiceArmBracket_R', 'DOOR_ServiceArmFitting_R', 'DOOR_ServiceArm_R']
PANELS = ['DOOR_Main_L', 'DOOR_Baggage_L', 'DOOR_Service_R']
# fuselage centre WL per station (FUS_Fuselage vertices), for the radial direction
F = P[pn == 'FUS_Fuselage'].reshape(-1, 3); sb = np.round(F[:, 1] / 0.1).astype(int); zc = {}
for b in np.unique(sb):
    q = F[sb == b, 2]; zc[b] = 0.5 * (q.min() + q.max())
def radial(C):
    b = np.round(C[:, 1] / 0.1).astype(int); zz = np.array([zc.get(int(x), 2.0) for x in b])
    r = np.stack([C[:, 0], np.zeros(len(C)), C[:, 2] - zz], 1); return r / np.maximum(np.linalg.norm(r, axis=1), 1e-9)[:, None]
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nl = np.linalg.norm(nrm, axis=1); nrm /= np.maximum(nl, 1e-12)[:, None]; cen = P.mean(1)
# door panels: outer skin = faces pointing outward that no other face of the same panel covers within 0.15 m along the outward normal
skin_n = {}; other_t = []
for pnl in PANELS:
    dm = np.nonzero(pn == pnl)[0]; out_ = (nrm[dm] * radial(cen[dm])).sum(1) > 0.6
    T = P[dm]; e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; covered = np.zeros(len(dm), bool)
    for i in np.nonzero(out_)[0]:
        o = cen[dm[i]] + nrm[dm[i]] * 1e-4; d = nrm[dm[i]]
        p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14; inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        s_ = o - T[:, 0]; u = (s_ * p).sum(1) * inv; qv = np.cross(s_, e1); v = (qv * d).sum(1) * inv; t = (qv * e2).sum(1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4) & (t < 0.15); hit[i] = False
        covered[i] = hit.any()
    sk = out_ & ~covered; skin_n[pnl] = [int(len(dm)), int(sk.sum())]; other_t.append(dm[~sk])
fix_t = np.concatenate([np.nonzero(np.isin(pn, INT))[0]] + other_t)
keep_t = np.setdiff1d(np.arange(len(P)), fix_t)
def mask(tris):
    im = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(im)
    for t in tris:
        if nl[t] < 1e-14: continue
        dr.polygon([(float(u) * N - 0.5, (1 - float(v)) * N - 0.5) for u, v in UV[t]], fill=255)
    return np.asarray(im) > 0
mfix = mask(fix_t); mkeep = mask(keep_t); cov = mfix | mkeep
core = mfix & ~mkeep
ring = ndimage.binary_dilation(core, iterations=4) & ~cov                     # padding round the restored islands
R = np.zeros((N, N), bool); R[core | ring] = True
diff0 = np.abs(M.astype(int) - Dm.astype(int)).max(2) > 12
out = M.copy(); out[R] = Dm[R]
Image.fromarray(out).save(OUTP, optimize=False)
rep = {'panels_faces_skin': skin_n, 'fix_tris': int(len(fix_t)),
       'fix_texels': int(mfix.sum()), 'shared_with_other_faces': int((mfix & mkeep).sum()), 'restored_texels': int(core.sum()), 'ring_texels': int(ring.sum()),
       'restored_that_differed': int((R & diff0).sum()), 'changed_texels_total': int((np.abs(out.astype(int) - M.astype(int)).max(2) > 0).sum())}
per = {}
for n in INT + PANELS:
    tt = fix_t[pn[fix_t] == n]; mm = mask(tt) & ~mkeep; per[n] = {'tris': int(len(tt)), 'texels': int(mm.sum()), 'differed': int((mm & diff0).sum())}
rep['per_object'] = per
if SCAN:   # other FUS parts: inward / edge faces (not facing out) whose own texels differ between Memphis and default
    sc = {}
    rd = (nrm * radial(cen)).sum(1)
    for n in sorted(set(names) - set(INT) - set(PANELS) - {'FUS_Fuselage'}):
        tt = np.nonzero((pn == n) & (rd < 0.3) & (nl > 1e-14))[0]
        if not len(tt): continue
        bc = np.array([[1 / 3, 1 / 3, 1 / 3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]]); ch = 0
        for t in tt:
            pp = bc @ UV[t]; x = np.clip((pp[:, 0] * N).astype(int), 0, N - 1); y = np.clip(((1 - pp[:, 1]) * N).astype(int), 0, N - 1)
            ch += int(diff0[y, x].any())
        if ch: sc[n] = {'inward_or_edge_faces': int(len(tt)), 'differ': ch}
    rep['scan_other_parts'] = sc
json.dump(rep, open(REP, 'w'), indent=1); print(json.dumps(rep, indent=1))
