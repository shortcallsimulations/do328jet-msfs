@echo off
rem mesh-health P3 (background; the main is never saved): mh_p12.blend -> mh_p123.blend
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\mhfix
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=D:\do328_work\mhfix
del %O%\p3.done 2>nul
%BL% -b %O%\mh_p12.blend --python %T%\mhfix_p3.py -- %M% %O%\mh_p123.blend > %O%\log_p3.txt 2>&1
echo DONE > %O%\p3.done
