import sys; sys.path.insert(0,'.')
from model import *
CD0,k=0.028,0.036
def make(r38_hi, r64_lo, r64_hi, n_lo=90.0, n_hi=105.0, r38_lo=None):
    """M0.38 / M0.64 columns = M0 column x ratio(N1) for N1 >= 55 (ratio linear between n_lo..n_hi, held outside);
       rows below 55 keep the v0.23b idle values, capped by the same ratio"""
    out=[]
    for row in CUR:
        n,c0,c38,c64=row
        f=min(1,max(0,(n-n_lo)/(n_hi-n_lo)))
        r64=r64_lo+(r64_hi-r64_lo)*f
        r38=r38_hi if r38_lo is None else r38_lo+(r38_hi-r38_lo)*f
        if n>=55: out.append((n,c0,round(c0*r38,4),round(c0*r64,4)))
        else: out.append((n,c0,min(c38,round(c0*r38,4)),min(c64,round(c0*r64,4))))
    return out
def report(T_):
    a=level_run(T_,CD0,k,11400,15000,135,300,100.6)
    d=level_run(T_,CD0,k,11400,15000,300,135,28.5)
    m1=steady_mach(T_,CD0,k,11600,20000,92.4); m2=steady_mach(T_,CD0,k,11800,35000,97.6,dT=10)
    av,mx,_=idle_descent(T_,CD0,k,11700,0.61,35000,20000,30.0)
    # climb: ROC at SL 200 KIAS full power 11,000 kg; at FL200 250 KIAS max climb (N1 ~95 sim) 11,500
    def roc(h,eas,N1,m):
        p,T,rho=atm(h); v=eas2tas(eas*0.514444,rho); M=mach(v,T); return (thrust(T_,N1,h,M)-drag(CD0,k,m,h,v)[0])/(m*g)*v/0.00508
    print('accel 135-300 %.0f s | decel %.0f s | FL200 92.4%% M%.3f (%.0f KIAS-ish) | FL350 97.6%% M%.3f | idle desc avg %.0f max %.0f | ROC SL 200kt full %.0f, FL150 220kt full %.0f, FL250 230kt 95%% %.0f'%(
        a,d,m1[0],0,m2[0],av,mx,roc(0,200,100,11000),roc(15000,220,100.6,11400),roc(25000,230,95,11500)))
print('CURRENT tables:'); report(CUR)
for args in ((0.75,0.62,0.52),(0.72,0.62,0.52),(0.70,0.60,0.52),(0.68,0.60,0.50)):
    T_=make(*args); print(args); report(T_)
print('---- scan')
def roc(T_,h,eas,N1,m):
    p,T,rho=atm(h); v=eas2tas(eas*0.514444,rho); M=mach(v,T); return (thrust(T_,N1,h,M)-drag(CD0,k,m,h,v)[0])/(m*g)*v/0.00508
for r38 in (0.80,0.85,0.90):
    for r64 in ((0.64,0.55),(0.66,0.56)):
        T_=make(r38,r64[0],r64[1])
        a=level_run(T_,CD0,k,11400,15000,135,300,100.6)
        m1=steady_mach(T_,CD0,k,11600,20000,92.4)[0]; m2=steady_mach(T_,CD0,k,11800,35000,97.6,dT=10)[0]
        print('r38 %.2f r64 %.2f/%.2f: accel %.0f s  FL200 M%.3f  FL350 M%.3f  ROC SL/12300kg 160kt %.0f 250kt %.0f | FL250 95%% 230kt %.0f'%(r38,r64[0],r64[1],a,m1,m2,
            roc(T_,1900,160,100,12300),roc(T_,1900,250,100,12300),roc(T_,25000,230,95,11500)))
