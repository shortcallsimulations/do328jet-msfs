@echo off
rem DO328JET stair cap UV fix (v1.99DR follow-up): build on the main (read only) -> swap-ready copy -> fingerprints main / new.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set FP=C:\dev\do328jet\tools\cabpm\fp.py
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=D:\do328_work\capfix
if not exist %O% mkdir %O%
del %O%\cf.done 2>nul
%BL% -b %MAIN% --python C:\dev\do328jet\tools\dr\capfix_build.py -- %O%\DO328JET_Exterior_capfix_new.blend %O%\capfix_log.json > %O%\log_build.txt 2>&1
%BL% -b %MAIN% --python %FP% -- %O%\fp_main.json > %O%\log_fp_main.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_capfix_new.blend --python %FP% -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\cf.done
