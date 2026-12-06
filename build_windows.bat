@echo off
setlocal
py -3.11 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
set PYTHONPATH=src
pyinstaller --noconfirm --clean --windowed --name "EGO VOX" --collect-all PySide6 --collect-all soundfile run_ego_vox.py
if errorlevel 1 exit /b 1
echo Build tamamlandi: dist\EGO VOX\EGO VOX.exe
endlocal
