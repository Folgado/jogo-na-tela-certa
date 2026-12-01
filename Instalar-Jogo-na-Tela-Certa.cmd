<# :
@echo off
rem Game on the Right Screen installer. Double-click this file.
rem (Hybrid file: cmd only starts PowerShell, which runs the rest of this same file.)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$f='%~f0'; iex ([IO.File]::ReadAllText($f))"
echo.
pause
exit /b
#>

# ---------------------------------------------------------------------------
# Game on the Right Screen (Jogo na Tela Certa) installer
#  1. installs Python and Git with winget if missing (asks first)
#  2. downloads (or updates) the program from GitHub
#  3. creates the shortcuts (desktop + Start menu; it does NOT start with Windows) and opens the program
# Optional variables: JTC_REPO (another repository, e.g. a fork), JTC_DESTINO (another folder), JTC_SEM_ATALHOS=1
# ---------------------------------------------------------------------------
$ErrorActionPreference = 'Stop'
$Repo    = if ($env:JTC_REPO) { $env:JTC_REPO } else { 'https://github.com/Folgado/jogo-na-tela-certa.git' }
$Destino = if ($env:JTC_DESTINO) { $env:JTC_DESTINO } else { Join-Path $env:LOCALAPPDATA 'Programs\JogoNaTelaCerta' }

function Passo($t) { Write-Host ''; Write-Host "==> $t" -ForegroundColor Cyan }
function Ok($t)    { Write-Host "    OK: $t" -ForegroundColor Green }
function Falha($t) { Write-Host ''; Write-Host "ERROR: $t" -ForegroundColor Red; exit 1 }

function Recarregar-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Achar-Python {
    foreach ($c in @('pythonw.exe', 'python.exe')) {
        $p = (Get-Command $c -ErrorAction SilentlyContinue).Source
        if ($p -and $p -notmatch 'WindowsApps') {
            $w = Join-Path (Split-Path $p) 'pythonw.exe'
            if (Test-Path $w) {
                $v = & (Join-Path (Split-Path $p) 'python.exe') -c "import sys;print(sys.version_info>=(3,10))" 2>$null
                if ($v -eq 'True') { return $w }
            }
        }
    }
    foreach ($d in Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*", "$env:ProgramFiles\Python3*", 'C:\Python3*' -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending) {
        $w = Join-Path $d.FullName 'pythonw.exe'
        if (Test-Path $w) { return $w }
    }
    return $null
}

function Instalar-Winget($id, $nome) {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        Falha "$nome is not installed and winget is not available on this PC. Install $nome manually and run this installer again."
    }
    $r = Read-Host "    $nome was not found. Install it now with winget? (Y/N)"
    if ($r -notmatch '^[sSyY]') { Falha "$nome is required. Install it and run the installer again." }
    winget install --id $id -e --source winget --accept-package-agreements --accept-source-agreements --silent | Out-Host
    Recarregar-Path
}

Write-Host 'Game on the Right Screen (Jogo na Tela Certa) installer' -ForegroundColor White
Write-Host "Repository:  $Repo"
Write-Host "Destination: $Destino"

Passo 'Python 3.10+'
$py = Achar-Python
if (-not $py) { Instalar-Winget 'Python.Python.3.12' 'Python'; $py = Achar-Python }
if (-not $py) { Falha 'Python was not found after installing it. Restart the PC and run the installer again.' }
Ok $py

Passo 'Git (used to download and update the program)'
$git = (Get-Command git.exe -ErrorAction SilentlyContinue).Source
if (-not $git) {
    Instalar-Winget 'Git.Git' 'Git'
    $git = (Get-Command git.exe -ErrorAction SilentlyContinue).Source
    if (-not $git -and (Test-Path "$env:ProgramFiles\Git\cmd\git.exe")) { $git = "$env:ProgramFiles\Git\cmd\git.exe" }
}
if (-not $git) { Falha 'Git was not found after installing it. Restart the PC and run the installer again.' }
Ok $git

Passo 'Downloading the program'
if (Test-Path (Join-Path $Destino '.git')) {
    Write-Host '    Already installed: updating...'
    & $git -C $Destino pull --ff-only
    if ($LASTEXITCODE -ne 0) { Falha 'Could not update. See the message above.' }
} else {
    if ((Test-Path $Destino) -and (Get-ChildItem $Destino -Force | Select-Object -First 1)) {
        Falha "The folder $Destino already exists and is not empty. Delete it or choose another one (JTC_DESTINO) and run again."
    }
    & $git clone $Repo $Destino
    if ($LASTEXITCODE -ne 0) { Falha 'Could not download the repository (no internet or no access to it).' }
}
Ok $Destino

if ($env:JTC_SEM_ATALHOS) {
    Passo 'Shortcuts: skipped (JTC_SEM_ATALHOS is set)'
} else {
    Passo 'Creating shortcuts'
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Destino 'instalar.ps1')
    if ($LASTEXITCODE -ne 0) { Falha 'Could not create the shortcuts.' }
}
Passo 'Opening the program'
Start-Process $py -ArgumentList "`"$(Join-Path $Destino 'jogo_na_tela_certa.pyw')`"" -WorkingDirectory $Destino

Write-Host ''
Write-Host 'Done! Use the "Game on the Right Screen" shortcut on the desktop.' -ForegroundColor Green
Write-Host 'To update later, use the "Update program" button inside it.'
