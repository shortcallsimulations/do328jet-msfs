# DO328JET - v0.70 fuel flow refit (see make_cfg.py FF_DENSITY_TAB / corrected_n2_from_ff_table).  Rows of the KDAB flight
# (v0.69 tables) + the v0.68 flight (template density table, converted to the v0.69 basis); fuel flow = base(N2) x factor(density) with
# both tables corrected multiplicatively (piecewise-linear in N2 and density, smoothness-regularised least squares in log space) to the
# target TSFC x net thrust; airborne idle rows keep their fuel flow.  Prints the regime checks and the two new table lines.
#   python fuel_fit_v070.py   (run in the repo root: reads flighttest/ftrec_20261014b.json and flighttest/ftrec_20261014.json)
import json, numpy as np
D='flighttest/'
def tab(s): return np.array([[float(a) for a in x.split(':')] for x in s.split(',')])
T69=tab('0.000400:0.600000,0.000550:0.665000,0.000700:0.730000,0.000925:0.827000,0.001100:0.900000,0.001300:1.040000,0.001550:1.100000,0.001800:1.220000,0.002050:1.250000,0.002400:1.250000')
TPL=tab('0.000460:2.721252,0.000700:2.721667,0.002400:1.18000')
def isa(h_ft):
    h=np.asarray(h_ft,float)*0.3048; T=np.where(h<11000,288.15-0.0065*h,216.65)
    p=np.where(h<11000,101325*(T/288.15)**5.2559,22632*np.exp(-9.80665*(h-11000)/(287.05*216.65))); return p,T
def load(f, conv):
    d=json.load(open(D+f)); cols=d['cols']; R=np.array(d['rows'],float); c={k:R[:,i] for i,k in enumerate(cols)}
    p,_=isa(c['palt']); T=c['oat']+273.15; c['rho']=p/(287.05*T)*0.00194032; c['theta']=T/288.15
    c['n2']=(c['n2a_x10']+c['n2b_x10'])/20; c['mach']=c['mach_x1000']/1000; c['thr']=c['thra_lb']+c['thrb_lb']
    c['ff69']=c['ff_pph']*(np.interp(c['rho'],T69[:,0],T69[:,1])/np.interp(c['rho'],TPL[:,0],TPL[:,1]) if conv else 1)
    c['dn2']=np.gradient(c['n2'],c['t']); c['src']=np.full(len(R),1 if conv else 0); return c
A_=load('ftrec_20261014b.json',False); B_=load('ftrec_20261014.json',True)
c={k:np.concatenate([A_[k],B_[k]]) for k in ['rho','theta','n2','mach','thr','ff69','dn2','gnd','vs','palt','ias','bank','flaps','src','oat']}
TS=lambda m,th: (0.40+0.53*m)*np.sqrt(th)     # ESTIMATED: static 0.40 (class), FL200 M0.66 0.697 / FL350 M0.69 ISA+10 0.683 (flight test 0.711)
want=TS(c['mach'],c['theta'])*c['thr']; ff=c['ff69']; n2=c['n2']; rho=c['rho']
ok=(c['gnd']<0.5)&(c['thr']>600)&(ff>300)&(n2>75)&(c['flaps']<0.5)&(np.abs(c['vs'])<3500)&(np.abs(c['dn2'])<0.3)
idle=(c['gnd']<0.5)&(n2>55)&(n2<=70)&(ff>150)&(np.abs(c['dn2'])<0.3)
use=ok|idle; tgt=np.where(ok,want,ff)
print('rows ok',ok.sum(),'(v0.68 %d)'%(ok&(c['src']==1)).sum(),'idle',idle.sum())
N=np.array([62,70,78,84,90,96,101.]); P=np.array([0.0004,0.00055,0.0007,0.000925,0.0011,0.0013,0.00155,0.0018,0.00205,0.0024])
def hat(x,nodes):
    A=np.zeros((len(x),len(nodes))); xi=np.clip(x,nodes[0],nodes[-1])
    j=np.clip(np.searchsorted(nodes,xi)-1,0,len(nodes)-2); w=(xi-nodes[j])/(nodes[j+1]-nodes[j])
    A[np.arange(len(x)),j]=1-w; A[np.arange(len(x)),j+1]=w; return A
