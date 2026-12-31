@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\c.done del %W%\c.done
%BL% -b %W%\v153_b.blend --factory-startup --python %D%\sq_ext.py -- %W%\v153_c.blend %W%\v153_c.json > %W%\log_c.txt 2>&1
%BL% -b %W%\v153_c.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture C:\dev\do328jet\_stage\v153\ext3 c %D%\views_ext2.json all own > %W%\log_c_r.txt 2>&1
%BL% -b %W%\v153_c.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\ext3 cd %D%\views_sq2.json rhyd_ext,rline_ext look >> %W%\log_c_r.txt 2>&1
echo DONE > %W%\c.done
