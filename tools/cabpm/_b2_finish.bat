@echo off
rem DO328JET cabin B2 r1 (seats) finish + fingerprints (2026-11-20, the author "Keep the panel and deploy").  Read only on the main.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\cab_b2
set O=D:\do328_work\cabb2main
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b %C%\DO328JET_Exterior_cabB2.blend --python %T%\cab_b2_finish.py -- %MAIN% %O%\DO328JET_Exterior_cabB2_new.blend 84f6d98a %C%\b2_build_log.json %C%\main_image_paths.json > %O%\log_finish.txt 2>&1
%BL% -b %MAIN% --python %T%\fp.py -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB2_new.blend --python %T%\fp.py -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
