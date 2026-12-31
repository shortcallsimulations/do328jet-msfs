@echo off
rem GSE Painter meshes r2 (world space) from the UV r1 review copy (nothing saved) -> paint_r2
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set P=C:\dev\do328jet\_stage\gse_tex\paint_r2
if not exist %P% mkdir %P%
del %P%\fbx.done 2>nul
%BL% -b D:\do328_work\gse_tex\gse_uv_r1.blend --python C:\dev\do328jet\tools\gse\gse_painter_fbx.py -- %P% > %P%\log_fbx.txt 2>&1
echo DONE > %P%\fbx.done
