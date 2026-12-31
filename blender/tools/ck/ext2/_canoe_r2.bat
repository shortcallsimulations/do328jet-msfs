@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext2
set M=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set O=C:\dev\do328jet\_stage\ext2\rend
set LOG=D:\do328_work\ext2\canoe_r2.log
echo start > %LOG%
%BL% -b D:\do328_work\ext2\canoe_candidate_r1.blend --factory-startup --python %T%\fix_canoe_aft_r1.py -- save D:\do328_work\ext2\canoe_candidate_r2.blend D:\do328_work\ext2\canoe_r2_save.json >> %LOG% 2>&1
%BL% -b D:\do328_work\ext2\canoe_candidate_r2.blend --factory-startup --python %T%\texset_view.py -- %M% %O% cafter2 %T%\views_canoe.json >> %LOG% 2>&1
echo ALLDONE >> %LOG%
