# 🎮 Game on the Right Screen

**Makes each game open on the monitor you choose and puts your screens back the way they were when the game closes. Free, simple, no data collection.**

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![MIT license](https://img.shields.io/badge/license-MIT-green) ![Free](https://img.shields.io/badge/price-free-brightgreen)

*[Leia em português](README.pt-BR.md)* · **[Install](#install)** · **[Support](#support)**

### Fixes problems like

- "My game opens on the wrong monitor / on the second screen."
- "How do I force a game to open on my main monitor?"
- "My game launches on the second screen (or the TV) instead of my monitor."
- "My full-screen game jumps to the other monitor."
- "I have to switch my main display before every game and switch it back after."

### What it does

Windows has no "open this game on this screen" option, and every game has a different trick (or none). What works for most games is **making the right screen the main one before the game starts, and switching back afterwards**. Game on the Right Screen does that for you:

1. 💾 **Saves** how your screens are right now (main screen, positions, resolution).
2. 🖥 **Makes the chosen screen the main one, only while the game is open** (or, for stubborn games, **turns the other screens off** during that time).
3. ▶ **Starts the game** (Steam, Epic, GOG, Xbox app, emulators, any `.exe` or shortcut).
4. 👀 **Waits for the game to close** — only by looking at the program's name in Windows' process list.
5. ↩ **Puts your screens back**: your original main screen is the main one again and any screen that was turned off comes back on. It tells you: "Your screens are back as they were".

Also:

- 🔢 **Identify** shows a big number on each screen so you know which is which.
- 🧪 **Test** applies the screens for 15 seconds without starting the game — unless you click **Keep**, everything goes back by itself (like Windows does when you change the resolution).
- 🖱 **A desktop shortcut per game** ("Elden Ring (right screen)"): double-click and play, without opening the program window.
- 🛟 **Always reversible**: a **"Restore my screens now"** button in the window and near the clock. If the program or the PC goes down in the middle of a game, it offers to restore next time it opens.
- In English and Brazilian Portuguese.

> Windows 10/11 · Python 3.10+ (standard library only) · MIT license · No data collection · No administrator needed

## Install

**Easy way:** download [`Instalar-Jogo-na-Tela-Certa.cmd`](Instalar-Jogo-na-Tela-Certa.cmd) and double-click it. It:

1. checks for Python and Git (and offers to install them with `winget` if missing);
2. downloads the program to `%LOCALAPPDATA%\Programs\JogoNaTelaCerta`;
3. creates the shortcuts (desktop + Start menu) and opens the program. It does **not** start with Windows (you can turn that on in Settings).

**Manual:**

```powershell
git clone https://github.com/Folgado/jogo-na-tela-certa.git
cd jogo-na-tela-certa
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Or just run it, without shortcuts: `pythonw jogo_na_tela_certa.pyw`.

### Update

Click **⟳ Update program** (bottom left). It runs `git pull` and restarts. If you turn on "Check for a new version on startup" in Settings, a yellow bar shows up when there's a new version.

## Use

First time: open the program → **My screens** → **Identify** → **My games** → add a game → pick the screen → **Test** → **Play**. On the first game, the program asks which of the programs that just opened is the game (so it knows when it closes). Then create the desktop shortcut.

| Page | What you can do |
|---|---|
| 🏠 Home | How many screens you have and which one is main now, your games with ▶ Play, and a warning if the screens weren't restored last time. |
| 🖥 My screens | Each screen's name, resolution, Hz and which one is main (★). **Identify** button. |
| 🎮 My games | Add a game (Steam or other), edit, 🧪 test (15 s), create a desktop shortcut, remove. |
| ⚙ Settings | Language, program shortcut, start with Windows (optional), updates, data folder. |
| 💜 Support the project | Pix key and other ways to help. |

## FAQ

**Does it work with anti-cheat games?** Yes. By default it never touches the game: it doesn't open the game's process, read memory, inject anything or change its files. It only switches Windows' main display (as you would in Settings) and looks at the program **name** in the list of running programs. The one exception is the **"Move the game window"** option, which is off by default: it moves the game's window (like dragging it with the mouse), so **don't use it in online games with anti-cheat**.

**Does it need administrator rights?** No. Nothing in the program asks for administrator.

**What if my screens don't come back?** Click **"Restore my screens now"** (in the window or on the icon near the clock). If the program or the PC closed in the middle, just open the program again: it warns you and offers to restore.

**Does it work with Epic, GOG, the Xbox app, emulators?** Yes. In **My games › Add another game**, choose the game's `.exe` or the shortcut the launcher created on your desktop (`.lnk` or `.url`).

**The game still opened on the wrong screen.** Some games (many made with Unity) remember the last screen by themselves and ignore the main screen. Edit the game and turn on **"Move the game window to this screen after it opens"** (only for games without anti-cheat) or **"Turn the other screens off"**. Also check the game's own video settings.

**How does it know the game closed?** The first time, it shows the programs that opened with the game (e.g. `eldenring.exe`) and you click the right one. From then on, when that program disappears from the list, it restores your screens within a few seconds. You can also choose "Only when I click Restore".

## Privacy

- Nothing is sent to the internet. The only connection is `git` to this repository when you ask to update (or turn on the new-version check).
- Data stays in `%LOCALAPPDATA%\JogoNaTelaCerta` as readable files: settings, your games and the screen layout saved before each game. See [PRIVACY.md](PRIVACY.md).

## Security

- Never asks for administrator, never runs commands through a shell, and calls Windows tools by their full path.
- Every change can be undone: the original layout is saved before any change, and the 15-second test reverts by itself unless you confirm.
- Found a vulnerability? See [SECURITY.md](SECURITY.md).

## Support

Game on the Right Screen is free. If it makes your day easier, consider supporting its development:

- 💠 **Pix** (Brazil, random key): `8fdf6d27-f792-4caf-8461-f8955889804c` — the same key is on the **💜 Support the project** page inside the program.
- ⭐ Star the repository: it helps other people find it.
- 📣 Tell friends who play with two monitors (or a monitor + TV).

From the same author: [🎛 Device Hub (Central de Dispositivos)](https://github.com/Folgado/central-de-dispositivos) · [🗂 Tidy Screen (Tela Arrumada)](https://github.com/Folgado/tela-arrumada).

## License

[MIT](LICENSE) — use, change and share freely.
