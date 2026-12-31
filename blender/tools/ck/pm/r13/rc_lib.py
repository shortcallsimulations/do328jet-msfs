RC_LIB = r'''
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
'''
