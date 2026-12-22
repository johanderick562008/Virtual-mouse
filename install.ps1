# Virtual Mouse installer (current user only, no admin rights needed).
#   1. finds Python 3.9 - 3.12 (if there is none, installs Python 3.12 for your user with winget)
#   2. installs the Python libraries listed in requirements.txt (for your user only)
#   3. downloads the MediaPipe hand-tracking model from Google and verifies its SHA-256 fingerprint
#   4. adds "Virtual Mouse" shortcuts to the Start menu and the desktop
# Run from this folder:  install.bat   (or: powershell -ExecutionPolicy Bypass -File .\install.ps1)
$ErrorActionPreference = 'Stop'
$dir = $PSScriptRoot
Set-Location $dir

$ModelUrl    = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
$ModelSha256 = 'FBC2A30080C3C557093B5DDFC334698132EB341044CCEE322CCF8BCF3607CDE1'

function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }

# ---- 1. Python ----------------------------------------------------------------
Step "Looking for Python 3.9 - 3.12"
$python = $null
foreach ($cand in @(@('py', '-3.12'), @('py', '-3.11'), @('py', '-3.10'), @('python'))) {
    $exe = Get-Command $cand[0] -ErrorAction SilentlyContinue
    if (-not $exe) { continue }
    $args_ = @($cand | Select-Object -Skip 1)
    try { $ver = & $cand[0] @args_ -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null } catch { continue }
    if ($ver -match '^3\.(9|10|11|12)$') { $python = @($cand[0]) + $args_; break }
}
if (-not $python) {
    # not found: install Python 3.12 for this user only (python.org's official package, through winget)
    $userPy = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (-not (Test-Path $userPy) -and (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "Python was not found. Installing Python 3.12 for your user (python.org package, via winget)..."
        winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
    }
    if (Test-Path $userPy) { $python = @($userPy) }
}
if (-not $python) {
    Write-Host "Python 3.9 - 3.12 was not found and could not be installed automatically." -ForegroundColor Yellow
    Write-Host "Install Python 3.12 from https://www.python.org/downloads/windows/ (tick 'Add python.exe to PATH'),"
    Write-Host "then close and reopen this window and run the install command again."
    exit 1
}
$pyExe  = $python[0]; $pyArgs = @($python | Select-Object -Skip 1)
$pyPath = & $pyExe @pyArgs -c "import sys; print(sys.executable)"
Write-Host "Using $pyPath"

# ---- 2. libraries -------------------------------------------------------------
Step "Installing libraries (mediapipe, opencv, pywin32) for your user"
& $pyExe @pyArgs -m pip install --user --disable-pip-version-check -r (Join-Path $dir 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw "pip install failed (see the messages above)." }

# ---- 3. hand-tracking model ---------------------------------------------------
Step "Getting the hand-tracking model"
$model = Join-Path $dir 'hand_landmarker.task'
if (-not (Test-Path $model) -or (Get-FileHash $model -Algorithm SHA256).Hash -ne $ModelSha256) {
    Write-Host "Downloading from Google: $ModelUrl"
    $tmp = "$model.download"
    Invoke-WebRequest -Uri $ModelUrl -OutFile $tmp -UseBasicParsing
    $hash = (Get-FileHash $tmp -Algorithm SHA256).Hash
    if ($hash -ne $ModelSha256) {
        Remove-Item $tmp -Force
        throw "The downloaded model's fingerprint does not match ($hash). Not using it."
    }
    Move-Item $tmp $model -Force
}
Write-Host "Model OK (SHA-256 verified)"

# ---- 4. shortcuts -------------------------------------------------------------
Step "Adding Start menu and desktop shortcuts"
$pyw = Join-Path (Split-Path $pyPath) 'pythonw.exe'      # runs the app without a console window
if (-not (Test-Path $pyw)) { $pyw = $pyPath }
foreach ($folder in 'Programs', 'Desktop') {               # the app's old name was Hand Windows
    $old = Join-Path ([Environment]::GetFolderPath($folder)) 'Hand Windows.lnk'
    if (Test-Path $old) { Remove-Item $old -Force; Write-Host "  removed old shortcut $old" }
}
$shell = New-Object -ComObject WScript.Shell
foreach ($lnk in (Join-Path ([Environment]::GetFolderPath('Programs')) 'Virtual Mouse.lnk'),
                 (Join-Path ([Environment]::GetFolderPath('Desktop'))  'Virtual Mouse.lnk')) {
    $s = $shell.CreateShortcut($lnk)
    $s.TargetPath       = $pyw
    $s.Arguments        = '"' + (Join-Path $dir 'virtual_mouse.py') + '"'
    $s.WorkingDirectory = $dir
    $s.IconLocation     = (Join-Path $dir 'virtual_mouse.ico') + ',0'
    $s.Description      = 'Control Windows with hand gestures through the webcam'
    $s.Save()
    Write-Host "  $lnk"
}

Write-Host ""
Write-Host "Done! Open 'Virtual Mouse' from the Start menu or your desktop." -ForegroundColor Green
Write-Host "Hand control only works while its camera window is open. Press Q in that window to close it."
Write-Host "If you move this folder, run install.bat again from the new place."
