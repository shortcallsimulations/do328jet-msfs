import numpy as np, json, sys
exec(open('geo.py').read())
R5=json.load(open('_wf_s5.json')); TF=np.concatenate([tris_of(R5['FUS_Fuselage'])[0], T_FUS])
def behind(V, nrm, back=0.08):
    out=[]
    for i,v in enumerate(V):
        o=v+nrm*back; t,k=ray_mesh(TF,o,-nrm)
        if np.isfinite(t) and t<back-0.0005: out.append((i,round(back-t,4)))
    return out
if __name__=='__main__':
    J=json.load(open(sys.argv[1]))
    for k in sys.argv[2:]:
        V=np.array(J[k]['v']); b=behind(V,nW)
        print(k,len(V),'behind skin',len(b),'max',max([x[1] for x in b]) if b else 0, 'examples',[ (i,d,V[i].round(3).tolist()) for i,d in b[:4]])
