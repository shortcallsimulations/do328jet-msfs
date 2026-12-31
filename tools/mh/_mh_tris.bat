@echo off
rem mesh health sweep - triangle budget per object (background, read only)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\mh
del %O%\tris.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\mh\mh_tris.py -- %O%\tris_out.json > %O%\log_tris.txt 2>&1
echo DONE > %O%\tris.done
