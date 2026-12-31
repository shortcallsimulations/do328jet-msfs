# warp the ortho side render (STA/WL plane) into a photo with the fitted fin-plane homography; side-by-side + blend
exec(open('/home/claude/do328/tools/tail/hfit.py').read())
from PIL import Image
from scipy.ndimage import map_coordinates
R_PXM = 1559/5.6; R_X0 = 20.6-0.5*1559/R_PXM; R_Z1 = 5.4+0.5*1680/R_PXM
def warp(render, H, photo, box, s, out, side='LH'):
    R=np.asarray(Image.open(render).convert('RGB')).astype(float)
    P=Image.open(photo).convert('RGB'); bw,bh=box[2]-box[0],box[3]-box[1]
    uu,vv=np.meshgrid(np.linspace(box[0],box[2],int(bw*s)),np.linspace(box[1],box[3],int(bh*s)))
    XY=inv(H,np.c_[uu.ravel(),vv.ravel()])
    sta,wl=XY[:,0],XY[:,1]
    if side=='LH': x=(sta-R_X0)*R_PXM
    else: x=R.shape[1]-1-(sta-R_X0)*R_PXM
    y=(R_Z1-wl)*R_PXM
    Wm=np.stack([map_coordinates(R[:,:,c],[y,x],order=1,cval=255).reshape(uu.shape) for c in range(3)],-1)
    Pc=np.asarray(P.crop(box).resize((uu.shape[1],uu.shape[0]),Image.LANCZOS)).astype(float)
    bl=0.5*Pc+0.5*Wm
    out_im=np.concatenate([Pc,Wm,bl],1).clip(0,255).astype(np.uint8)
    Image.fromarray(out_im).save(out,quality=90)
if __name__=="__main__":
    S='/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/'
    RL='/mnt/user-data/uploads/DO328 Jet/Model/previews/Tail_ortho_LH.png'
    warp(RL,np.load('H_badc_c.npy'),'/mnt/user-data/uploads/DO328 Jet/7134611.jpg',(1290,170,1570,520),1.6,S+'w_badc.jpg')
    warp(RL,np.load('H_bada.npy'),'/mnt/user-data/uploads/DO328 Jet/Side Spoilers.jpg',(1440,200,1740,575),1.5,S+'w_bada.jpg')
