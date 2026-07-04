@echo off
setlocal
set "SCRIPT_DIR=%~dp0"

echo Installing Windows build requirements with Python 3.11...
py -3.11 -m pip install pygame pyinstaller
if errorlevel 1 goto :error

echo.
echo Building the ALife graphical executable...
py -3.11 "%SCRIPT_DIR%build_exe.py"
if errorlevel 1 goto :error

echo.
echo Build complete. Test executables\windows\ALife.exe before submission.
exit /b 0

:error
echo.
echo Windows build failed. Review the error above.
exit /b 1
