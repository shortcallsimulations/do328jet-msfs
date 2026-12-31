# IMG_7439 (VH-PPJ, RH HT from below): planform homography (STA, |BL|) <-> image; locate the logo light
exec(open('/home/claude/do328/tools/tail/hfit.py').read())
TEp=np.array([(360,201),(400,199),(440,198),(480,197),(520,196),(560,194),(600,193),(640,192)],float)
LEp=np.array([(300,406),(340,398),(380,391),(420,383),(460,375),(500,367),(540,361),(580,352),(620,345)],float)
HGp=np.array([(300,260.5),(350,256),(400,251.5),(450,247),(500,242.5),(550,238),(600,233.5)],float)
TE3=np.array([(TG['HT_TE0'][0],TG['HT_TE0'][1]),(TG['HT_TE1'][0],TG['HT_TE1'][1])])
LE3=np.array([(TG['HT_LE0'][0],TG['HT_LE0'][1]),(TG['HT_LE1'][0],TG['HT_LE1'][1])])
HG3=np.array([(TG['ELEV_X'],TG['ELEV_B0']),(TG['ELEV_X'],TG['ELEV_B1'])])
PTS=[((TG['ELEV_X'],TG['ELEV_B1']),(610,232.5),1.0),((TG['HT_TE1'][0],TG['HT_TE1'][1]),(647.5,192.5),1.0),((TG['ELEV_X'],TG['ELEV_B0']),(250,265),0.5)]
def res(p):
    H=Hm(p); r=[pl(TEp,proj(H,ext(TE3))),pl(LEp,proj(H,ext(LE3,-0.2,1.2))),pl(HGp,proj(H,ext(HG3)))]
    for X,uv,w in PTS: r.append((proj(H,[X])[0]-np.array(uv))*w)
    return np.concatenate(r)
H0=dlt([p[0] for p in PTS]+[(TG['HT_LE1'][0],TG['HT_LE1'][1])],[p[1] for p in PTS]+[(625,343)])
s=least_squares(res,H0.ravel()[:8],x_scale='jac',max_nfev=50000); H=Hm(s.x); r=res(s.x)
print('rms',round(float(np.sqrt(np.mean(r**2))),2)); print(np.round(r,1))
np.save('H_7439ht.npy',H)
print('logo light (STA, |BL|):',np.round(inv(H,[(369.3,320.7)])[0],3))
for nm,uv in (('elev inboard TE corner?',(200,213)),('elev inboard hinge end',(240,280)),('tab outboard step',(355,203))):
    print(nm,np.round(inv(H,[uv])[0],3))
