import math, sys
G=9.80665; D2R=math.pi/180
def run(x0, psi0=45.0, v_kt=146.0, L=3400, CUT=30, TAU=5, LIM=25, ROLL=3, lag=1.0, dt=0.05, T=90, bank0=0.0):
    v=v_kt*0.514444; vft=v/0.3048
    x=x0; psi=psi0; cmd=bank0; bank=bank0; out=[]; xmax=0; t=0
    while t<T:
        cut=min(CUT, math.atan(abs(x)/L)/D2R)*(1 if x>0 else -1)
        want=-cut                         # track rel. course (+ = right); right of course -> track left
        e=want-psi
        rate=max(-3,min(3,e/TAU))
        b=math.atan(rate*D2R*v/G)/D2R    # + = right bank here
        b=max(-LIM,min(LIM,b))
        cmd+=max(-ROLL*dt,min(ROLL*dt,b-cmd))
        bank+=(cmd-bank)*dt/lag
        psi+=G*math.tan(bank*D2R)/v/D2R*dt
        x+=vft*math.sin(psi*D2R)*dt
        if t>3 and x*x0<0: xmax=max(xmax,abs(x))
        t+=dt; out.append((t,x,psi,bank))
    return xmax,out
if __name__=='__main__':
    for x0 in (-1189,-1600,-2000,-2500,-3000,-3500):
        m,o=run(x0); 
        t20=[r[0] for r in o if abs(r[1])<100]
        print('capture at %5d ft: overshoot %4.0f ft, within 100 ft at %s s'%(x0,m, '%.0f'%t20[0] if t20 else '-'))
