# v11.3 check sheet: side-on photo with the model's side-profile lines, and the ortho side render with the photo points
import numpy as np, math, json
from PIL import Image, ImageDraw, ImageFont
S='/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/chk/'
new={}; exec(open('/home/claude/do328/eng_geom.py').read(), new)
old={}; exec(open('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/eng_geom_v11_1.py').read(), old)
fw={}; exec(open('/home/claude/do328/tools/p3fit/fit_width.py').read().split('if __name__')[0], fw)
pchip=new['pchip']
PB_NEW=pchip([10.30,10.45,10.65,10.85,11.05,11.25,11.40,11.48,11.525],[new['ZE']+new['r_oml'](10.30,0.0)-0.012,3.214,3.257,3.300,3.372,3.459,3.594,3.693,3.771])
PB_OLD=pchip([10.099,10.40,10.70,10.95,11.15,11.30,11.40,11.50],[old['ZE']+old['r_oml'](10.099,0.0)-0.012,3.233,3.328,3.431,3.540,3.632,3.725,3.765])
U_LE,U_TE,PXM=810.0,1617.0,341.0
def x2u(x): return U_LE+(x-9.170)*(U_TE-U_LE)/(11.488-9.170)
def u2x(u): return 9.170+(u-U_LE)*(11.488-9.170)/(U_TE-U_LE)
VR=([600,1200,1617],[391.8,365.0,368.4])      # image v of WL 2.90 (local references: nacelle mid-height @8.57, exit centre, wing TE)
def vref(u): return float(np.interp(u,*VR))
def P(x,z): u=x2u(x); return (u, vref(u)-(z-2.90)*PXM)
FONT=ImageFont.load_default()
# ---------- photo with model lines
ph=Image.open('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/3879bb83-image.png').convert('RGB')
d=ImageDraw.Draw(ph)
def poly(pts,col,w=2,dash=False):
    pts=[P(x,z) for x,z in pts]
    if not dash: d.line(pts,fill=col,width=w); return
    for i in range(0,len(pts)-1,2): d.line(pts[i:i+2],fill=col,width=w)
xs_new=np.linspace(8.45,10.30,90); xs_old=np.linspace(8.45,10.099,80)
poly([(x,2.9+old['r_oml'](x,0.0)) for x in xs_old],(255,170,0),2,True); poly([(x,2.9-old['r_oml'](x,math.pi)) for x in xs_old],(255,170,0),2,True)
poly([(10.099,2.9+0.282),(10.099,2.9-0.282)],(255,170,0),2,True)
poly([(x,2.9+new['r_oml'](x,0.0)) for x in xs_new],(0,220,255),2); poly([(x,2.9-new['r_oml'](x,math.pi)) for x in xs_new],(0,220,255),2)
poly([(10.30,2.9+0.284),(10.30,2.9-0.284)],(0,220,255),2)
xp=np.linspace(10.30,11.525,60); poly([(x,float(PB_NEW(x))) for x in xp],(0,255,90),3)
xo=np.linspace(10.099,11.50,60); poly([(x,float(PB_OLD(x))) for x in xo],(255,60,200),2,True)
for x,z in [(11.488,3.819)]:
    u,v=P(x,z); d.ellipse([u-6,v-6,u+6,v+6],outline=(255,255,0),width=2)
crop=ph.crop((560,0,1720,660)); crop=crop.resize((int(crop.size[0]*1.2),int(crop.size[1]*1.2)),Image.LANCZOS)
dd=ImageDraw.Draw(crop)
leg=[((0,220,255),"v11.3 nacelle (exit STA 10.30, convex bottom)"),((255,170,0),"v11.1 nacelle (exit 10.099, from the drawing) - dashed"),
     ((0,255,90),"v11.3 pylon fairing bottom (tip 11.525)"),((255,60,200),"v11.2 pylon fairing bottom - dashed"),((255,255,0),"model wing TE at the pylon (11.488)")]
y=8
for col,t in leg:
    dd.rectangle([8,y+2,28,y+10],fill=col); dd.text((34,y),t,fill=(255,255,255),font=FONT,stroke_width=2,stroke_fill=(0,0,0)); y+=16
crop.save(S+'photo_lines.jpg',quality=90)
# ---------- ortho render with photo points
r=Image.open('/mnt/user-data/uploads/DO328 Jet/Model/previews/Nac_v113_side_ortho.png').convert('RGB'); dr=ImageDraw.Draw(r)
X0,RP,H=8.452,478.6,926
def R(x,z): return ((x-X0)*RP, H/2-(z-3.003)*RP)
def dot(x,z,col,rad=5): u,v=R(x,z); dr.ellipse([u-rad,v-rad,u+rad,v+rad],outline=col,width=2)
for x,z in fw['PROF']: dot(x,z,(255,0,0))
TOP=[(600,209),(700,209),(800,214),(900,223),(1000,238),(1100,255),(1150,261),(1200,268)]
BOT=[(600,605),(700,593),(800,575),(900,557),(1000,527),(1050,515),(1150,479),(1190,467)]
for u,v in TOP+BOT: dot(u2x(u), 2.90+(vref(u)-v)/PXM, (255,120,0))
for x,z in [(9.170,3.88),(11.488,3.819)]: dot(x,z,(255,255,0),7)
dr.text((10,10),"red = side-on photo: pylon fairing bottom + tail outline   orange = photo nacelle top/bottom   (photo scaled by the wing chord: LE u810=STA 9.170, TE u1617=11.488)",fill=(0,0,0),font=FONT)
r.save(S+'render_pts.jpg',quality=90)
# ---------- sheet
a=Image.open(S+'photo_lines.jpg'); b=Image.open(S+'render_pts.jpg'); b=b.resize((a.size[0],int(b.size[1]*a.size[0]/b.size[0])),Image.LANCZOS)
sheet=Image.new('RGB',(a.size[0],a.size[1]+b.size[1]+8),(255,255,255)); sheet.paste(a,(0,0)); sheet.paste(b,(0,a.size[1]+8)); sheet.save(S+'sheet.jpg',quality=88)
print(a.size,b.size)
