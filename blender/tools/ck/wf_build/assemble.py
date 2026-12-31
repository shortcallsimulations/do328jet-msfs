import json, numpy as np, sys
exec(open('geo.py').read())
a=unit(np.array([0.639,3.722,3.227])-np.array([0.834,3.479,2.847])); pdir=-unit(np.cross(a,nW)); qdir=nW
E0=[0.834,3.479,2.847]
J={'near':[{'src':'CKPT_Liner','parts':['SideWin','Windshield','APost'],'dist':0.003,'dot':0.85,'frac':0.5}],'frames':{'post':{'E0':E0,'a':a.tolist(),'p':pdir.tolist(),'q':qdir.tolist()},'world':{'E0':[0,0,0],'a':[0,0,1],'p':[1,0,0],'q':[0,1,0]}},'parts':{},'remove':[],'hide':[]}
P=json.load(open('wf_post.json'))
J['parts']['APost']={'v':P['post']['v'],'f':P['post']['f'],'mat':'M_CkLiner'}
import os
for fn in ('wf_sw.json','wf_ws.json'):
  if os.path.exists(fn):
    S=json.load(open(fn))
    REN={'SWFrame':'SideWin','SWSeal':'SideWinSeal','WSFrame2':'Windshield','WSSeal2':'WindshieldSeal'}
    for k,v in S.items(): J['parts'][REN.get(k,k)]=v
J['remove']+=[{'src':'CKPT_Liner','frame':'post','zst':[2.815,2.86],'p':[0.02,0.045],'q':[0.02,0.05]},
              {'src':'CKPT_Reveal_Windshield_*','frame':'world','zst':[2.86,3.6],'p':[-1,2],'q':[-1,10]},
              {'src':'CKPT_Seal_Windshield_*','frame':'world','zst':[2.86,3.6],'p':[-1,2],'q':[-1,10]}]
J['remove']+=json.load(open('extra_rules.json')) if os.path.exists('extra_rules.json') else []
J['hide']+=['CKPT_PostFlange_*']+(json.load(open('extra_hide.json')) if os.path.exists('extra_hide.json') else [])
out=sys.argv[1]; json.dump(J,open(out,'w')); print('parts',list(J['parts']),'rules',len(J['remove']),'hide',J['hide'])
