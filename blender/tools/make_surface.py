# OFFLINE tool (Python 3 + numpy/scipy, NOT Blender). Paths below point at the session workspace; edit them to run locally.
import sys, json, numpy as np
sys.path.insert(0,'/home/claude/do328/tools'); import nose_fair as NF
kw=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}
S=NF.build(verbose=False, **kw)
X,Z=NF.ring_xyz(S); ys=S['ys']; X[:,0]=0.0; X[:,-1]=0.0
out=dict(note="v10 nose surface (offline fair solve, tools/nose_fair.py, params "+json.dumps(kw)+"): rings (x,z) at polar angles TH about each ring centre",
 Y=[round(float(v),5) for v in ys], TH=[round(float(v),7) for v in S['TH']],
 X=[[round(float(v),5) for v in row] for row in X], Z=[[round(float(v),5) for v in row] for row in Z])
json.dump(out,open('/home/claude/do328/nose_surface.json','w'),separators=(',',':'))
np.savez('/tmp/claude-0/nd/fair_last.npz',ys=ys,TH=S['TH'],r=S['r'],base=S['base'],fixed=S['fixed'],flat=S['flat'],ZC=S['ZC'],X=X,Z=Z)
print('ok', len(ys))
