@echo off
cd /d "%~dp0"
py -3.12 -m venv .desktop-build
if errorlevel 1 goto fail
".desktop-build\Scripts\python.exe" -m pip install -r requirements-desktop.txt
if errorlevel 1 goto fail
".desktop-build\Scripts\python.exe" build_desktop.py
if errorlevel 1 goto fail
echo.
echo The portable Windows ZIP is in dist.
pause
exit /b 0
:fail
echo.
echo Build failed. Review the error above.
pause
exit /b 1
