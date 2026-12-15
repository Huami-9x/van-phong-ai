@echo off
REM Thu cac cho "can thu" voi Claude va agy that, trong mot du an tam (thu-cli-tam). Ton khoang 5-8 luot AI.
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
.venv\Scripts\python tests\thu_cli_that.py
echo.
echo   Ket qua nam trong thu-cli-that-ket-qua.txt
pause
