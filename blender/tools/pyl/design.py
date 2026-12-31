exec(open('/home/claude/do328/tools/pyl/fit_joint.py').read().split('if __name__')[0])
def design(zb=None, xe=11.51, ze=3.795, w0=0.155, xw0=11.25, wL=0.27, p_aft=2.4, ws=1.0):
    if zb is None: zb=[(10.40,3.24),(10.735,3.33),(11.02,3.41),(11.24,3.51),(11.40,3.65)]
    return Pylon2(ws=ws, zb_knots=zb, z_end=ze, x_end=xe, w0=w0, xw0=xw0, wL=wL, p_aft=p_aft,
                  top_knots=[(11.20,3.86),(11.35,3.85),(xe-0.05,3.83),(xe,ze+0.01)])
def score(pyl):
    r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=220); r.append(g*0.15*cam[2]/t)
    return np.array(r)
