@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\fintop
if not exist %O% mkdir %O%
del %O%\ft.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\_stage\fintop\fintop_build.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %O%\ft_r1.blend 0.14 > %O%\log_ft.txt 2>&1
echo DONE > %O%\ft.done
