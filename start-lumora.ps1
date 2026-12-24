# Starts Noor's AI and the website, waits until both are ready, then opens the game.
$here = $PSScriptRoot
$python = 'D:\TherapyModels\python-env\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'python' }

function Test-Page($url) {
  try { $null = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 4; $true } catch { $false }
}
function Wait-Page($url, $process, $minutes, $name) {
  $until = (Get-Date).AddMinutes($minutes)
  while (-not (Test-Page $url)) {
    if ($process -and $process.HasExited) { Write-Host "$name stopped. Look at its window or log for the reason." -ForegroundColor Red; exit 1 }
    if ((Get-Date) -gt $until) { Write-Host "$name did not start in $minutes minutes." -ForegroundColor Red; exit 1 }
    Start-Sleep 2
  }
}

Write-Host "`n  Lumora`n" -ForegroundColor Cyan
$free = [int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB)
if ($free -lt 5) { Write-Host "  Only $free GB of memory is free. Close other apps if Noor is slow.`n" -ForegroundColor Yellow }

$ai = $null
if (-not (Test-Page 'http://127.0.0.1:8000/health')) {
  Write-Host '  Waking Noor. This takes a minute or two...'
  $ai = Start-Process $python 'main.py' -WorkingDirectory "$here\vr_therapy_backend" -WindowStyle Minimized -PassThru
}
$site = $null
if (-not (Test-Page 'http://127.0.0.1:3000/')) {
  $web = "$here\therapy-dashboard"
  if (-not (Test-Path "$web\.next\BUILD_ID")) {
    Write-Host '  Preparing the website for the first time...'
    Push-Location $web; & npm.cmd run build; $bad = $LASTEXITCODE; Pop-Location
    if ($bad) { Write-Host 'The website could not be built.' -ForegroundColor Red; exit 1 }
  }
  $site = Start-Process 'npm.cmd' 'run start' -WorkingDirectory $web -WindowStyle Minimized -PassThru
}
Wait-Page 'http://127.0.0.1:8000/health' $ai 9 'Noor'
Wait-Page 'http://127.0.0.1:3000/' $site 2 'The website'

Write-Host '  Ready. Opening http://localhost:3000' -ForegroundColor Green
Write-Host "  To stop, close the two minimised windows on the taskbar.`n"
Start-Process 'http://localhost:3000'
Start-Sleep 4
