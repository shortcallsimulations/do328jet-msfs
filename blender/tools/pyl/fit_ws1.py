exec(open('/home/claude/do328/tools/pyl/fit_joint.py').read().split('if __name__')[0])
XE=11.50
def make4(p, ws=1.0):
    zs=Z0+np.cumsum(p[0:6]); zb=[(x,z) for x,z in zip(KX,zs)]
    return Pylon2(ws=ws, zb_knots=zb, z_end=p[6], x_end=XE, xw0=p[9], wL=p[7], p_aft=p[8],
                  top_knots=[(11.20,3.86),(11.35,3.85),(XE-0.04,3.83),(XE,p[6]+0.01)])
def res4(p, ws=1.0):
    pyl=make4(p,ws); r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=220); r.append(g*0.15*cam[2]/t)
    zz=np.r_[Z0,Z0+np.cumsum(p[0:6]),p[6]]; sm=np.diff(zz,2)*150
    wr=[(p[7]-0.45)*20]   # mild preference for a rounded (not blade) tail
    return np.r_[r, sm, wr]
if __name__=="__main__":
    p0=np.array([0.062,0.095,0.104,0.101,0.071,0.128,3.795,0.40,2.6,11.0])
    lb=[0,0,0,0,0,0,3.70,0.15,1.8,10.6]; ub=[0.3,0.3,0.3,0.3,0.3,0.3,3.84,1.2,3.6,11.4]
    for ws in (1.0,1.12):
        s=least_squares(lambda p: res4(p,ws),p0,bounds=(lb,ub),diff_step=1e-3); p=s.x; r=res4(p,ws)
        print("ws",ws,"p",np.round(p,3),"zb",np.round(Z0+np.cumsum(p[0:6]),3))
        print("  p1",np.round(r[:12],1)); print("  p2",np.round(r[12:24],1)); print("  rms",round(float(np.sqrt(np.mean(r[:24]**2))),1))
        json.dump(dict(p=p.tolist(),ws=ws),open(f'/home/claude/do328/tools/pyl/fit_ws{ws}.json','w'))
