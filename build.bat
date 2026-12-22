@echo off
cd /d %~dp0
py -m pip install --upgrade pip
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all pyttsx3 --hidden-import=pyttsx3.drivers.sapi5 --hidden-import=win32com.client --name DijitalDuvarSaati main.py
echo.
echo EXE dosyasi dist\DijitalDuvarSaati.exe konumunda.
pause
