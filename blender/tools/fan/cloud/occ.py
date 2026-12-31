# ENGINE sheet occupancy without the fans (4096), free-space stats
import numpy as np, json, subprocess, os
from scipy import ndimage
from PIL import Image
Z=np.load('in/fan_uv_dump.npz'); S=json.load(open('in/fan_uv_dump.npz.json')); names=S['names']
iL=names.index('ENG_Fan_L'); iR=names.index('ENG_Fan_R')
T=Z['tri_uv']; O=Z['tri_obj']; K=Z['tri_keep']
N=4096
def tidmap(tris, tag):
    p='/tmp/claude-0/fan_%s.f32'%tag; tris.astype(np.float32).reshape(-1,6).tofile(p)
    subprocess.run(['./trimask',str(N),p,str(len(tris)),'/tmp/claude-0/fan_%s_tid.i32'%tag],check=True)
    return np.fromfile('/tmp/claude-0/fan_%s_tid.i32'%tag,np.int32).reshape(N,N)
m_other=(O!=iL)&(O!=iR)&~K
occ=tidmap(T[m_other],'other')>=0
fan=tidmap(T[((O==iL)|(O==iR))&~K],'fan')>=0
np.save('occ_other.npy',occ); np.save('occ_fan.npy',fan)
print('other %.4f fan %.4f free %.4f'%(occ.mean(),fan.mean(),1-(occ|fan).mean()))
# free space after removing fans, with margin 3 px around others
occd=ndimage.binary_dilation(occ,iterations=3)
free=~occd
dt=ndimage.distance_transform_edt(free)
print('free (margin 3) %.4f'%free.mean())
for r in (20,40,60,80,100,150,200,300):
    print(' texels with clearance >= %d px: %.4f'%(r,(dt>=r).mean()))
print('max clearance', dt.max())
img=np.zeros((N,N,3),np.uint8); img[occ]=(90,90,90); img[fan]=(230,120,40)
Image.fromarray(img).resize((1024,1024),Image.BOX).save('occ_before.png')
