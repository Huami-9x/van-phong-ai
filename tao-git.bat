@echo off
REM Tao git cho thu muc app HM Ai Office 2.0 (chay mot lan).
chcp 65001 >nul
cd /d "%~dp0"
if exist ".git" (
    echo   Thu muc nay da co git roi.
    pause
    exit /b 0
)
git init -q
git add -A
git -c user.name="HM Ai Office" -c user.email=van-phong-ai@may-cuc-bo commit -q -m "HM Ai Office 2.0: buoc 1-10"
echo.
git log --oneline -1
echo.
echo   Xong. Gio mo Claude Code trong thu muc nay.
pause
