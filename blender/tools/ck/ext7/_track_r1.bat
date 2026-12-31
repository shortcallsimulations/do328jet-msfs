@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext7
set M=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set TV=C:\dev\do328jet\blender\tools\ck\ext2\texset_view.py
set O=C:\dev\do328jet\_stage\ext7\rend
set LOG=D:\do328_work\ext7\track_r1.log
if not exist D:\do328_work\ext7 mkdir D:\do328_work\ext7
if not exist %O% mkdir %O%
echo start > %LOG%
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %T%\fix_flaptrack_r1.py -- save D:\do328_work\ext7\track_candidate_r1.blend D:\do328_work\ext7\track_r1_save.json >> %LOG% 2>&1
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %TV% -- %M% %O% tbefore %T%\views_track.json all own >> %LOG% 2>&1
%BL% -b D:\do328_work\ext7\track_candidate_r1.blend --factory-startup --python %TV% -- %M% %O% tafter1 %T%\views_track.json all own >> %LOG% 2>&1
%BL% -b D:\do328_work\ext7\track_candidate_r1.blend --factory-startup --python %TV% -- %M% %O% tafter1f20 %T%\views_track.json rh_track_close,rh_track_below own+flap20 >> %LOG% 2>&1
%BL% -b D:\do328_work\ext7\track_candidate_r1.blend --factory-startup --python %TV% -- %M% %O% tafter1f32 %T%\views_track.json rh_track_close,rh_track_below own+flap32 >> %LOG% 2>&1
echo ALLDONE >> %LOG%
