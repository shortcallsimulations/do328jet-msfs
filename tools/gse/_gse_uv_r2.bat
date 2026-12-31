@echo off
rem GSE texture set UV layout r2 (tube winding fix) (review copy on D:, main read only) + test-grid renders, then the Painter meshes + cloud dump
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\gse_tex
set S=C:\dev\do328jet\_stage\gse_tex\uv_r2
set P=C:\dev\do328jet\_stage\gse_tex\paint_r3
if not exist %O% mkdir %O%
if not exist %S% mkdir %S%
if not exist %P% mkdir %P%
del %S%\uv.done 2>nul
del %O%\gse_uv_r2.blend 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\gse\gse_uv_build.py -- %O%\gse_uv_r2.blend %S% > %S%\log_uv.txt 2>&1
copy /Y %O%\gse_uv_r2.blend.json %S%\gse_uv_r2.json > nul
if exist %O%\gse_uv_r2.blend %BL% -b %O%\gse_uv_r2.blend --python C:\dev\do328jet\tools\gse\gse_painter_fbx.py -- %P% > %P%\log_fbx.txt 2>&1
echo DONE > %S%\uv.done
