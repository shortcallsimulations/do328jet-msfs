@echo off
rem P4 build on the P3 copy, then the P3/P4 AFTER renders (mh_p1234)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\mhfix
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=D:\do328_work\mhfix
set V=C:\dev\do328jet\_stage\mhfix
del %O%\p4.done 2>nul
del %V%\v34b.done 2>nul
%BL% -b %O%\mh_p123.blend --python %T%\mhfix_p4.py -- %M% %O%\mh_p1234.blend %O%\leg > %O%\log_p4.txt 2>&1
echo DONE > %O%\p4.done
if not exist %V%\v34_after mkdir %V%\v34_after
%BL% -b %O%\mh_p1234.blend --python %T%\p34_survey.py -- %T%\views_p34.json %V%\v34_after > %V%\v34_after\log.txt 2>&1
echo DONE > %V%\v34b.done
