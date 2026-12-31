@echo off
rem P3/P4 survey renders on the final review copy mh_p1234m.blend (background, read only)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\_stage\mhfix\v34_final
if not exist %V% mkdir %V%
del %V%\v34f.done 2>nul
%BL% -b D:\do328_work\mhfix\mh_p1234m.blend --python C:\dev\do328jet\tools\mhfix\p34_survey.py -- C:\dev\do328jet\tools\mhfix\views_p34.json %V% > %V%\log.txt 2>&1
echo DONE > %V%\v34f.done
