import json, sys, numpy as np
def load(p):
    g = json.load(open(p)); b = np.fromfile(p.rsplit('/',1)[0] + '/' + g['buffers'][0]['uri'], np.uint8); return g, b
CT = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}; NC = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(g, b, i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    o = bv.get('byteOffset',0)+a.get('byteOffset',0); return b[o:o+a['count']*n*dt.itemsize].view(dt).reshape(a['count'], n)
def q2m(q):
    x,y,z,w = q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def skinned(g, b, anim=None, fi=0):
    parent = {c:i for i,n in enumerate(g['nodes']) for c in n.get('children',[])}
    trs = [{'T':np.array(n.get('translation',[0,0,0]),float),'R':np.array(n.get('rotation',[0,0,0,1]),float),'S':np.array(n.get('scale',[1,1,1]),float)} for n in g['nodes']]
    if anim:
        a = [x for x in g['animations'] if x['name']==anim][0]
        for ch in a['channels']:
            s = a['samplers'][ch['sampler']]; out = acc(g,b,s['output']); k = {'translation':'T','rotation':'R','scale':'S'}[ch['target']['path']]
            trs[ch['target']['node']][k] = out[min(fi,len(out)-1)].astype(float)
    W = {}
    def world(i):
        if i in W: return W[i]
        t = trs[i]; m = np.eye(4); m[:3,:3] = q2m(t['R'])@np.diag(t['S']); m[:3,3] = t['T']
        W[i] = world(parent[i])@m if i in parent else m; return W[i]
    res = {}
    for i,n in enumerate(g['nodes']):
        if 'skin' not in n: continue
        s = g['skins'][n['skin']]; ibm = acc(g,b,s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
        Ms = np.stack([world(j)@ibm[k] for k,j in enumerate(s['joints'])])
        for pi,p in enumerate(g['meshes'][n['mesh']]['primitives']):
            P = acc(g,b,p['attributes']['POSITION']).astype(float); J = acc(g,b,p['attributes']['JOINTS_0']).astype(int); Wt = acc(g,b,p['attributes']['WEIGHTS_0']).astype(float)
            Ph = np.c_[P, np.ones(len(P))]
            out = np.zeros((len(P),3))
            for c in range(4):
                out += Wt[:,c:c+1] * np.einsum('nij,nj->ni', Ms[J[:,c]], Ph)[:,:3]
            res[(n.get('name'),pi)] = (out, P)
    return res
gi, bi = load(sys.argv[1]); go, bo = load(sys.argv[2])
worst = 0
for anim, fr in [(None,0), ('flaps_l',0), ('flaps_l',100), ('spoilers_gnd_l',100), ('flaps_r',100), ('spoilers_gnd_r',100), ('wing_flex_l',0), ('wing_flex_l',100)]:
    ri = skinned(gi,bi,anim,fr); ro = skinned(go,bo,anim,fr)
    d = max(float(np.abs(ri[k][0]-ro[k][0]).max()) for k in ri); worst = max(worst, d)
    print('%-16s %3d  spec result in vs out max diff %.2e m' % (anim, fr, d))
ro = skinned(go,bo)
print('out: rest pose spec result vs raw vertices (what MSFS shows) max diff %.2e m' % max(float(np.abs(v[0]-v[1]).max()) for v in ro.values()))
ri = skinned(gi,bi)
print('in : rest pose spec result vs raw vertices max diff %.2f m' % max(float(np.abs(v[0]-v[1]).max()) for v in ri.values()))
for k in [('WING_Flap_L',0),('WING_SpoilerGndIn_L',0),('WING_SpoilerGndOut_L',0)]:
    P = ro[k][1]; print(k, 'BL %.2f..%.2f WL %.2f..%.2f STA %.2f..%.2f' % (P[:,0].min(),P[:,0].max(),P[:,1].min()+2.5,P[:,1].max()+2.5,9.887-P[:,2].max(),9.887-P[:,2].min()))
