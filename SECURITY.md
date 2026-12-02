# Security policy

## Reporting a vulnerability

Please **don't open a public issue** for security problems. Use GitHub's private reporting instead:
**Security › Report a vulnerability** on this repository. Describe the problem, how to reproduce it and the impact.
You should get a reply within a few days.

## What the program never does

- **Never asks for administrator** rights and never elevates itself. Changing the main display with
  `SetDisplayConfig` doesn't need it.
- **Never touches games**: it doesn't open other processes (`OpenProcess`), read or write their memory, inject code,
  install hooks, draw overlays or change game files. To know when a game closed it only reads the *names* in a process
  snapshot (`CreateToolhelp32Snapshot` + `Process32FirstW/NextW`).
- **The one opt-in exception**: the per-game option "Move the game window to this screen after it opens" (off by
  default) finds the game's window by its process ID (`EnumWindows` + `GetWindowThreadProcessId`) and moves it with
  `SetWindowPos` — the same as dragging it with the mouse. Only `tela_certa/jogos/janela.py` does this, and a test
  enforces it. The interface warns not to use it in online games with anti-cheat.
- **Never runs commands through a shell**: no `shell=True`, `os.system` or `cmd /c`. Games are started with
  `ShellExecuteW` (fixed verb `open`, the path as a separate argument — like a double-click). Steam games use
  `steam://rungameid/<appid>` and the appid is validated as digits only. External tools (`git`, `powershell` for
  shortcuts) are called by full path with argument lists, and values for PowerShell go through environment variables.
- **Never sends anything**: no telemetry. The only network access is `git` to this repository, when you ask for it.

## What it changes in Windows (always reversible)

- **The main display / display layout** — only while a game you started is open, or during a 15-second test. The full
  original layout is saved to `%LOCALAPPDATA%\JogoNaTelaCerta\layout_pendente.json` *before* any change and restored
  exactly afterwards (also offered after a crash or restart). The saved file is validated before it's sent to Windows.
- **Shortcuts** — desktop, Start menu and (only if you turn it on) the Startup folder.
