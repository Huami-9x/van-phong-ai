# Tạo lối tắt "HM Ai Office" trên Desktop trỏ vào bản mới (van-phong-ai-2). Xóa lối tắt mang tên cũ.
$goc = Split-Path -Parent $MyInvocation.MyCommand.Path
$shell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
foreach ($ten in 'Nhóm Chat AI.lnk', 'Văn phòng AI.lnk') {
    $cu = Join-Path $desktop $ten
    if (Test-Path -LiteralPath $cu) {
        Remove-Item -LiteralPath $cu -Force
        Write-Host "  Da xoa loi tat cu: $cu"
    }
}
$duong = Join-Path $desktop 'HM Ai Office.lnk'
$lt = $shell.CreateShortcut($duong)
$lt.TargetPath = Join-Path $goc '.venv\Scripts\pythonw.exe'
$lt.Arguments = '"' + (Join-Path $goc 'chay.py') + '"'
$lt.WorkingDirectory = $goc
$lt.IconLocation = Join-Path $goc 'giao_dien\logo.ico'
$lt.Description = 'HM Ai Office - trưởng nhóm và nhân viên AI'
$lt.Save()
Write-Host "  Da tao: $duong"
