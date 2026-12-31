@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\ext3
set A=C:\dev\do328jet\blender\tools\ck\audit\ext_audit.py
set S=C:\dev\do328jet\_stage\ext3
set LOG=D:\do328_work\ext3\seals_r1.log
echo start > %LOG%
%BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %T%\fix_seals_r1.py -- save D:\do328_work\ext3\seals_candidate_r1.blend D:\do328_work\ext3\seals_r1_save.json >> %LOG% 2>&1
echo SAVED >> %LOG%
start "" /b %BL% -b D:\do328_work\ext2\base_b6aa3e18.blend --factory-startup --python %A% -- %S%\audit_base all > D:\do328_work\ext3\audit_base.log 2>&1
%BL% -b D:\do328_work\ext3\seals_candidate_r1.blend --factory-startup --python %A% -- %S%\audit_seals1 all > D:\do328_work\ext3\audit_seals1.log 2>&1
%BL% -b D:\do328_work\ext3\seals_candidate_r1.blend --factory-startup --python %T%\slice_doors.py -- %T%\slices_doors.json %S%\slices_seals1.json >> %LOG% 2>&1
echo ALLDONE >> %LOG%