y=np.log(tgt[use]/ff[use]); A=np.hstack([hat(n2[use],N),hat(rho[use],P)])
w=np.where(idle[use],0.5,1.0)
reg=[]; lam=6.0
for k in range(1,len(N)-1): r=np.zeros(A.shape[1]); r[k-1]=1; r[k]=-2; r[k+1]=1; reg.append(r*lam)
for k in range(1,len(P)-1): r=np.zeros(A.shape[1]); r[len(N)+k-1]=1; r[len(N)+k]=-2; r[len(N)+k+1]=1; reg.append(r*lam)
g=np.zeros(A.shape[1]); g[5]=100; reg.append(g)
sol,*_=np.linalg.lstsq(np.vstack([A*w[:,None],np.array(reg)]),np.concatenate([y*w,np.zeros(len(reg))]),rcond=None)
u=np.exp(sol[:len(N)]); v=np.exp(sol[len(N):])
print('u(N2):',' '.join('%g:%.3f'%(a,b) for a,b in zip(N,u)))
print('v(rho):',' '.join('%.6f:%.3f'%(a,b) for a,b in zip(P,v)))
pred=ff*np.exp(hat(n2,N)@sol[:len(N)]+hat(rho,P)@sol[len(N):])
r=np.log(want[ok]/pred[ok]); print('residual rms %.3f'%np.sqrt(np.mean(r**2)))
def show(name,s):
    if s.sum()<5: print(name,'n/a'); return
    print('%-34s n %5d  N2 %5.1f  FF now %5.0f -> %5.0f  target %5.0f  (per engine %4.0f)'%(name,s.sum(),np.median(n2[s]),np.median(ff[s]),np.median(pred[s]),np.median(want[s]),np.median(pred[s])/2))
lvl=lambda lo,hi: (c['palt']>lo)&(c['palt']<hi)&(np.abs(c['vs'])<200)&(np.abs(c['bank'])<3)&(c['gnd']<0.5)
for a in [4000,10000,18000,25000,31000]: show('KDAB hold %d ft 200 KIAS'%a, lvl(a-100,a+100)&(np.abs(c['ias']-200)<6)&(c['src']==0))
show('v0.68 cruise FL270 (M>0.58)', lvl(26800,27200)&(c['mach']>0.58)&(c['src']==1))
show('v0.68 hold 10,000', lvl(9800,10200)&(c['ias']<215)&(c['src']==1))
show('take-off roll / lift-off (N2>97, <1500 ft)', (n2>97)&(c['palt']<1500)&(c['src']==0))
show('climb FL100-200 N2>95', (n2>95)&(c['palt']>10000)&(c['palt']<20000)&(c['vs']>500))
show('climb FL200-300 N2>95', (n2>95)&(c['palt']>20000)&(c['palt']<30000)&(c['vs']>300))
show('idle descent FL150-250', (n2<70)&(c['palt']>15000)&(c['palt']<25000)&(c['vs']<-1000))
show('approach (flaps>0, <3000 ft, air)', (c['flaps']>0.5)&(c['palt']<3000)&(c['gnd']<0.5)&(c['src']==0))
# ---- new tables
gr=(c['gnd']>0.5)&(n2>55)&(n2<62)&(c['src']==0)
show('ground idle (N2 55-62)', gr)
OLD_N2=tab('0.000000:0.000000,0.002940:10.000000,0.011800:30.000000,0.020660:40.000000,0.033970:50.000000,0.053170:60.000000,0.133910:80.000000,0.257710:90.000000,0.540000:100.000000,0.686860:105.00000')
base_old=lambda x: np.interp(x, OLD_N2[:,1], OLD_N2[:,0])
uf=lambda x: np.exp(np.interp(x, N, sol[:len(N)]))
nodes=[0,10,30,40,50,60,65,70,75,80,85,90,95,100,105]
pairs=[(0.0,0.0)]+[(float(base_old(x)*uf(x)),float(x)) for x in nodes[1:]]
n2tab=','.join('%.6f:%.6f'%(a,b) for a,b in pairs)
fac_new=[(float(r), float(np.interp(r,T69[:,0],T69[:,1])*np.exp(np.interp(r,P,sol[len(N):])))) for r in P]
ftab=','.join('%.6f:%.6f'%(a,b) for a,b in fac_new)
print('\ncorrected_n2_from_ff_table =', n2tab)
print('FF_DENSITY_TAB =', ftab)
# check monotonic
ff_nodes=[a for a,b in pairs]; print('monotonic', all(x<y for x,y in zip(ff_nodes,ff_nodes[1:])))
# verify the node tables reproduce pred: FF_new = FF69 * base_new/base_old * fac_new/fac69
bn=lambda x: np.interp(x,[b for a,b in pairs],[a for a,b in pairs])
fn=lambda r: np.interp(r,[a for a,b in fac_new],[b for a,b in fac_new])
pred2=ff*bn(n2)/np.maximum(base_old(n2),1e-9)*fn(rho)/np.interp(rho,T69[:,0],T69[:,1])
for a in [4000,10000,18000,25000,31000]:
    s=lvl(a-100,a+100)&(np.abs(c['ias']-200)<6)&(c['src']==0); print('table check hold %5d: %5.0f'%(a,np.median(pred2[s])))
s=lvl(26800,27200)&(c['mach']>0.58)&(c['src']==1); print('table check cruise FL270: %5.0f'%np.median(pred2[s]))
s=(n2>97)&(c['palt']<1500)&(c['src']==0); print('table check take-off: %5.0f'%np.median(pred2[s]))
s=gr; print('table check ground idle: %5.0f (now %5.0f)'%(np.median(pred2[s]),np.median(ff[s])))
