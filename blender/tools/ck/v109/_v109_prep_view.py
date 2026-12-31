# copy the v1.09 test export + textures into blender\_v109view\{model,texture} for _v109_view.py (plain file copies, nothing else)
import os, shutil, glob
B = r"C:\dev\do328jet\blender"; V = B + r"\_v109view"; T = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture"
os.makedirs(V + r"\model", exist_ok=True); os.makedirs(V + r"\texture", exist_ok=True)
for f in ('DO328JET_Exterior.gltf', 'DO328JET_Exterior.bin'): shutil.copyfile(B + r"\_export_v109test\\" + f, V + r"\model\\" + f)
for f in ('DO328_FUS_ALBD.PNG', 'DO328_FUS_COMP.PNG', 'DO328_WIPER_MASK.PNG'): shutil.copyfile(T + '\\' + f, V + r"\texture\\" + f)
shutil.copyfile(r"C:\dev\do328jet_tex\export\_preview_fus_r9b\FUSELAGE_normal_1001.png", V + r"\texture\DO328_FUS_NORM.PNG")   # OpenGL twin
for f in glob.glob(r"C:\dev\do328jet_tex\export\_final_wtn_r1\DO328_*.PNG"): shutil.copyfile(f, V + r"\texture\\" + os.path.basename(f))
print('PREP_DONE', sorted(os.listdir(V + r"\texture")))
