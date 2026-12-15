# Tạo lối tắt "Văn phòng AI" trên Desktop trỏ vào bản mới (van-phong-ai-2). Xóa lối tắt cũ "Nhóm Chat AI".
$goc = Split-Path -Parent $MyInvocation.MyCommand.Path
$shell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$cu = Join-Path $desktop 'Nhóm Chat AI.lnk'
if (Test-Path -LiteralPath $cu) {
    Remove-Item -LiteralPath $cu -Force
    Write-Host "  Da xoa loi tat cu: $cu"
}
$duong = Join-Path $desktop 'Văn phòng AI.lnk'
$lt = $shell.CreateShortcut($duong)
$lt.TargetPath = Join-Path $goc '.venv\Scripts\pythonw.exe'
$lt.Arguments = '"' + (Join-Path $goc 'chay.py') + '"'
$lt.WorkingDirectory = $goc
$lt.IconLocation = "$env:SystemRoot\System32\shell32.dll,160"
$lt.Description = 'Văn phòng AI - trưởng nhóm và nhân viên AI'
$lt.Save()
Write-Host "  Da tao: $duong"
