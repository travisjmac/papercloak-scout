@echo off
setlocal
py -3 "%~dp0compass.py" %*
if errorlevel 9009 python "%~dp0compass.py" %*
