@echo off
rem DO328JET side framing r2: side pieces cut back to the flat panel outline (fit_r2.py) on fit_r1.blend + renders (incl. pano-matched views).  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sidefr
set S=C:\dev\do328jet\_stage\sidefr\rend2
if not exist %S% mkdir %S%
%BL% -b %W%\fit_r1.blend --factory-startup --python %CK%\sidefr\fit_r2.py -- %W%\fit_r2.blend %W%\fit_r2.json > %W%\log_fit2.txt 2>&1
%BL% -b %W%\fit_r2.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% fit2 %CK%\sidefr\views_sidefr2.json all own_int_simamb > %W%\log_r_fit2.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% now %CK%\sidefr\views_sidefr2.json pz_lh,pz_rh,pz_lh_up own_int_simamb > %W%\log_r_now2.txt 2>&1
echo DONE > %W%\fit2.done
