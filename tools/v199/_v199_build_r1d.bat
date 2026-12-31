@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\v199_build_r1d.py -- D:\do328_work\v199\v199_r1d.blend D:\do328_work\v199\v199_r1d.json > D:\do328_work\v199\log_r1d.txt 2>&1
