@echo off
rem mesh-health P1 then P2 (background; the main is never saved): main -> mh_p1.blend -> mh_p12.blend
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\mhfix
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=D:\do328_work\mhfix
if not exist %O% mkdir %O%
del %O%\p12.done 2>nul
%BL% -b %M% --python %T%\mhfix_p1.py -- %M% %O%\mh_p1.blend > %O%\log_p1.txt 2>&1
%BL% -b %O%\mh_p1.blend --python %T%\mhfix_p2.py -- %M% %O%\mh_p12.blend > %O%\log_p2.txt 2>&1
echo DONE > %O%\p12.done
