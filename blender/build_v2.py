# DO328JET blockout v2: pylons, wing-root fillets, LE root gloves, MLG sponsons, landing gear, ventral strakes
import bpy, math
exec(open(r"C:\dev\do328jet\blender\blender_lib.py", encoding="utf-8").read())
GREY=(0.82,0.83,0.86,1); DARK=(0.05,0.05,0.06,1); GEARC=(0.55,0.56,0.58,1); TYRE=(0.03,0.03,0.03,1)
C_FUS=get_coll("EXT_Fuselage"); C_WING=get_coll("EXT_Wing"); C_NAC=get_coll("EXT_Nacelles")
C_GEAR=get_coll("EXT_Gear"); C_EMP=get_coll("EXT_Empennage")
def mirror_world(ob):
    md=ob.modifiers.new("Mirror","MIRROR"); md.use_axis[0]=True; return ob
def ring_super(xc, zc, w, h, n=24, e=2.5):
    pts=[]
    for k in range(n):
        th=2*math.pi*k/n; c=math.cos(th); s=math.sin(th)
        pts.append((xc+w*math.copysign(abs(s)**(2/e),s), zc+h*math.copysign(abs(c)**(2/e),c)))
    return pts
# (engine pylons: build_engine.py)
# (wing-root under-wing fillet replaced by the vertical-wall wing box in FUS_Dorsal, build_fus.py)
for _n in ("FUS_Sponson","FUS_WingRootFillet"):
    _o=bpy.data.objects.get(_n)
    if _o: bpy.data.objects.remove(_o, do_unlink=True)
# (LE root extension removed for now - to be modelled by hand in the detail pass)
_o=bpy.data.objects.get("WING_RootGlove")
if _o: bpy.data.objects.remove(_o, do_unlink=True)
# ---------------- BELLY / MAIN-GEAR FAIRING : one continuous shape (per head-on photo) ----------------
# v6 (Flight Controls p27-4 vector side + top views, Structures fig. 'MLG fairing'):
#   keel 0.31 m below the fuselage bottom (was 0.26), flat from STA 10.04 to 11.09, S-shaped run-in from 7.87
#   and run-out to 13.70 (side view); in plan the sponson stays inside the fuselage width (BL 1.2) ahead of the
#   wing LE, is BL 1.38 at the TE (11.49) and back to BL 1.20 by 12.52 (top view).  The keel (depth) and the
#   flanks (width) therefore follow separate fullness laws; the top crease still starts ~7.8 and is gone by
#   ~13.55, ahead of the galley service door (photos: D-BGAQ, N-reg JET, OE-LJR).
exec(open(r"C:\dev\do328jet\blender\fairing_geom.py", encoding="utf-8").read())   # dense spline section (shared with build_mlg.py)
ys=sorted(set([round(F_START+0.02*i,4) for i in range(10)]+[round(F_START+0.2+0.05*i,4) for i in range(17)]
              +[round(F_START+1.05+0.1*i,4) for i in range(int((F_END-F_START-1.05)/0.1)+1)]+[F_END]))
v,f=loft_ring(ys, belly_ring)   # open ends (they sit under the skin); end caps were bending the smooth normals into a visible lip
ob=new_mesh_obj("FUS_BellyFairing", C_FUS, v, f, mirror=False); set_mat(ob,"M_Blockout",GREY)
# ---------------- GEAR PRIMITIVES ----------------
from mathutils import Vector, Matrix
def cyl(name, p0, p1, r, n=16, coll=C_GEAR, mat=("M_Gear",GEARC), mirror=True):
    p0=Vector(p0); p1=Vector(p1); d=(p1-p0); L=d.length; z=d.normalized()
    xax=z.orthogonal().normalized(); yax=z.cross(xax)
    verts=[]; faces=[]
    for end in (p0,p1):
        for k in range(n):
            a=2*math.pi*k/n; verts.append(tuple(end+r*(math.cos(a)*xax+math.sin(a)*yax)))
    for k in range(n):
        k2=(k+1)%n; faces.append((k,k2,n+k2,n+k))
    faces.append(tuple(reversed(range(n)))); faces.append(tuple(range(n,2*n)))
    ob=new_mesh_obj(name, coll, verts, faces, mirror=False, smooth=True)
    if mirror: mirror_world(ob)
    set_mat(ob,*mat); return ob
def wheel(name, centre, dia, width, rim_dia, n=36, m=14, mirror=True):
    cx,cy,cz=centre; R=dia/2; Rr=rim_dia/2; verts=[]; faces=[]
    prof=[]
    for j in range(m+1):
        t=-math.pi/2+math.pi*j/m
        rr=Rr+(R-Rr)*(0.35+0.65*max(math.cos(t),0.0)**0.6)
        ww=(width/2)*math.sin(t)
        prof.append((rr,ww))
    for (rr,ww) in prof:
        for k in range(n):
            a=2*math.pi*k/n; verts.append((cx+ww, cy+rr*math.cos(a), cz+rr*math.sin(a)))
    for j in range(m):
        for k in range(n):
            a=j*n+k; b=j*n+(k+1)%n; c=(j+1)*n+(k+1)%n; d=(j+1)*n+k; faces.append((a,b,c,d))
    faces.append(tuple(range(n))); faces.append(tuple(reversed(range(m*n,(m+1)*n))))
    ob=new_mesh_obj(name, C_GEAR, verts, faces, mirror=False, smooth=True)
    if mirror: mirror_world(ob)
    set_mat(ob,"M_Tyre",TYRE); return ob
# ---- MLG: detailed main gear, bay and doors are built by build_mlg.py (run after build_cuts.py) ----
for _n in ('GEAR_MLG_Wheel1','GEAR_MLG_Wheel2','GEAR_MLG_Axle','GEAR_MLG_Leg','GEAR_MLG_TrailingArm','GEAR_MLG_Shock','GEAR_MLG_SideStrut','GEAR_MLG_Door'):
    _o=bpy.data.objects.get(_n)
    if _o: bpy.data.objects.remove(_o, do_unlink=True)
# MLG door (curved plate hinged at sponson outer lower edge, hanging open)
def door_plate(name, y0, y1, pts_xz, thick=0.015):
    verts=[]; faces=[]; n=len(pts_xz)
    for y in (y0,y1):
        for (x,z) in pts_xz: verts.append((x,y,z))
    for k in range(n-1): faces.append((k,k+1,n+k+1,n+k))
    ob=new_mesh_obj(name, C_GEAR, verts, faces, mirror=False, smooth=True)
    mirror_world(ob); sol=ob.modifiers.new("Thick","SOLIDIFY"); sol.thickness=thick
    set_mat(ob,"M_Blockout",GREY); return ob
# ---- NLG: detailed nose gear, bay and doors are built by build_nlg.py (run after build_mlg.py) ----
for _n in ('GEAR_NLG_Wheel','GEAR_NLG_Axle','GEAR_NLG_Leg','GEAR_NLG_Fork','GEAR_NLG_DragStrut','GEAR_NLG_Door'):
    _o=bpy.data.objects.get(_n)
    if _o: bpy.data.objects.remove(_o, do_unlink=True)
# ---------------- VENTRAL STRAKES: now built by build_emp.py (v8, Flight Controls side view) ----------------
_o=bpy.data.objects.get("EMP_VentralStrake")
if _o: bpy.data.objects.remove(_o, do_unlink=True)
bpy.ops.wm.save_mainfile()
result={"ok":True}
