@echo off
:wait
if not exist D:\do328_work\v153\gs.done (timeout /t 5 /nobreak > nul & goto wait)
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\v153\v153_g.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\gschk.py -- D:\do328_work\v153\gschk.json > D:\do328_work\v153\log_gschk.txt 2>&1
echo DONE > D:\do328_work\v153\gschk.done
