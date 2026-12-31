exec(open('/home/claude/do328/tools/tail/hfit.py').read())
exec(open('/home/claude/do328/tools/tail/overlay.py').read().split('if __name__')[0])
v=np.arange(230,327,8); LE=np.c_[1305+(352.5-v)*(1407.5-1305)/(352.5-220)-3, v]
TE=np.array([(1538,240),(1534,255),(1529,270),(1523,285),(1518,300),(1513,315),(1507,330),(1502,345),(1496,360),(1489,375),(1483,390),(1478,405),(1473,420),(1467,435),(1462,450),(1457,465),(1451,480)],float)
TOP=np.array([(1440,195),(1460,188),(1480,186),(1500,186.5),(1530,186.5),(1554,186.5)],float)
TOP3=np.vstack([np.array([(TG['fin_le'](z),z) for z in np.linspace(7.0,7.8064,80)]),np.array([(21.99,7.8064),(22.761,7.8064)])])
def run(use_cone=True, tag='badc'):
    P=dict(LE=LE,TE=TE,KINK=np.array([1305,352.5]),PTS=[(TG['RUD_TE1'],np.array([1557,186.5]),1.0)])
    if use_cone:
        P.update(TIP=np.array([1537,510]),CROWN=np.array([(1468,499),(1480,500),(1492,501),(1522,503.5),(1528,504)],float),
                 KEEL=np.array([(1474,529),(1486,527),(1498,524),(1510,521),(1522,518),(1528,517),(1534,514)],float))
    init=[(TG['END_TIP'],(1537,510)),(TG['FIN_KINK'],(1305,352.5)),(TG['RUD_TE1'],(1557,186.5)),((21.0,7.8064),(1455,189))]
    # add the fin-top outline as a curve constraint by wrapping fit
    import types
    def fit2(P,init):
        def res(p):
            H=Hm(p); r=[pl(P['LE'],proj(H,ext(LE3))), pl(P['TE'],proj(H,ext(TE3))), (proj(H,[TG["FIN_KINK"]])[0]-P["KINK"])*WK,
                        pl(TOP,proj(H,TOP3))]
            for (X,uv,w) in P['PTS']: r.append((proj(H,[X])[0]-uv)*w)
            if 'TIP' in P: r+= [proj(H,[TG['END_TIP']])[0]-P['TIP'], pl(P['CROWN'],proj(H,CROWN3)), pl(P['KEEL'],proj(H,KEEL3))]
            return np.concatenate([np.atleast_1d(x) for x in r])
        H0=dlt([a for a,b in init],[b for a,b in init])
        s=least_squares(res,H0.ravel()[:8],x_scale='jac',max_nfev=50000); return Hm(s.x), res(s.x)
    H,r=fit2(P,init)
    print(tag,"cone" if use_cone else "no cone","rms",round(float(np.sqrt(np.mean(r**2))),2)); print(np.round(r,1))
    np.save(f'/home/claude/do328/tools/tail/H_{tag}.npy',H); return H
WK=0.0; H1=run(True,"badc_c"); WK=0.5; H2=run(False,"badc_nc")
S='/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/'
overlay('/mnt/user-data/uploads/DO328 Jet/7134611.jpg','H_badc_c.npy',(1250,150,1600,540),2.4,S+'ov_badc_c.jpg')
overlay('/mnt/user-data/uploads/DO328 Jet/7134611.jpg','H_badc_nc.npy',(1250,150,1600,540),2.4,S+'ov_badc_nc.jpg')
for H,t in ((H1,'c'),(H2,'nc')):
    print(t,'tip proj',np.round(proj(H,[TG['END_TIP']])[0],1),' TE0 proj',np.round(proj(H,[TG['RUD_TE0']])[0],1))
