@echo off
setlocal
cd /d "%~dp0"
echo === Install deps ===
py -3 -m pip install -r requirements.txt
echo === Train hybrid model ===
py -3 main.py train
echo === Run English+Indic India demo ===
py -3 main.py demo
echo === Done ===
pause
