@echo off
REM Chay bo kiem tra tu dong (AI gia lap, khong ton luot). Ket qua day du ghi vao thu-tu-dong-ket-qua.txt.
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo.
echo   Dang chay 39 bai kiem tra, mat khoang 1-2 phut. Moi dong la mot bai xong...
echo.
.venv\Scripts\python -m unittest discover -s tests -v 2>&1 | powershell -NoProfile -Command "$input | Tee-Object -FilePath thu-tu-dong-ket-qua.txt | Select-String -Pattern ' \.\.\. |^Ran |^OK|^FAILED' | ForEach-Object { $_.Line }"
echo.
pause
