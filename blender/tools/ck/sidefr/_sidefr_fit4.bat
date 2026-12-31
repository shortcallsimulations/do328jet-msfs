@echo off
rem DO328JET side framing r4: sill lip band (the author's D-CIRJ mark-up), variants A (r3 + band) and B (band + framing to his red line).  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sidefr
set S=C:\dev\do328jet\_stage\sidefr\rend4
if not exist %S% mkdir %S%
for %%V in (A B) do (
  %BL% -b %W%\fit_r1.blend --factory-startup --python %CK%\sidefr\fit_r4.py -- %W%\fit_r4%%V.blend %W%\fit_r4%%V.json %%V > %W%\log_fit4%%V.txt 2>&1
  %BL% -b %W%\fit_r4%%V.blend --factory-startup --python %CK%\sidefr\dump_cock.py -- C:\dev\do328jet\_stage\sidefr\dump\dump_fit4%%V.npz > %W%\log_dump_fit4%%V.txt 2>&1
  %BL% -b %W%\fit_r4%%V.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% fit4%%V %CK%\sidefr\views_sidefr2.json all own_int_simamb > %W%\log_r_fit4%%V.txt 2>&1
)
echo DONE > %W%\fit4.done
