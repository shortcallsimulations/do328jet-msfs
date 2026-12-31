@echo off
rem P4 finish (atlas to repo tex\ltx, M_MHLeg wired) -> mh_p1234m.blend, then EEVEE close-ups before (main) / after
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\mhfix
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=D:\do328_work\mhfix
set V=C:\dev\do328jet\_stage\mhfix
del %O%\p4m.done 2>nul
%BL% -b %O%\mh_p1234.blend --python %T%\mhfix_p4mat.py -- %M% %O%\mh_p1234m.blend %O%\leg\DO328_MH_LEG.PNG %V%\p4prev > %O%\log_p4m.txt 2>&1
%BL% -b %M% --python %T%\p4_prev.py -- %V%\p4prev\before > %V%\log_p4prev_b.txt 2>&1
%BL% -b %O%\mh_p1234m.blend --python %T%\p4_prev.py -- %V%\p4prev\after > %V%\log_p4prev_a.txt 2>&1
echo DONE > %O%\p4m.done
