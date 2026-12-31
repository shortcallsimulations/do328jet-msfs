exec(open('/home/claude/do328/tools/tail/hfit.py').read())
TEp=np.array([(2420,558),(2460,589),(2500,620),(2540,653),(2580,683)],float)   # outboard of the tab step only
TEin=np.array([(2180,370),(2220,402),(2260,431),(2300,464),(2340,494)],float)
LEp=np.array([(2100,654),(2140,670),(2180,685),(2220,700),(2260,716),(2300,730),(2340,745),(2380,758)],float)
HGp=np.array([(2240,520),(2300,558),(2330,577),(2360,597),(2390,616),(2420,636),(2480,675)],float)
TE3=np.array([TG['HT_TE0'],TG['HT_TE1']]); LE3=np.array([TG['HT_LE0'],TG['HT_LE1']]); HG3=np.array([(TG['ELEV_X'],TG['ELEV_B0']),(TG['ELEV_X'],TG['ELEV_B1'])])
PTS=[((TG['ELEV_X'],TG['ELEV_B1']),(2512.5,693.8),1.0),((TG['HT_TE1'][0],TG['HT_TE1'][1]),(2618,712),1.0)]
def res(p):
    H=Hm(p); r=[pl(TEp,proj(H,ext(TE3))),pl(TEin,proj(H,ext(TE3)))*0.5,pl(LEp,proj(H,ext(LE3,-0.2,1.2))),pl(HGp,proj(H,ext(HG3)))]
    for X,uv,w in PTS: r.append((proj(H,[X])[0]-np.array(uv))*w)
    return np.concatenate(r)
H0=dlt([p[0] for p in PTS]+[TG['HT_LE1'],(TG['ELEV_X'],0.5)],[p[1] for p in PTS]+[(2470,765),(2215,508)])
s=least_squares(res,H0.ravel()[:8],x_scale='jac',max_nfev=50000); H=Hm(s.x); r=res(s.x)
print('rms',round(float(np.sqrt(np.mean(r**2))),2)); print(np.round(r,1))
np.save('H_rudrht.npy',H)
for nm,uv in (('logo light',(2165.6,596.9)),('tab step',(2387.5,540.6)),('hinge inboard end',(2203,497))):
    print(nm,np.round(inv(H,[uv])[0],3))
