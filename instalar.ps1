# Creates the Game on the Right Screen shortcuts (desktop + Start menu).
# Run it from the program folder:
#     powershell -ExecutionPolicy Bypass -File .\instalar.ps1
# Option: -IniciarComWindows  (also start with Windows, in the tray; off by default)
param([switch]$IniciarComWindows)
$ErrorActionPreference = 'Stop'
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $pasta 'jogo_na_tela_certa.pyw'

$py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
    $p = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
    if ($p) { $py = Join-Path (Split-Path $p) 'pythonw.exe' }
}
if (-not $py -or -not (Test-Path $py)) { throw 'Python 3.10+ not found. Install it from https://www.python.org and tick "Add to PATH".' }
if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) {
    Write-Warning 'git not found: the program works, but the update button does not. Install it with: winget install Git.Git'
}

# create the icon if it doesn't exist yet
$ico = Join-Path $pasta 'tela_certa\icone.ico'
if (-not (Test-Path $ico)) {
    $env:JTC_PASTA = $pasta
    & (Join-Path (Split-Path $py) 'python.exe') -I -c "import os, sys; sys.path.insert(0, os.environ['JTC_PASTA']); from tela_certa import icone; icone.gerar()"
}

# shortcuts in either language are replaced (a second one would open the program twice)
$nomes = @('Game on the Right Screen.lnk', 'Jogo na Tela Certa.lnk')
$desktop = [Environment]::GetFolderPath('Desktop')
$menu = [Environment]::GetFolderPath('Programs')
$startup = [Environment]::GetFolderPath('Startup')
foreach ($l in @($desktop, $menu, $startup)) { foreach ($n in $nomes) { Remove-Item (Join-Path $l $n) -ErrorAction SilentlyContinue } }

$atalhos = @(@{ Caminho = Join-Path $desktop $nomes[0]; Args = "`"$app`"" },
             @{ Caminho = Join-Path $menu $nomes[0]; Args = "`"$app`"" })
if ($IniciarComWindows) {
    $atalhos += @{ Caminho = Join-Path $startup $nomes[0]; Args = "`"$app`" --minimizado" }
}
$sh = New-Object -ComObject WScript.Shell
foreach ($a in $atalhos) {
    $l = $sh.CreateShortcut($a.Caminho)
    $l.TargetPath = $py
    $l.Arguments = $a.Args
    $l.WorkingDirectory = $pasta
    $l.IconLocation = "$ico,0"
    $l.Description = 'Opens each game on the screen you choose'
    $l.Save()
    Write-Host "Shortcut created: $($a.Caminho)"
}
Write-Host 'Done. Open it with the "Game on the Right Screen" shortcut on the desktop.'
