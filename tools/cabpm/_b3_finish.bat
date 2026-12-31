@echo off
rem DO328JET cabin B3 r1 finish + fingerprints (2026-11-20, the author "You can deploy").  Read only on the main.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\cab_b3m2
set O=D:\do328_work\cabb3main
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b %C%\DO328JET_Exterior_cabB3.blend --python %T%\cab_b3_finish.py -- %MAIN% %O%\DO328JET_Exterior_cabB3_new.blend 666b2fc1 %C%\b3_build_log.json %C%\main_image_paths.json > %O%\log_finish.txt 2>&1
%BL% -b %MAIN% --python %T%\fp.py -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB3_new.blend --python %T%\fp.py -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
