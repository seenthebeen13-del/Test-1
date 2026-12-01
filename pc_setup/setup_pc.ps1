# Every Level Stories: PC setup (Windows 10/11)
# Installs the basic tools and downloads the project. Safe to run again: it skips anything already installed.
# How to run: right-click this file -> "Run with PowerShell". If Windows blocks it, open PowerShell and run:
#   powershell -ExecutionPolicy Bypass -File "$HOME\Downloads\setup_pc.ps1"

$ErrorActionPreference = "Continue"
function Step($t) { Write-Host ""; Write-Host "== $t" -ForegroundColor Cyan }
function Have($cmd) {
  $c = Get-Command $cmd -ErrorAction SilentlyContinue
  if (-not $c) { return $false }
  # the Microsoft Store "python.exe" stub in WindowsApps isn't a real install
  if ($c.Source -like "*\WindowsApps\*") { return $false }
  return $true
}

Step "1/5  Checking winget (Windows' built-in installer)"
if (-not (Have winget)) {
  Write-Host "winget is missing. Install 'App Installer' from the Microsoft Store, then run this script again." -ForegroundColor Red
  Read-Host "Press Enter to close"; exit 1
}

Step "2/5  Installing tools (Git, Node.js 22, Python 3.12, FFmpeg)"
$apps = @(
  @{ id = "Git.Git";                cmd = "git"    },
  @{ id = "OpenJS.NodeJS.LTS";      cmd = "node"   },
  @{ id = "Python.Python.3.12";     cmd = "python" },
  @{ id = "Gyan.FFmpeg";            cmd = "ffmpeg" }
)
foreach ($a in $apps) {
  if (Have $a.cmd) { Write-Host "  already installed: $($a.cmd)" }
  else { winget install --id $a.id -e --accept-source-agreements --accept-package-agreements --silent }
}
# make freshly installed tools visible in this window
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

Step "3/5  Downloading the project into Documents\EveryLevel\Test-1"
$docs = [Environment]::GetFolderPath("MyDocuments")
$root = Join-Path $docs "EveryLevel"
$repo = Join-Path $root "Test-1"
New-Item -ItemType Directory -Force -Path $root | Out-Null
if (Test-Path (Join-Path $repo ".git")) {
  git -C $repo fetch origin claude/gracious-babbage-cbie1w
  git -C $repo checkout claude/gracious-babbage-cbie1w
  git -C $repo pull --ff-only origin claude/gracious-babbage-cbie1w
} else {
  git clone -b claude/gracious-babbage-cbie1w https://github.com/seenthebeen13-del/Test-1.git $repo
}

Step "4/5  Installing the animation engine (Remotion + three.js)"
Push-Location (Join-Path $repo "studio")
npm install --no-audit --no-fund
Pop-Location

Step "5/5  Render temp folder (Remotion fills temp with big bundles)"
$tmp = Join-Path $root "remotion-tmp"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
[Environment]::SetEnvironmentVariable("REMOTION_TMP", $tmp, "User")
Write-Host "  REMOTION_TMP = $tmp"

Write-Host ""
Write-Host "DONE. Project folder: $repo" -ForegroundColor Green
Write-Host "Next: open the Claude app -> Code tab -> new LOCAL chat in that folder, and paste the message from pc_setup\INSTALL_PROMPT.md" -ForegroundColor Green
Read-Host "Press Enter to close"
