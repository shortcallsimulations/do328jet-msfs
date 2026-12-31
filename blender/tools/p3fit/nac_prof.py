# photo 3 (side-on) nacelle afterbody silhouette, scaled by the wing chord (341 px/m at BL ~3.6; STA from LE u 810 / TE u 1617)
import numpy as np
exec(open('/home/claude/do328/eng_geom.py').read())
U_LE,U_TE=810.0,1617.0; SC=341.0
def u2x(u): return 9.170+(u-U_LE)*(11.488-9.170)/(U_TE-U_LE)
def vax(u): return 365.0-0.028*(u-1200.0)          # nacelle axis (WL 2.90) in the image: exit-ring centre + window-row slope
TOP=[(600,209),(700,209),(750,211),(800,214),(850,218),(900,223),(950,230),(1000,238),(1050,247),(1100,255),(1150,261),(1200,268)]
BOT=[(600,605),(700,593),(800,575),(900,557),(1000,527),(1050,515),(1150,479),(1190,467),(1200,457)]
if __name__=="__main__":
    print(" STA    r_top photo / model      ")
    for u,v in TOP:
        x=u2x(u); print("%.3f  %.3f  %.3f"%(x,(vax(u)-v)/SC, r_oml(x,0.0)))
    print(" STA    r_bot photo / model")
    for u,v in BOT:
        x=u2x(u); print("%.3f  %.3f  %.3f"%(x,(v-vax(u))/SC, r_oml(x,math.pi)))
