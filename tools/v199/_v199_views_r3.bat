@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b D:\do328_work\v199\v199_r1e.blend --python C:\dev\do328jet\tools\v199\v199_views_c.py -- D:\do328_work\v199\views after 48 side_outbd,front_low,pyl_outbd,pyl_marks,tube_close,blade_close > D:\do328_work\v199\log_views_after3.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\v199_views_c.py -- D:\do328_work\v199\views before 48 side_outbd,front_low,pyl_outbd,pyl_marks,tube_close,blade_close > D:\do328_work\v199\log_views_before3.txt 2>&1
echo done > D:\do328_work\v199\views\_all3.done
