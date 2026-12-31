@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\handoff
set O=D:\do328_work\handoff_v153
if exist %O%\split.done del %O%\split.done
if exist %O%\DO328JET_ExteriorRef.blend del %O%\DO328JET_ExteriorRef.blend
if exist %O%\DO328JET_Interior_Handoff.blend del %O%\DO328JET_Interior_Handoff.blend
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %D%\handoff_split.py -- ext %O% > %O%\log_ext.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %D%\handoff_split.py -- int %O% C:\dev\do328jet\_stage\v153\exp153\DO328JET_Interior.gltf C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model\DO328JET_Interior.xml C:\dev\do328jet\blender\tools\ck\lod\xml_vis_emis.json > %O%\log_int.txt 2>&1
echo DONE > %O%\split.done
