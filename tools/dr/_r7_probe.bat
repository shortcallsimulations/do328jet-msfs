@echo off
rem read-only probe of the r7 candidate (stairs / strut vs frame overlaps)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\_stage\doorrig\r7
%BL% -b D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r7.blend --python C:\dev\do328jet\tools\dr\r7_probe.py -- %R%\r7_probe.json > %R%\log_probe.txt 2>&1
echo DONE > %R%\probe.done
