@echo off
REM Gera "dist\Username Sniper.exe" (precisa do PyInstaller: pip install pyinstaller)
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "Username Sniper" ^
  --icon "assets\icon.ico" ^
  --add-data "words;words" ^
  --add-data "assets;assets" ^
  --collect-data customtkinter ^
  sniper_dashboard.py
