# Gear-up pose of the deployed exterior (A2 c42f04e9 + I4 bin): world triangles of the nodes near the LH / RH main gear bays.
import json, numpy as np, struct, sys, pickle
G='/home/claude/do328/gdq/A2/DO328JET_Exterior.gltf'; B='/home/claude/do328/gdq/A2/DO328JET_Exterior.bin'
j=json.load(open(G)); binb=open(B,'rb').read()
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; dt=CT[a['componentType']]; n=NC[a['type']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0); st=bv.get('byteStride',0) or np.dtype(dt).itemsize*n
    raw=np.frombuffer(binb,dtype=np.uint8,count=st*(a['count']-1)+np.dtype(dt).itemsize*n,offset=off)
    out=np.lib.stride_tricks.as_strided(raw.view(dt) if st==np.dtype(dt).itemsize*n else np.frombuffer(binb,dtype=dt,count=(st*a['count'])//np.dtype(dt).itemsize,offset=off),shape=(a['count'],n),strides=(st,np.dtype(dt).itemsize)) if False else None
    arr=np.empty((a['count'],n),dtype=np.float64)
    isz=np.dtype(dt).itemsize
    buf=np.frombuffer(binb,dtype=np.uint8)
    idx=off+np.arange(a['count'])[:,None]*st+np.arange(n)[None,:]*isz
    for b_ in range(isz): pass
    flat=np.stack([buf[idx+k] for k in range(isz)],-1).reshape(-1).tobytes()
    arr=np.frombuffer(flat,dtype=dt).reshape(a['count'],n).astype(np.float64)
    if a.get('normalized'):
        arr=arr/np.iinfo(dt).max
    return arr
def q2m(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def local(n,ov=None):
    nd=j['nodes'][n]
    if 'matrix' in nd and not ov: return np.array(nd['matrix']).reshape(4,4).T
    t=np.array(nd.get('translation',[0,0,0]),float); r=np.array(nd.get('rotation',[0,0,0,1]),float); s=np.array(nd.get('scale',[1,1,1]),float)
    if ov:
        t=ov.get('translation',t); r=ov.get('rotation',r); s=ov.get('scale',s)
    M=np.eye(4); M[:3,:3]=q2m(r)*s; M[:3,3]=t; return M
# animation overrides at time T for the named anims
def overrides(names,T):
    ov={}
    for a in j['animations']:
        if a.get('name') not in names: continue
        for c in a['channels']:
            s=a['samplers'][c['sampler']]; ti=acc(s['input'])[:,0]; vo=acc(s['output'])
            k=int(np.argmin(np.abs(ti-T))); v=vo[k]
            ov.setdefault(c['target']['node'],{})[c['target']['path']]=np.array(v,float)
    return ov
T=float(sys.argv[1]) if len(sys.argv)>1 else 0.0
ov=overrides({'gear_left','gear_right','gear_nose'},T)
parent={}
for i,nd in enumerate(j['nodes']):
    for c in nd.get('children',[]): parent[c]=i
W={}
def world(i):
    if i in W: return W[i]
    M=local(i,ov.get(i)); p=parent.get(i)
    W[i]=(world(p)@M) if p is not None else M; return W[i]
tris={}
for i,nd in enumerate(j['nodes']):
    if 'mesh' not in nd: continue
    M=world(i); name=nd.get('name')
    out=[]
    for pr in j['meshes'][nd['mesh']]['primitives']:
        P=acc(pr['attributes']['POSITION']); idx=acc(pr['indices'])[:,0].astype(np.int64) if 'indices' in pr else np.arange(len(P))
        Pw=(M[:3,:3]@P.T).T+M[:3,3]
        out.append(Pw[idx.reshape(-1,3)])
    if out: tris[name]=np.concatenate(out)
pickle.dump(tris,open('/home/claude/do328/tyre/tris_T%.2f.pkl'%T,'wb'))
for k in sorted(tris):
    if k.startswith(('MLG_','mlg_')): print(k, len(tris[k]), tris[k].reshape(-1,3).min(0).round(3), tris[k].reshape(-1,3).max(0).round(3))
print('nodes with mesh', len(tris))
