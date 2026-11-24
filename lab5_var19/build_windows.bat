@echo off
setlocal
cd /d "%~dp0"
py -3.13 -c "import platform, struct, sys; sys.exit(0 if platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P') == 8 else 1)"
if errorlevel 1 exit /b 1
py -3.13 -m pip install -r requirements.txt "pyinstaller>=6.16,<7"
if errorlevel 1 exit /b 1
py -3.13 -m PyInstaller --noconfirm --clean --onefile --console --name Lab5_var19 --add-data "index.html:." --add-data "example.txt:." main.py
exit /b %errorlevel%
