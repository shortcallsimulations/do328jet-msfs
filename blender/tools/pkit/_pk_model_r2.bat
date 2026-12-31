@echo off
rem paint-kit 3D model r2 (shell only, full detail; shared privately on request) from the deployed LOD00 exterior - v1.92 (2026-11-18)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\pkit
set AC=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet
set O=C:\dev\do328jet\_stage\paintkit_model_r2
set P=C:\dev\do328jet\_stage\paintkit_model_r2_previews
set TM=D:\do328_work\pk_tmp
if not exist %P% mkdir %P%
if exist %P%\pk_model.done del %P%\pk_model.done
%BL% -b --factory-startup --python %T%\pk_model_build.py -- %AC%\model\DO328JET_Exterior.gltf %AC%\texture %O% %P% %TM% DO328JET_PaintKit_Model_r2.zip > %P%\pk_model_build.log 2>&1
echo DONE > %P%\pk_model.done
