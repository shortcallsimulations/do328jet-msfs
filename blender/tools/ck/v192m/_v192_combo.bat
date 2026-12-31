@echo off
rem DO328JET v1.92 combined main (the author 2026-11-18 "Deploy all"): chrono r2 -> boot r1d -> cargo r1b -> finish.  The main is never saved.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set TB=C:\dev\do328jet\blender\tools\ck\v192b
set TG=C:\dev\do328jet\blender\tools\ck\v192g
set TM=C:\dev\do328jet\blender\tools\ck\v192m
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C1=D:\do328_work\chrono1
set W=D:\do328_work\v192main
if not exist %W% mkdir %W%
if exist %W%\run.done del %W%\run.done
%BL% -b %C1%\chrono_r2.blend --python %TB%\boot_uv_build.py -- %W%\combo_b.blend %W%\combo_b_report.json > %W%\log_b.txt 2>&1
if not exist %W%\combo_b.blend goto fail
%BL% -b %W%\combo_b.blend --python %TG%\cargo_build.py -- %W%\combo_c.blend %W%\combo_c_report.json > %W%\log_c.txt 2>&1
if not exist %W%\combo_c.blend goto fail
%BL% -b %W%\combo_c.blend --python %TM%\v192_finish.py -- %MAIN% %W%\DO328JET_Exterior_v192_new.blend 69ea8fb0 %C1%\chrono_r2_report.json %W%\combo_b_report.json %W%\combo_c_report.json > %W%\log_finish.txt 2>&1
echo OK > %W%\run.done
goto end
:fail
echo FAIL > %W%\run.done
:end
