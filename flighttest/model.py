import math, numpy as np
S=40.0; g=9.80665; ST=6050*4.44822
def atm(h_ft, dT=0.0):
    h=h_ft*0.3048
    T=288.15-0.0065*h if h<11000 else 216.65
    p=101325*(T/288.15)**5.2559 if h<11000 else 22632*math.exp(-g*(h-11000)/(287.05*216.65))
    T+=dT
    return p, T, p/(287.05*T)
def eas2tas(eas, rho): return eas*math.sqrt(1.225/rho)
def mach(tas,T): return tas/math.sqrt(1.4*287.05*T)
# current thrust table (N1:M0:M0.38:M0.64)
CUR=[(0,0,0,0),(10,0.005,0,0),(19.9366,0.031479,0,0),(25,0.047394,0.005,0),(30,0.06344,0.015,0),(35,0.08748,0.03,0.01),(40,0.122863,0.055,0.03),
 (45,0.155589,0.085,0.06),(50,0.20083,0.13,0.11),(55,0.231506,0.18,0.17),(60,0.260552,0.24,0.24),(65,0.302601,0.3,0.31),(70,0.346433,0.37,0.4),
 (75,0.407153,0.44,0.49),(80,0.476186,0.53,0.61),(85,0.58171,0.674889,0.764603),(90,0.7,0.790397,0.90344),(95,0.824625,0.92724,1.04399),
 (100,1,1.09976,1.22536),(102,1.09572,1.19291,1.29867),(105,1.15981,1.25061,1.35122)]
MCOL=[0,0.38,0.64]
def tab(T_,n1,M):
    n=[r[0] for r in T_]; n1=min(max(n1,0),n[-1])
    j=max(0,min(len(n)-2,np.searchsorted(n,n1)-1)); f=(n1-n[j])/(n[j+1]-n[j])
    row=[T_[j][c+1]*(1-f)+T_[j+1][c+1]*f for c in range(3)]
    M=min(max(M,0),MCOL[-1]+0.2)
    if M<=0.38: return row[0]+(row[1]-row[0])*M/0.38
    return row[1]+(row[2]-row[1])*(M-0.38)/0.26
def thrust(T_,N1,h,M,dT=0.0):
    p,T,rho=atm(h,dT); th=T/288.15*(1+0.2*M*M); dt2=p/101325*(1+0.2*M*M)**3.5
    return 2*ST*tab(T_,N1/math.sqrt(th),M)*dt2
def drag(CD0,k,m,h,tas,dT=0.0,gam=0.0):
    p,T,rho=atm(h,dT); q=0.5*rho*tas**2; CL=m*g*math.cos(gam)/(q*S); return q*S*(CD0+k*CL*CL), CL
def level_run(T_,CD0,k,m,h,eas0,eas1,N1,dT=0.0,dt=0.5):
    p,T,rho=atm(h,dT); v=eas2tas(eas0*0.514444,rho); v1=eas2tas(eas1*0.514444,rho); t=0; up=v1>v
    while ((v<v1) if up else (v>v1)) and t<1000:
        M=mach(v,T); a=(thrust(T_,N1,h,M,dT)-drag(CD0,k,m,h,v,dT)[0])/m; v+=a*dt; t+=dt
    return t
def steady_mach(T_,CD0,k,m,h,N1,dT=0.0):
    p,T,rho=atm(h,dT); lo,hi=60,300
    for _ in range(60):
        v=(lo+hi)/2; M=mach(v,T)
        if thrust(T_,N1,h,M,dT)>drag(CD0,k,m,h,v,dT)[0]: lo=v
        else: hi=v
    return mach(v,T), v/0.514444
def idle_descent(T_,CD0,k,m,M,h0,h1,N1idle,dT=0.0):
    h=h0; t=0; vsl=[]
    while h>h1:
        p,T,rho=atm(h,dT); v=M*math.sqrt(1.4*287.05*T)
        Tn=thrust(T_,N1idle,h,M,dT); D,CL=drag(CD0,k,m,h,v,dT)
        vs=-(D-Tn)/(m*g)*v; vsl.append(-vs/0.00508); h+=vs/0.3048*1.0; t+=1
    return np.mean(vsl), max(vsl), t
