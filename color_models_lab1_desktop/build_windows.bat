@echo off
setlocal
cd /d "%~dp0"
py -3.11 -c "import platform, struct, sys; sys.exit(0 if platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P') == 8 else 1)"
if errorlevel 1 exit /b 1
py -3.11 -m pip install -r requirements.txt "pyinstaller>=6.16,<7"
if errorlevel 1 exit /b 1
py -3.11 -m PyInstaller --noconfirm --clean --onefile --windowed --name ColorModelsLab1  run.py
exit /b %errorlevel%
