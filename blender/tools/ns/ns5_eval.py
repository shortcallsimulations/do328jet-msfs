import json, numpy as np, sys, math
def field(path, xs=np.arange(0.0, 0.96, 0.01)):
    d=json.load(open(path)); Y=np.array(d['Y']); X=np.array(d['X']); Z=np.array(d['Z'])
    H=np.full((len(Y), len(xs)), np.nan)
    for i in range(len(Y)):
        x=X[i]; z=Z[i]; k=int(np.argmax(x)); xu=x[:k+1]; zu=z[:k+1]; o=np.argsort(xu)
        m=xs<=xu[o][-1]; H[i,m]=np.interp(xs[m], xu[o], zu[o])
    return Y, xs, H
def sill_sta(bl):
    wl=2.836+(2.8674-2.836)/(0.8243-0.06)*(bl-0.06); return 2.770+0.86926*(bl-0.06)+1.07846*(wl-2.836)
def report(path, label):
    Y,xs,H=field(path); out=[]
    for bl in [0.15,0.3,0.4,0.5,0.6,0.7,0.8]:
        j=int(round(bl/0.01)); z=H[:,j]; ys=sill_sta(bl); sl=np.degrees(np.arctan(np.gradient(z,Y)))
        m=(Y>ys-0.45)&(Y<ys-0.09); mn=sl[m].min(); a=sl[(Y>ys-0.47)&(Y<ys-0.43)].mean()
        # monotonic check: max rise of slope before the knuckle (ys-0.06)
        s=sl[m]; inc=max(0.0, float(np.max(s[1:]-np.minimum.accumulate(s)[:-1]))) if len(s)>1 else 0
        a2,b2=ys-0.40, ys-0.03; mm=(Y>=a2)&(Y<=b2); yy=Y[mm]; zz=z[mm]; ch=zz[0]+(zz[-1]-zz[0])*(yy-yy[0])/(yy[-1]-yy[0])
        out.append(f"BL{bl:.2f}: slope@45cm {a:4.1f} min {mn:4.1f} rise-before-knuckle {inc:4.1f}deg chord-depth {1000*(ch-zz).max():4.1f}mm")
    print(label); print('  '+'\n  '.join(out))
    for y in [2.4,2.5,2.6,2.7]:
        i=np.argmin(abs(Y-y)); z=H[i,:60]
        d2=np.gradient(np.gradient(z,xs[:60]),xs[:60])
        print(f"   STA {y}: ridge drop BL0->0.1 {1000*(z[0]-z[10]):.0f}mm, BL0->0.3 {1000*(z[0]-z[30]):.0f}mm, max transverse d2 {d2[3:45].max():.2f}/m at BL {xs[3+np.argmax(d2[3:45])]:.2f}")
if __name__=='__main__':
    for p in sys.argv[1:]: report(p, p.split('/')[-1])
