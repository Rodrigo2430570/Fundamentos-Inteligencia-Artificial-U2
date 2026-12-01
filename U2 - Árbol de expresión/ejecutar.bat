@echo off
setlocal
pushd "%~dp0"
python -B main.py
if errorlevel 1 pause
popd
