@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set S=C:\dev\do328jet\_stage\fintop
del %S%\v.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %S%\ft_view.py -- %S%\before > %S%\log_vb.txt 2>&1
%BL% -b D:\do328_work\fintop\ft_r1.blend --python %S%\ft_view.py -- %S%\after > %S%\log_va.txt 2>&1
echo DONE > %S%\v.done
