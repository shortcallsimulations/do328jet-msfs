@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext3
set S=C:\dev\do328jet\_stage\ext3
set M=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set TV=C:\dev\do328jet\blender\tools\ck\ext2\texset_view.py
set LOG=D:\do328_work\ext3\seals_rend_r1d.log
echo start > %LOG%
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %TV% -- %M% %S%\rend ibefore %T%\views_seals.json all own+int >> %LOG% 2>&1
%BL% -b D:\do328_work\ext3\seals_candidate_r1d.blend --factory-startup --python %TV% -- %M% %S%\rend iafter1d %T%\views_seals.json all own+int >> %LOG% 2>&1
echo ALLDONE >> %LOG%
