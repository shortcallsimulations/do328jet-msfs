@echo off
rem DO328JET door r7 DEPLOY (the author 2026-11-23 "You can deploy"): main image paths -> finish the r7 candidate -> fingerprints main / new.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set FP=C:\dev\do328jet\tools\cabpm\fp.py
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\doorrig
set O=D:\do328_work\doorrigmain
set S=C:\dev\do328jet\_stage\doorrig
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b %MAIN% --python C:\dev\do328jet\tools\gse\img_paths.py -- %O%\main_image_paths.json > %O%\log_img.txt 2>&1
%BL% -b %C%\DO328JET_Exterior_doorrig_r7.blend --python %T%\r7_finish.py -- %MAIN% %O%\DO328JET_Exterior_doorrig_r7_new.blend f56a69ae %S%\r7\r7_build_log.json %S%\r4\doorrig_build_log.json %C%\DO328JET_Exterior_doorrig_r4.blend %O%\main_image_paths.json > %O%\log_finish.txt 2>&1
%BL% -b %MAIN% --python %FP% -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_doorrig_r7_new.blend --python %FP% -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
