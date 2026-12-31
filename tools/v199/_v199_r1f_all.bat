@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\v199_build_r1f.py -- D:\do328_work\v199\v199_r1f.blend D:\do328_work\v199\v199_r1f.json > D:\do328_work\v199\log_r1f.txt 2>&1
if not exist D:\do328_work\v199\v199_r1f.blend goto end
%BL% -b D:\do328_work\v199\v199_r1f.blend --python C:\dev\do328jet\tools\v199\v199_views_c.py -- D:\do328_work\v199\views after 48 cabin09,cabin13,side_outbd,front_low,blade_close > D:\do328_work\v199\log_views_r1f.txt 2>&1
echo done > D:\do328_work\v199\views\_r1f.done
if exist D:\do328_work\v199main\DO328JET_Exterior_v199_new.blend del D:\do328_work\v199main\DO328JET_Exterior_v199_new.blend
if exist D:\do328_work\v199main\DO328JET_Exterior_v199_new.blend.json del D:\do328_work\v199main\DO328JET_Exterior_v199_new.blend.json
%BL% -b D:\do328_work\v199\v199_r1f.blend --python C:\dev\do328jet\tools\v199\v199_finish_c.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend D:\do328_work\v199main\DO328JET_Exterior_v199_new.blend 2d24f114 D:\do328_work\v199\v199_r1f.json > D:\do328_work\v199\log_finish_r1f.txt 2>&1
if not exist D:\do328_work\v199main\DO328JET_Exterior_v199_new.blend goto end
call C:\dev\do328jet\_stage\v199\_v199_export.bat
:end
