@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\v199_build_r1b.py -- D:\do328_work\v199\v199_r1.blend D:\do328_work\v199\v199_r1.json > D:\do328_work\v199\log_r1.txt 2>&1
