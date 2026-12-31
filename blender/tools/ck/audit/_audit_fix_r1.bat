@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\ck\audit\audit_fix_r1.py -- D:\do328_work\audit\audit_r1.blend > D:\do328_work\audit\_fix_log.txt 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\audit\audit_r1.blend --python C:\dev\do328jet\blender\tools\ck\audit\ext_audit_bl.py -- D:\do328_work\audit\ext_audit_after_r1.json > D:\do328_work\audit\_reaudit_log.txt 2>&1
echo DONE > D:\do328_work\audit\_fix.done
