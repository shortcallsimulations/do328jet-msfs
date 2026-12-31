@echo off
rem DO328JET cabin B4 r3 finish + fingerprints (2026-11-20, the author "Deploy").  Read only on the main.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\cab_b4
set O=D:\do328_work\cabb4main
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b %C%\DO328JET_Exterior_cabB4.blend --python %T%\cab_b4_finish.py -- %MAIN% %O%\DO328JET_Exterior_cabB4_new.blend ede3a76e %C%\b4_build_log.json %C%\main_image_paths.json > %O%\log_finish.txt 2>&1
%BL% -b %MAIN% --python %T%\fp.py -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB4_new.blend --python %T%\fp.py -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
