@echo off
cd /d %~dp0
py -m pip install --upgrade pip
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name DijitalDuvarSaati main.py
echo.
echo EXE dosyasi dist\DijitalDuvarSaati.exe konumunda.
pause
