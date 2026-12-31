import numpy as np, math, json
Ha = np.load('H_bada.npy')
def inv(H, uv):
    uv = np.asarray(uv, float); X = np.c_[uv, np.ones(len(uv))]@np.linalg.inv(H).T; return X[:, :2]/X[:, 2:3]
TGd = {}; exec(open('/home/claude/do328/tail_geom.py').read(), TGd)
U = lambda X, Y: (1520+(X-40)/6, 260+(Y-20)/6)     # bada_u crop
Lw = lambda X, Y: (1470+(X-40)/6, 380+(Y-20)/6)    # bada_l crop
Q = {'A': [U(618, 160), U(738, 198), U(673, 362), U(553, 316)],
     'C': [U(495, 388), U(602, 412), U(568, 590), U(432, 552)],
     'J': [U(150, 552), U(238, 585), U(212, 700), U(110, 670)],
     'G': [Lw(565, 125), Lw(692, 158), Lw(630, 355), Lw(500, 318)],
     'I': [Lw(145, 283), Lw(268, 330), Lw(232, 440), Lw(110, 405)],
     'H': [Lw(335, 578), Lw(437, 610), Lw(393, 808), Lw(243, 765)],
     'D': [U(605, 560), U(705, 585), U(690, 650), U(595, 625)],
     'K': [Lw(610, 555), Lw(695, 580), Lw(680, 655), Lw(590, 625)]}
out = {}
for k, v in Q.items():
    q = inv(Ha, v); c = q.mean(0)
    top = q[1]-q[0]; bot = q[2]-q[3]; sl = q[3]-q[0]; sr = q[2]-q[1]
    side = (sl+sr)/2; w = (np.linalg.norm(top)+np.linalg.norm(bot))/2; h = (np.linalg.norm(sl)+np.linalg.norm(sr))/2
    rot = math.degrees(math.atan2(side[1], side[0]))-(-90)   # rotation of the 'up' axis: side vector points down
    hx = TGd['hinge_x'](c[1])
    out[k] = dict(c=[round(c[0], 3), round(c[1], 3)], w=round(w, 3), h=round(h, 3), rot=round(rot, 1), fwd_of_hinge=round(hx-c[0], 3))
    print(k, out[k], np.round(q, 3).tolist())
json.dump(out, open('fin_panels.json', 'w'), indent=1)
spar = math.degrees(math.atan2(TGd['HINGE1'][1]-TGd['HINGE0'][1], TGd['HINGE1'][0]-TGd['HINGE0'][0]))
print('hinge line angle from +STA axis', round(spar, 1), '-> rot for spar-aligned panels', round(spar-90, 1))
