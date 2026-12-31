@echo off
rem DO328JET v1.99GH (the author 2026-11-21 "Deploy"): finish the HP air-start cart candidate (asu r1b) -> swap-ready file + fingerprints.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\gse
set FP=C:\dev\do328jet\tools\cabpm\fp.py
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\asu
set O=D:\do328_work\ghmain
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b %MAIN% --python %T%\img_paths.py -- %C%\main_image_paths.json > %O%\log_img.txt 2>&1
%BL% -b %C%\DO328JET_Exterior_asu.blend --python %T%\asu_finish.py -- %MAIN% %O%\DO328JET_Exterior_gh_new.blend dff5e8fc %C%\asu_build_log.json %C%\main_image_paths.json > %O%\log_finish.txt 2>&1
%BL% -b %MAIN% --python %FP% -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_gh_new.blend --python %FP% -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
