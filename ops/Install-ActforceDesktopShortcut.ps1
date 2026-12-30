$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$logoPath = Join-Path $projectRoot 'custom_apps\actforce_erp\actforce_erp\public\images\actforce-logo.jpg'
$iconPath = Join-Path $projectRoot 'artifacts\branding\actforce-erp.ico'
$launcherPath = Join-Path $PSScriptRoot 'Start-ActforceERP.ps1'
$shortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Actforce ERP.lnk'

Add-Type -AssemblyName System.Drawing
$source = [System.Drawing.Image]::FromFile($logoPath)
$bitmap = New-Object System.Drawing.Bitmap(128, 128)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.Clear([System.Drawing.Color]::White)
$graphics.DrawImage($source, 0, 0, 128, 128)
$handle = $bitmap.GetHicon()
$icon = [System.Drawing.Icon]::FromHandle($handle)
$stream = [System.IO.File]::Create($iconPath)
try {
    $icon.Save($stream)
} finally {
    $stream.Dispose()
    $icon.Dispose()
    $graphics.Dispose()
    $bitmap.Dispose()
    $source.Dispose()
}

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = (Join-Path $PSHOME 'powershell.exe')
$shortcut.Arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $launcherPath
$shortcut.WorkingDirectory = $projectRoot
$shortcut.IconLocation = '{0},0' -f $iconPath
$shortcut.Description = 'Start and open Actforce ERP'
$shortcut.Save()
Write-Output $shortcutPath
