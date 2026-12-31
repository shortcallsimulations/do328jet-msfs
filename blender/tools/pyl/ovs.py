exec(open('/home/claude/do328/tools/pyl/design.py').read())
exec(open('/home/claude/do328/tools/pyl/idrender.py').read())
U='/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/'
S='/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/pf/'
def ov(pyl, tag):
    outs=[]
    for photo,camf,crop in ((U+'5d03cf17-image.png','/home/claude/do328/tools/pyl/cam_p1_b.json',(560,0,1600,480)),
                            (U+'92da4317-image.png','/home/claude/do328/tools/pyl/cam_p2.json',(560,0,1600,480))):
        cam=load_cam(camf); idim=id_render(cam,(2622,1206),override={'PYL_Pylon_L':pyl_mesh(pyl)}); e,a=id_edges(idim)
        fn=S+f'ov_{tag}_{len(outs)}.jpg'; draw_edges(photo,e,a,fn,crop=crop,scale=0.6); outs.append(fn)
    from PIL import Image
    ims=[Image.open(f) for f in outs]; W=sum(i.size[0] for i in ims)+6; H=max(i.size[1] for i in ims)
    o=Image.new('RGB',(W,H),(255,255,255)); x=0
    for i in ims: o.paste(i,(x,0)); x+=i.size[0]+6
    o.save(S+f'ov_{tag}.jpg',quality=88)
