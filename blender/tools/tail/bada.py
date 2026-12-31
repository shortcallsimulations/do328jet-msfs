exec(open('/home/claude/do328/tools/tail/hfit.py').read())
exec(open('/home/claude/do328/tools/tail/overlay.py').read().split('if __name__')[0])
LE=np.array([(1565,245),(1547,269),(1538,281),(1529,293),(1520,305),(1511,317),(1502,329),(1493,341),(1486,353),(1477,365),(1468,377),(1460,389)],float)
TE=np.array([(1703,270),(1700,285),(1695,300),(1690,315),(1685,330),(1679,345),(1674,360),(1669,375),(1664,390),(1659,405),(1652,420),(1647,435),(1642,450),(1637,465),(1632,480),(1627,495),(1622,510),(1617,525)],float)
TOP=np.array([(1600,222),(1625,215),(1650,213.5),(1680,212.5),(1710,212)],float)
TOP3=np.vstack([np.array([(TG['fin_le'](z),z) for z in np.linspace(7.0,7.8064,80)]),np.array([(21.99,7.8064),(22.761,7.8064)])])
CROWN=np.array([(1610,550),(1626,551),(1642,552),(1658,553),(1698,555)],float); KEEL=np.array([(1610,595),(1626,590),(1642,585),(1658,579),(1674,575),(1690,571),(1698,568)],float)
TIP=np.array([1705,562.5]); TE1=np.array([1722.5,211.5])
def res(p):
    H=Hm(p)
    r=[pl(LE,proj(H,ext(LE3))), pl(TE,proj(H,ext(TE3))), pl(TOP,proj(H,TOP3)), proj(H,[TG['RUD_TE1']])[0]-TE1,
       proj(H,[TG['END_TIP']])[0]-TIP, pl(CROWN,proj(H,CROWN3)), pl(KEEL,proj(H,KEEL3))]
    return np.concatenate([np.atleast_1d(x) for x in r])
H0=dlt([TG['END_TIP'],TG['RUD_TE1'],(20.447,7.0),(21.0,7.8064)],[TIP,TE1,(1572,233),(1615,217)])
s=least_squares(res,H0.ravel()[:8],x_scale='jac',max_nfev=50000); H=Hm(s.x); r=res(s.x)
print("rms",round(float(np.sqrt(np.mean(r**2))),2)); print(np.round(r,1))
np.save('H_bada.npy',H)
S='/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/'
overlay('/mnt/user-data/uploads/DO328 Jet/Side Spoilers.jpg','H_bada.npy',(1420,190,1760,580),2.4,S+'ov_bada.jpg')
exec(open('/home/claude/do328/tools/tail/gridov.py').read().split('def gridov')[1].join(['def gridov','']) if False else '')
