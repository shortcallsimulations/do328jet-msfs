@echo off
rem DO328JET GSE r2 (deploy build, the author 2026-11-21 "Deploy and you can change it"): build on the main (read only) -> finish -> fingerprints.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\gse
set FP=C:\dev\do328jet\tools\cabpm\fp.py
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\gse2
set O=D:\do328_work\gsemain
if not exist %C% mkdir %C%
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b %MAIN% --python %T%\gse_build.py -- %C%\DO328JET_Exterior_gse.blend %C%\gse_build_log.json > %C%\log_build.txt 2>&1
%BL% -b %MAIN% --python %T%\img_paths.py -- %C%\main_image_paths.json > %C%\log_img.txt 2>&1
%BL% -b %C%\DO328JET_Exterior_gse.blend --python %T%\gse_finish.py -- %MAIN% %O%\DO328JET_Exterior_gse_new.blend 1b0f68d7 %C%\gse_build_log.json %C%\main_image_paths.json > %O%\log_finish.txt 2>&1
%BL% -b %MAIN% --python %FP% -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_gse_new.blend --python %FP% -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
