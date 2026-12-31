exec(open('/home/claude/do328/tools/pyl/fit_joint.py').read().split('if __name__')[0])
XE=11.50
SIDE=[(10.735,3.306),(11.019,3.361),(11.241,3.452),(11.403,3.595)]   # side photo (free camera), tail anchored at 11.50
KX2=[10.40,10.735,11.019,11.241,11.403]
def make2(p):
    zs=[p[0]]+list(p[1:5]); zb=[(x,z) for x,z in zip(KX2,zs)]
    return Pylon2(ws=p[5], zb_knots=zb, z_end=3.795, x_end=XE, wL=p[6], p_aft=p[7],
                  top_knots=[(11.20,3.86),(11.35,3.85),(XE-0.04,3.83),(XE,3.805)])
def res2(p, wside=1.0):
    pyl=make2(p); r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=220); r.append(g*0.15*cam[2]/t)
    side=[(p[1+i]-z)/0.03*8*wside for i,(x,z) in enumerate(SIDE)]
    zz=np.r_[Z0,p[0:5],3.795]; mono=np.minimum(np.diff(zz),0)*500
    return np.r_[r, side, mono]
if __name__=="__main__":
    for wside in (1.0, 0.3):
        p0=np.array([3.24,3.306,3.361,3.452,3.595,1.0,0.45,2.6])
        lb=[3.18,3.2,3.2,3.25,3.4,0.6,0.15,1.8]; ub=[3.4,3.5,3.6,3.7,3.78,1.4,1.2,3.6]
        s=least_squares(lambda p: res2(p,wside),p0,bounds=(lb,ub),diff_step=1e-3)
        r=res2(s.x,wside)
        print("wside",wside,"p",np.round(s.x,3)); print("  p1",np.round(r[:12],1)); print("  p2",np.round(r[12:24],1)); print("  side(m)",np.round(np.array(s.x[1:5])-np.array([z for _,z in SIDE]),3))
        json.dump(dict(p=s.x.tolist(),wside=wside),open(f'/home/claude/do328/tools/pyl/fit_final_{wside}.json','w'))
