# pylon aft fairing fit to photo 3 (LH side-on ground photo), camera cam_p3_free (exit 10.298 free solve)
exec(open('/home/claude/do328/tools/pyl/pyl_model.py').read())
from scipy.optimize import least_squares
c=json.load(open('/home/claude/do328/tools/pyl/cam_p3_free.json')); CAM3=(np.array(c['R']),np.array(c['C']),c['f'],c['k'][0],c['pp'])
# dark edge line under the aft pylon fairing (bottom), then the tail closure outline
EB=np.array([(1210,265),(1230,263),(1250,259),(1270,253),(1290,249),(1310,247),(1350,239),(1370,235),(1390,230),(1410,223),
             (1430,217),(1450,210),(1470,202),(1490,194),(1510,186),(1530,177),(1550,165),(1570,147),(1590,119),(1610,89),(1625,70)],float)
RAYS3=[pix_ray(CAM3,uv) for uv in EB]
Z0=ZE+r_oml(STA_EXIT,0.0)-0.012
class Pylon2(Pylon):
    def __init__(s, ws=1.0, **kw): super().__init__(**kw); s.ws=ws
def resid(pyl):
    r=[]
    for d in RAYS3:
        g,t=ray_min_G(pyl,CAM3[1],d,n=300); r.append(g*0.15*CAM3[2]/t)
    return np.array(r)
if __name__=="__main__":
    zb=[(10.50,3.262),(10.70,3.328),(10.95,3.431),(11.15,3.540),(11.30,3.632),(11.40,3.725)]
    pyl=Pylon2(zb_knots=zb, z_end=3.765, x_end=11.50, xw0=11.011, wL=0.438, p_aft=2.545,
               top_knots=[(11.20,3.86),(11.35,3.85),(11.46,3.83),(11.50,3.775)])
    print("cand shifted v11.2:",np.round(resid(pyl),1))
    zb_old=[(10.40,3.233),(10.70,3.328),(10.95,3.431),(11.15,3.540),(11.30,3.632),(11.40,3.725)]
    # where do the edge rays pass the pylon centre plane
    for uv,d in zip(EB,RAYS3):
        t=(BLE+0.10-CAM3[1][0])/d[0]; Q=CAM3[1]+t*d; print(uv, "at BL",round(Q[0],3),"STA %.3f WL %.3f"%(Q[1],Q[2]), " bot(x)=%.3f"%pyl.bot(Q[1]))
