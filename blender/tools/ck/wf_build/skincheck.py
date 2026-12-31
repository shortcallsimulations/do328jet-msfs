import numpy as np, json, sys
exec(open('geo.py').read())
def outside(Vs, ref_x=0.30):
    # a vertex is outside the cockpit if the segment from an interior point (ref_x, y, z) to it crosses the fuselage skin
    bad=[]
    for i,v in enumerate(Vs):
        o=np.array([ref_x*np.sign(v[0]) if v[0]!=0 else ref_x, v[1], v[2]]); d=v-o; L=np.linalg.norm(d)
        t,k=ray_mesh(T_FUS,o,d/L)
        if np.isfinite(t) and t<L-0.0005: bad.append((i,round(L-t,4)))
    return bad
if __name__=='__main__':
    J=json.load(open(sys.argv[1]))
    for k in sys.argv[2:]:
        V=np.array(J[k]['v'] if 'v' in J[k] else J[k]); b=outside(V)
        print(k,'verts',len(V),'outside skin',len(b),'max depth',max([x[1] for x in b]) if b else 0)
