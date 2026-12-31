@echo off
rem Main door r5: read-only geometry dump of the r4 candidate (doorway, door, stairs) for the cloud design work.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set R=C:\dev\do328jet\_stage\doorrig\r5
if not exist %R% mkdir %R%
del %R%\dump.done 2>nul
%BL% -b D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r4.blend --python %T%\r5_dump.py -- %R% > %R%\log_dump.txt 2>&1
echo DONE > %R%\dump.done
