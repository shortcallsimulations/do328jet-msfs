@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext7
set M=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set TV=C:\dev\do328jet\blender\tools\ck\ext2\texset_view.py
set O=C:\dev\do328jet\_stage\ext7\rend
set LOG=D:\do328_work\ext7\slot_r2.log
echo start > %LOG%
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %T%\fix_flapslot_r2.py -- save D:\do328_work\ext7\slot_candidate_r2.blend D:\do328_work\ext7\slot_r2_save.json >> %LOG% 2>&1
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %TV% -- %M% %O% sbefore %T%\views_slot.json rh_slot_close,lh_slot_close own >> %LOG% 2>&1
%BL% -b D:\do328_work\ext7\slot_candidate_r2.blend --factory-startup --python %TV% -- %M% %O% safter2 %T%\views_slot.json all own >> %LOG% 2>&1
%BL% -b D:\do328_work\ext7\slot_candidate_r2.blend --factory-startup --python %TV% -- %M% %O% safter2f32 %T%\views_slot.json rh_slot_close,rh_track_close own+flap32 >> %LOG% 2>&1
echo ALLDONE >> %LOG%
