@echo off
rem v1.99GT main candidate: GSE UV r2 review copy + stair cap fix -> swap-ready copy, then fingerprints (tools\cabpm\fp.py) of the new file
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\gsetex_main
if not exist %O% mkdir %O%
del %O%\fin.done 2>nul
%BL% -b D:\do328_work\gse_tex\gse_uv_r2.blend --python C:\dev\do328jet\tools\gse\gsetex_finish.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %O%\DO328JET_Exterior_gsetex_new.blend %O%\finish_log.json > %O%\log_finish.txt 2>&1
if exist %O%\DO328JET_Exterior_gsetex_new.blend %BL% -b %O%\DO328JET_Exterior_gsetex_new.blend --python C:\dev\do328jet\tools\cabpm\fp.py -- %O%\fp_new.json > %O%\log_fp_new.txt 2>&1
echo DONE > %O%\fin.done
