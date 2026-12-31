import json, math
import sys
d=json.load(open(sys.argv[1]))
c=d['cols'];R=d['rows'];ix={k:i for i,k in enumerate(c)}
S=430.5; g=32.174; rho0=0.0023769
def v(r,k): return r[ix[k]]
rows=[r for r in R if v(r,'gnd')==0 and v(r,'ias')>60]
out=[]
for i in range(2,len(rows)-2):
    a,b,cc=rows[i-2],rows[i],rows[i+2]
    dt=v(cc,'t')-v(a,'t')
    if dt<=0 or dt>3: continue
    tas=v(b,'tas')*1.68781
    gam=lambda r: math.asin(max(-1,min(1,v(r,'vs')/60/(v(r,'tas')*1.68781))))
    dg=(gam(cc)-gam(a))/dt
    dV=(v(cc,'tas')-v(a,'tas'))*1.68781/dt
    G=gam(b); ph=math.radians(v(b,'bank'))
    n=(math.cos(G)+tas*dg/g)/max(0.2,math.cos(ph))
    q=0.5*rho0*(v(b,'ias')*1.68781)**2
    W=v(b,'wt_lb')
    CL=n*W/(q*S)
    T=v(b,'thra_lb')+v(b,'thrb_lb')
    D=T-W*(dV/g+math.sin(G))
    CD=D/(q*S)
    out.append(dict(t=v(b,'t'),ias=v(b,'ias'),aoa=v(b,'aoa_x10')/10,pitch=v(b,'pitch_x10')/10,fl=v(b,'flaps'),gr=v(b,'gear'),sp=v(b,'spoil'),n=n,CL=CL,CD=CD,dg=dg,bank=v(b,'bank'),gam=math.degrees(G),alt=v(b,'palt')))
json.dump(out,open(sys.argv[2],'w'))
for o in out:
    if abs(o['bank'])<5 and abs(o['dg'])<0.01:
        pass
import collections
print(len(out))
for o in out[::4]:
    print("%6.1f %5.1f fl%d g%d aoa%5.1f pit%5.1f gam%5.1f n%5.2f CL%5.2f CD%6.3f bank%4d"%(o['t'],o['ias'],o['fl'],o['gr'],o['aoa'],o['pitch'],o['gam'],o['n'],o['CL'],o['CD'],o['bank']))
