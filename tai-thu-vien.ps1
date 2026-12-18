# Tải thư viện giao diện (Preact + htm) và phông chữ Be Vietnam Pro vào giao_dien\thu-vien.
# Chỉ tải từ jsDelivr và kho phông chữ chính thức của Google trên GitHub. Không cần quyền quản trị.
$ErrorActionPreference = 'Stop'
$goc = Split-Path -Parent $MyInvocation.MyCommand.Path
$dich = Join-Path $goc 'giao_dien\thu-vien'
New-Item -ItemType Directory -Force -Path $dich | Out-Null
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$tep = @(
  @{ ten = 'preact-htm.module.js'; url = 'https://cdn.jsdelivr.net/npm/htm@3.1.1/preact/standalone.module.js' },
  @{ ten = 'qrcode.js'; url = 'https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.js' },
  @{ ten = 'BeVietnamPro-Regular.ttf'; url = 'https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Regular.ttf' },
  @{ ten = 'BeVietnamPro-Medium.ttf'; url = 'https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Medium.ttf' },
  @{ ten = 'BeVietnamPro-SemiBold.ttf'; url = 'https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-SemiBold.ttf' },
  @{ ten = 'BeVietnamPro-Bold.ttf'; url = 'https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf' },
  @{ ten = 'BeVietnamPro-ExtraBold.ttf'; url = 'https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-ExtraBold.ttf' },
  @{ ten = 'OFL-BeVietnamPro.txt'; url = 'https://github.com/google/fonts/raw/main/ofl/bevietnampro/OFL.txt' }
)
$ghi = @()
foreach ($t in $tep) {
  $duong = Join-Path $dich $t.ten
  if (-not (Test-Path $duong)) {
    Write-Host "  Dang tai $($t.ten)..."
    Invoke-WebRequest -UseBasicParsing -Uri $t.url -OutFile $duong
  }
  $bam = (Get-FileHash -Algorithm SHA256 $duong).Hash
  $ghi += "$bam  $($t.ten)  $($t.url)"
}
$ghi | Set-Content -Encoding UTF8 (Join-Path $dich 'NGUON.txt')
Write-Host "  Xong. Thu vien nam trong giao_dien\thu-vien"
