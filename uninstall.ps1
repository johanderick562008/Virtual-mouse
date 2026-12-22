# Removes the Virtual Mouse shortcuts. Your files in this folder are left alone: delete the folder
# yourself if you no longer want it. To also remove the Python libraries it installed, run:
#     python -m pip uninstall mediapipe opencv-contrib-python
# (pywin32 and numpy are often used by other programs, so they are kept.)
# Run:  powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
foreach ($lnk in (Join-Path ([Environment]::GetFolderPath('Programs')) 'Virtual Mouse.lnk'),
                 (Join-Path ([Environment]::GetFolderPath('Desktop'))  'Virtual Mouse.lnk'),
                 (Join-Path ([Environment]::GetFolderPath('Programs')) 'Hand Windows.lnk'),   # old name
                 (Join-Path ([Environment]::GetFolderPath('Desktop'))  'Hand Windows.lnk')) {
    if (Test-Path $lnk) { Remove-Item $lnk -Force; Write-Host "removed $lnk" }
}
Write-Host "Virtual Mouse shortcuts removed."
