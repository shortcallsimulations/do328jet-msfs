@echo off
rem Main door swing probe (read only): where the door / stairs touch the frame, jamb, sill and skin during the swing.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\_stage\doorrig\probe
if not exist %R% mkdir %R%
del %R%\probe.done 2>nul
%BL% -b D:\do328_work\doorrig\DO328JET_Exterior_doorrig.blend --python C:\dev\do328jet\tools\dr\door_probe.py -- %R%\probe_r2.json 16 56 1 > %R%\log_probe.txt 2>&1
echo DONE > %R%\probe.done
