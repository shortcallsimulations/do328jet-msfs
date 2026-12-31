@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\v199\fan_views.py -- C:\dev\do328jet\tools\v199\fan > D:\do328_work\v199\log_fan.txt 2>&1
