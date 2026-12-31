@echo off
rem mesh-health P3 + P4 rebuild (mh_p12 -> mh_p123 -> mh_p1234), then the P3/P4 AFTER renders
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\mhfix
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=D:\do328_work\mhfix
set V=C:\dev\do328jet\_stage\mhfix
del %O%\p34.done 2>nul
%BL% -b %O%\mh_p12.blend --python %T%\mhfix_p3.py -- %M% %O%\mh_p123.blend > %O%\log_p3.txt 2>&1
%BL% -b %O%\mh_p123.blend --python %T%\mhfix_p4.py -- %M% %O%\mh_p1234.blend %O%\leg > %O%\log_p4.txt 2>&1
if exist %V%\v34_after rmdir /S /Q %V%\v34_after
mkdir %V%\v34_after
%BL% -b %O%\mh_p1234.blend --python %T%\p34_survey.py -- %T%\views_p34.json %V%\v34_after > %V%\v34_after\log.txt 2>&1
echo DONE > %O%\p34.done
