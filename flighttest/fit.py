import json, math
import numpy as np
d=json.load(open('ftrec_20261008.json')); C=d['cols']; R=np.array(d['rows'],dtype=float)
ix={c:i for i,c in enumerate(C)}
col=lambda c: R[:,ix[c]]
t=col('t'); h=col('palt'); ias=col('ias'); tas=col('tas')*0.514444; M=col('mach_x1000')/1000; vs=col('vs')*0.00508
thr=(col('thra_lb')+col('thrb_lb'))*4.44822; m=col('wt_lb')*0.453592; oat=col('oat')+273.15
aoa=col('aoa_x10')/10; bank=col('bank'); fl=col('flaps'); gr=col('gear'); gnd=col('gnd'); lev=col('lever'); cn1=col('cn1a')
S=40.0; g=9.80665
p=101325*(1-6.8756e-6*h)**5.2559; rho=p/(287.05*oat)
# smoothed derivative of TAS (central diff over +-2 s = 4 samples)
k=4; dv=np.full(len(t),np.nan)
for i in range(k,len(t)-k):
    dt=t[i+k]-t[i-k]
    if dt>0 and dt<6: dv[i]=(tas[i+k]-tas[i-k])/dt
gam=np.arcsin(np.clip(vs/np.maximum(tas,1),-1,1))
D=thr*np.cos(np.radians(aoa))-m*dv-m*g*np.sin(gam)
q=0.5*rho*tas**2
CL=(m*g*np.cos(gam)-thr*np.sin(np.radians(aoa)))/(q*S); CD=D/(q*S)
ok=(gnd<0.5)&(np.abs(bank)<5)&(tas>60)&~np.isnan(dv)
clean=ok&(fl==0)&(gr==0)
np.save('arr.npy',np.vstack([t,h,ias,tas,M,vs,thr,m,aoa,fl,gr,CL,CD,q,rho,lev,cn1,clean,ok]))
# fit clean polar CD = a + b CL^2 (Mach < 0.6)
sel=clean&(M<0.6)&(CL>0.05)&(CL<1.0)
A=np.vstack([np.ones(sel.sum()),CL[sel]**2]).T
coef,res,_,_=np.linalg.lstsq(A,CD[sel],rcond=None)
print('clean fit M<0.6: CD0=%.4f k=%.4f  (n=%d)'%(coef[0],coef[1],sel.sum()))
r=CD[sel]-A@coef; print('resid std %.4f'%r.std())
for lo,hi in ((0,0.35),(0.35,0.45),(0.45,0.55),(0.55,0.62),(0.62,0.7)):
    s=clean&(M>=lo)&(M<hi)&(CL>0.05)
    if s.sum(): print('M %.2f-%.2f n=%4d CL %.3f CD %.4f CD-kCL2 %.4f'%(lo,hi,s.sum(),np.median(CL[s]),np.median(CD[s]),np.median(CD[s]-coef[1]*CL[s]**2)))
# idle-only clean (thrust tiny) - robust
s=clean&(lev<2)&(CL>0.05)
A2=np.vstack([np.ones(s.sum()),CL[s]**2]).T; c2=np.linalg.lstsq(A2,CD[s],rcond=None)[0]
print('idle clean fit: CD0=%.4f k=%.4f n=%d'%(c2[0],c2[1],s.sum()))
# config points
for f,gg in ((3,1),(2,0),(1,1)):
    s=ok&(fl==f)&(gr==gg)
    if s.sum(): print('flaps idx %d gear %d: n=%d CL %.3f CD %.4f IAS %.0f-%.0f'%(f,gg,s.sum(),np.median(CL[s]),np.median(CD[s]),ias[s].min(),ias[s].max()))
