@echo off
rem mesh health sweep probe (background, read only) on the main
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\mh
if not exist %O% mkdir %O%
del %O%\probe.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\mh\mh_probe.py -- C:\dev\do328jet\tools\mh\probes.json C:\dev\do328jet\_stage\mh\probe_out.json > %O%\log_probe.txt 2>&1
echo DONE > %O%\probe.done
