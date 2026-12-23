# Virtual Mouse: download (or update) and install, for your user only. Used by the one-line install in the README:
#   powershell -c "irm https://raw.githubusercontent.com/johanderick562008/Virtual-mouse/main/get.ps1 | iex"
# It puts the app in your user folder (C:\Users\you\Virtual-mouse-main) and runs install.bat there.
# Running it again updates the app and keeps your camera choice and hand setup.
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'        # the progress bar makes downloads very slow
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $app = Join-Path $env:USERPROFILE 'Virtual-mouse-main'
    $zip = Join-Path $env:TEMP 'Virtual-mouse.zip'
    try {
        Write-Host 'Downloading Virtual Mouse...' -ForegroundColor Cyan
        Invoke-WebRequest 'https://github.com/johanderick562008/Virtual-mouse/archive/refs/heads/main.zip' -OutFile $zip -UseBasicParsing
        # Windows' own tar: PowerShell's Expand-Archive doesn't work where scripts are turned off (the default)
        & "$env:SystemRoot\System32\tar.exe" -xf $zip -C $env:USERPROFILE
        if ($LASTEXITCODE -ne 0) { throw 'the downloaded file could not be unpacked.' }
    } catch {
        Write-Host "Could not download Virtual Mouse: $($_.Exception.Message)" -ForegroundColor Yellow
        Write-Host 'Check your internet connection, close Virtual Mouse if it is open, and try again.'
        return
    } finally {
        Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
    }
    & (Join-Path $app 'install.bat')
}
