
import bpy, math
from mathutils import Vector
p=[-0.0271762433, 4.30856011, 2.93684135, 3.12009388, -0.241151434, -0.00252402446, 2361.97971, 0.0, 0.0, -0.0661736784]
W,H=5820,3825
def axes(yaw,pitch,roll):
    F=Vector((math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)))
    R0=F.cross(Vector((0,0,1))).normalized(); U0=R0.cross(F)
    return F, math.cos(roll)*R0+math.sin(roll)*U0, -math.sin(roll)*R0+math.cos(roll)*U0
F,Rv,U=axes(*p[3:6]); f=p[6]; k1=p[9]; C=Vector(p[0:3])
def ray(u,v):
    xd=(u-W/2-p[7])/f; yd=(v-H/2-p[8])/f; xn,yn=xd,yd
    for _ in range(8):
        s=1+k1*(xn*xn+yn*yn); xn,yn=xd/s,yd/s
    return (F+xn*Rv-yn*U).normalized()
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
SKIP=('BAKE_','CUT','REF_','BP_')
def first(u,v,skip_glass=False):
    d=ray(u,v); o=C.copy()
    for _ in range(12):
        h,l,n,i,ob,_m=sc.ray_cast(dg,o,d,distance=6)
        if not h: return None,None
        nm=ob.name
        if nm.startswith(SKIP) or 'Lit' in nm or 'Click' in nm or (skip_glass and nm.startswith('GLASS')): o=l+d*1e-4; continue
        return nm,l
    return None,None
def glass_pt(u,v):
    d=ray(u,v); o=C.copy()
    for _ in range(16):
        h,l,n,i,ob,_m=sc.ray_cast(dg,o,d,distance=6)
        if not h: return None
        if ob.name.startswith('GLASS'): return l
        o=l+d*1e-4
    return None

T = {"top": {"550": 410, "575": 387, "600": 386, "650": 392, "700": 397, "750": 401, "800": 403, "850": 408, "900": 412, "950": 415, "1000": 419, "1050": 422, "1100": 427, "1150": 432, "1200": 436, "1250": 437, "1300": 441, "1350": 448, "1400": 453, "1450": 458, "1500": 462, "1550": 466, "1600": 470, "1650": 475, "1700": 480, "1750": 484, "1800": 488, "4000": 489, "4050": 484, "4100": 479, "4150": 474, "4200": 469, "4250": 464, "4300": 459, "4350": 454, "4400": 449, "4450": 445, "4500": 439, "4550": 435, "4600": 430, "4650": 425, "4700": 420, "4750": 417, "4800": 413, "4850": 408, "4900": 404, "4950": 399, "5000": 395, "5050": 390, "5100": 385, "5150": 380, "5175": 378, "5200": 375, "5225": 375, "5250": 382}, "side": {"L": {"400": 554, "425": 550, "450": 559, "475": 567, "500": 575, "525": 585, "550": 594, "575": 602, "600": 610, "625": 618, "650": 626, "675": 634, "700": 642, "725": 650, "750": 658, "775": 666, "800": 674, "825": 682, "850": 689, "875": 697}, "R": {"380": 5248, "405": 5257, "430": 5250, "455": 5242, "480": 5234, "505": 5227, "530": 5219, "555": 5211, "580": 5203, "630": 5189, "655": 5182, "680": 5175, "705": 5168, "730": 5161, "755": 5154, "780": 5148, "805": 5141, "830": 5134, "855": 5127, "880": 5119}}}
res = {'top': {}, 'side': {'L': {}, 'R': {}}}
for xs, yp in T['top'].items():
    x = int(xs); ym = None; occ = None
    for y in range(150, 700, 1):
        nm, l = first(x, y)
        if nm and nm.startswith('GLASS'): ym = y; break
        occ = nm
    gp = glass_pt(x, yp + 2); gm = glass_pt(x, ym) if ym else None
    res['top'][xs] = [yp, ym, occ, [round(c, 4) for c in gp] if gp else None, [round(c, 4) for c in gm] if gm else None]
for s in ('L', 'R'):
    for ys, xp in T['side'][s].items():
        y = int(ys); xm = None; occ = None
        rng = range(400, 800, 1) if s == "L" else range(5450, 5050, -1)
        for x in rng:
            nm, l = first(x, y)
            if nm and nm.startswith('GLASS'): xm = x; break
            occ = nm
        gp = glass_pt(xp + (2 if s == 'L' else -2), y); gm = glass_pt(xm, y) if xm else None
        res['side'][s][ys] = [xp, xm, occ, [round(c, 4) for c in gp] if gp else None, [round(c, 4) for c in gm] if gm else None]
result = res
