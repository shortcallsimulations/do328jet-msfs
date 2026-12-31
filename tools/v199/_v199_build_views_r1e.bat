@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\v199_build_r1e.py -- D:\do328_work\v199\v199_r1e.blend D:\do328_work\v199\v199_r1e.json > D:\do328_work\v199\log_r1e.txt 2>&1
if not exist D:\do328_work\v199\v199_r1e.blend goto end
%BL% -b D:\do328_work\v199\v199_r1e.blend --python C:\dev\do328jet\tools\v199\v199_views_b.py -- D:\do328_work\v199\views after 48 > D:\do328_work\v199\log_views_after.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\v199_views_b.py -- D:\do328_work\v199\views before 48 side_outbd,front_low,pyl_outbd,tube_close,blade_close > D:\do328_work\v199\log_views_before2.txt 2>&1
:end
echo done > D:\do328_work\v199\views\_all.done
