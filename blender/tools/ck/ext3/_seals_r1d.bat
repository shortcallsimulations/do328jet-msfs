@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext3
set A=C:\dev\do328jet\blender\tools\ck\audit\ext_audit.py
set S=C:\dev\do328jet\_stage\ext3
set LOG=D:\do328_work\ext3\seals_r1d.log
echo start > %LOG%
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %T%\fix_seals_r1.py -- save D:\do328_work\ext3\seals_candidate_r1d.blend D:\do328_work\ext3\seals_r1d_save.json >> %LOG% 2>&1
echo SAVED >> %LOG%
%BL% -b D:\do328_work\ext3\seals_candidate_r1d.blend --factory-startup --python %A% -- %S%\audit_seals1d all > D:\do328_work\ext3\audit_seals1d.log 2>&1
%BL% -b D:\do328_work\ext3\seals_candidate_r1d.blend --factory-startup --python %T%\slice_doors.py -- %T%\slices_doors.json %S%\slices_seals1d.json >> %LOG% 2>&1
set M=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set TV=C:\dev\do328jet\blender\tools\ck\ext2\texset_view.py
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %TV% -- %M% %S%\rend sbefore %T%\views_seals.json all own >> %LOG% 2>&1
%BL% -b D:\do328_work\ext3\seals_candidate_r1d.blend --factory-startup --python %TV% -- %M% %S%\rend safter1d %T%\views_seals.json all own >> %LOG% 2>&1
echo ALLDONE >> %LOG%
