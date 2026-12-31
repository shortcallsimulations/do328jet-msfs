@echo off
rem v1.99b: build (background on the main, never saved) -> finish -> the v1.99 export chain on the candidate
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\v199b
set W=D:\do328_work\v199b
if not exist %W% mkdir %W%
if exist %W%\all.done del %W%\all.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\v199b_build.py -- %W%\v199b_r1.blend %W%\v199b_r1.json > %W%\log_r1.txt 2>&1
if not exist %W%\v199b_r1.blend goto end
if not exist D:\do328_work\v199bmain mkdir D:\do328_work\v199bmain
%BL% -b %W%\v199b_r1.blend --python %T%\v199b_finish.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend D:\do328_work\v199bmain\DO328JET_Exterior_v199b_new.blend 974f0132 %W%\v199b_r1.json > %W%\log_finish.txt 2>&1
if not exist D:\do328_work\v199bmain\DO328JET_Exterior_v199b_new.blend goto end
call C:\dev\do328jet\_stage\v199b\_v199b_export.bat
:end
echo DONE > %W%\all.done
