@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext2
set M=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set O=C:\dev\do328jet\_stage\ext2\rend
echo start > D:\do328_work\ext2\canoe_rend_r1b.log
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %T%\fix_canoe_r1.py -- save D:\do328_work\ext2\canoe_candidate_r1.blend D:\do328_work\ext2\canoe_r1_save.json >> D:\do328_work\ext2\canoe_rend_r1b.log 2>&1
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %T%\texset_view.py -- %M% %O% cbefore2 %T%\views_canoe.json >> D:\do328_work\ext2\canoe_rend_r1b.log 2>&1
%BL% -b D:\do328_work\ext2\canoe_candidate_r1.blend --factory-startup --python %T%\texset_view.py -- %M% %O% cafter1b %T%\views_canoe.json >> D:\do328_work\ext2\canoe_rend_r1b.log 2>&1
echo ALLDONE >> D:\do328_work\ext2\canoe_rend_r1b.log
