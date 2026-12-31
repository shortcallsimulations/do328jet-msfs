@echo off
rem Photo match 2 (the author's side-on 328-100 photo): camera solved from the fuselage only (cloud pm2/solve2.py); main (v1.99GH) and re-rig r3 renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set R=C:\dev\do328jet\_stage\doorrig\pm2
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
if not exist %R% mkdir %R%
del %R%\pm2.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\pm_render_r4.py -- %T%\pm2_cam.json %R%\main %TEX% > %R%\log_main.txt 2>&1
%BL% -b D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r3.blend --python %T%\pm_render_r4.py -- %T%\pm2_cam.json %R%\r3 %TEX% > %R%\log_r3.txt 2>&1
echo DONE > %R%\pm2.done
