@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if exist D:\do328_work\gbe\_dbg.done del D:\do328_work\gbe\_dbg.done
%BL% -b D:\do328_work\gbe\gbe_review_r1.blend --python C:\dev\do328jet\blender\tools\gbe\_pack_dbg.py -- D:\do328_work\gbe\pack_dbg.json > D:\do328_work\gbe\_dbg_log.txt 2>&1
echo DONE > D:\do328_work\gbe\_dbg.done
