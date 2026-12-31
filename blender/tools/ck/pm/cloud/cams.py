# Photo-match audit (2026-10-22): every solved camera in one format.  p = [Cx,Cy,Cz, yaw,pitch,roll, f, ppx,ppy, k1] (ns/geo.Cam),
# W x H = the photo size the camera was solved at; PHOTO = file + resize (photo is resized to W x H before comparing).
import json, math, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns')
from geo import Cam, axes
from scipy.spatial.transform import Rotation as Rot
D = '/home/claude/do328/'; P = '/mnt/user-data/uploads/DO328 Jet/Cockpit/'
SCR = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/'
def from_R(R, C, f, W, H, cx=0.0, cy=0.0, k1=0.0):
    R = np.asarray(R, float); F = R[2]; Rt = R[0]; U = -R[1]
    yaw = math.atan2(F[0], F[1]); pitch = math.asin(np.clip(F[2], -1, 1))
    R0 = np.cross(F, [0, 0, 1.0]); R0 /= np.linalg.norm(R0); U0 = np.cross(R0, F)
    roll = math.atan2(Rt @ U0, Rt @ R0)
    return Cam([*C, yaw, pitch, roll, f, cx, cy, k1], W, H)
def from_rv(d):
    R = Rot.from_rotvec(d['rv']).as_matrix(); W, H = d['W'], d['H']; PP = d.get('PP', [W / 2 - 0.5, H / 2 - 0.5])
    return from_R(R, d['C'], d['f'], W, H, PP[0] + 0.5 - W / 2, PP[1] + 0.5 - H / 2, d.get('k1', 0.0) or 0.0)
def from_M(d, W, H):
    M = np.array(d['M']); R = np.array([M[:3, 0], -M[:3, 1], -M[:3, 2]])
    return from_R(R, M[:3, 3], d['f'], W, H, d['pp'][0] - W / 2, d['pp'][1] - H / 2, d.get('k1', 0.0))
def load():
    C = {}
    j = json.load(open(D + 'cr/jn/_cams_all.json'))
    g = j['gsf']; C['gsf'] = (from_R(g['R'], g['C'], g['f'], g['W'], g['H']), P + 'cockpit main panel.jpg')
    g = j['lg']; C['lg'] = (from_R(g['R'], g['C'], g['f'], g['W'], g['H']), P + 'full cockpit and yoke shape.JPG')
    C['uhq'] = (from_M(json.load(open(SCR + 'uhq/camA_blender.json')), 5820, 3825), P + 'ultra high qualiry cockpit.jpg')
    C['hq'] = (from_rv(json.load(open(D + 'v090/ped/solve/cam_hq_v1.json'))), P + 'highest quality but missing parts.jpg')
    C['n821'] = (from_rv(json.load(open(D + 'v090/ped/solve/cam_n821.json'))), P + 'N821MW_Dornier_Do.328Jet_Flight_Deck_(7608263572).jpg')
    C['p1'] = (from_rv(json.load(open(D + 'v090/ped/solve/cam_p1.json'))), D + 'v090/ped/p1.jpg')
    t = json.load(open(D + 'pst/cam_tmj_r7.json')); C['tmj'] = (Cam(t['p'], t['W'], t['H']), D + 'photosolve/sw/photo.jpg')
    return C
def photo(name, C=None):
    from PIL import Image
    C = C or load(); cam, f = C[name]; im = Image.open(f).convert('RGB')
    if name == 'p1': im = im.crop((0, 0, 1024, 686))
    if im.size != (cam.W, cam.H): im = im.resize((cam.W, cam.H), Image.LANCZOS)
    return im
def to_blender(cam):
    """camera matrix (Blender), lens / shift for a sensor-fit-by-larger-side 36 mm sensor"""
    p = cam.p; F, R, U = axes(*p[3:6]); M = np.eye(4); M[:3, 0] = R; M[:3, 1] = U; M[:3, 2] = -F; M[:3, 3] = p[:3]
    big = max(cam.W, cam.H)
    return dict(M=M.tolist(), lens=float(p[6] * 36.0 / big), shift=[float(-p[7] / big), float(p[8] / big)], W=cam.W, H=cam.H,
                fit='HORIZONTAL' if cam.W >= cam.H else 'VERTICAL')
if __name__ == '__main__':
    C = load()
    for k, (c, f) in C.items(): print(k, c.W, c.H, np.round(c.p[:3], 3), 'f %.0f pp %.0f %.0f k1 %.3f' % (c.p[6], c.p[7], c.p[8], c.p[9]), f.split('/')[-1])
