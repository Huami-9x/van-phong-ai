@echo off
REM Cai dat Van phong AI (ban moi): moi truong Python, pywebview, thu vien giao dien, loi tat tren Desktop.
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
    echo.
    echo   Khong tim thay Python. Hay cai Python 3.11 tro len tu python.org roi chay lai.
    echo.
    pause
    exit /b 1
)
if not exist ".venv" (
    echo   Dang tao moi truong Python...
    python -m venv .venv
)
echo   Dang cai thu vien cua so (pywebview)...
.venv\Scripts\python -m pip install --disable-pip-version-check -q pywebview websocket-client
if errorlevel 1 (
    echo   Canh bao: cai pywebview khong thanh cong. App van chay duoc, se mo bang trinh duyet Edge.
)
echo   Dang kiem tra thu vien giao dien...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tai-thu-vien.ps1"
if errorlevel 1 (
    echo   Loi: chua tai duoc thu vien giao dien. Kiem tra mang roi chay lai cai-dat.bat.
    pause
    exit /b 1
)
echo   Dang tao loi tat tren Desktop...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tao-loi-tat.ps1"
echo.
echo   Xong! Bam dup bieu tuong "Van phong AI" tren Desktop de mo app.
echo.
pause
