@echo off
"%USERPROFILE%\AppData\Local\GitHubDesktop\app-3.6.7\resources\app\git\cmd\git.exe" -C "C:\dev\do328jet" -c http.postBuffer=524288000 push origin traffic-weather > "C:\dev\do328jet\blender\tools\ck\tl\_push_tl.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\tl\_push_tl_done.txt"
