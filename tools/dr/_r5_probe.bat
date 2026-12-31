@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\_stage\doorrig\r5
del %R%\probe.done 2>nul
%BL% -b D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r5.blend --python C:\dev\do328jet\tools\dr\r5_probe.py -- %R%\probe_ls.json DOOR_MainStructure_L DOOR_MainStairs_L 0,10,16,18 > %R%\log_probe.txt 2>&1
echo DONE > %R%\probe.done
