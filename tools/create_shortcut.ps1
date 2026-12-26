<#
Creates a "Dirigera Dashboard" shortcut that starts the app without a console
window and shows assets\icon.ico. Run from anywhere:

    powershell -ExecutionPolicy Bypass -File tools\create_shortcut.ps1
    powershell -ExecutionPolicy Bypass -File tools\create_shortcut.ps1 -Folder "C:\Some\Folder"

The shortcut goes on the Desktop unless -Folder is given. It points at this
clone's .venv (run `uv sync` first) and holds absolute paths, so create it again
after moving the repository. Right-click it to pin it to the taskbar or Start.
#>
param([string]$Folder = [Environment]::GetFolderPath("Desktop"))

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $python)) {
    Write-Error "Missing $python. Run 'uv sync' in $root first."
    exit 1
}

$link = Join-Path $Folder "Dirigera Dashboard.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$shortcut.TargetPath = $python
$shortcut.Arguments = "main.py"
$shortcut.WorkingDirectory = $root
$shortcut.IconLocation = (Join-Path $root "assets\icon.ico") + ",0"
$shortcut.Description = "IKEA DIRIGERA dashboard"
$shortcut.Save()
Write-Output "Created $link"
