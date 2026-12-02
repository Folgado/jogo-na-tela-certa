# Contributing

Thanks for wanting to help! Every contribution is welcome: bug fixes, translations, clearer texts, reports of games that
still open on the wrong screen.

## House rules

1. **Python standard library only** (tkinter, ctypes, json…). No `pip install` — the program must run on any PC with Python.
2. **Privacy**: no telemetry and no data leaving the PC. The only network use is `git` to this repository when the user asks
   for (or turns on) updates. Anything saved goes to `%LOCALAPPDATA%\JogoNaTelaCerta` as readable JSON, written atomically
   (temporary file + `os.replace`).
3. **Always reversible**: the full screen layout is saved before any change; there's always a visible
   "Restore my screens now"; the first change (and every Test) comes with "Does it look right? Going back in 15 s…".
4. **Easy to use**: short, plain texts. No "topology", "path" or "EDID" in the interface.
5. **Never elevate.** Nothing here needs administrator.
6. **No shell**: never `shell=True`, `os.system` or `cmd /c`, never build commands from strings. Windows tools are called
   with an argument list and their full path; games are opened with `ShellExecuteW`.
7. **Never touch games**: no `OpenProcess`, no reading or writing other processes' memory, no injection, no hooks, no
   overlays, no changing game files. Only process *names* (and PIDs) from a snapshot. Moving the game window
   (`SetWindowPos`) exists only in `tela_certa/jogos/janela.py`, behind a per-game option that is off by default.

`tests/test_idioma.py` checks several of these rules automatically.

## Texts and translations

Every user-facing text goes through `t()` from `tela_certa/idioma.py`, with English first and Portuguese second:

```python
t("Saved: {n}.", "Salvo: {n}.", n=nome)
```

Both texts must be literal, non-empty and use the same `{fields}` (a test checks it). To add a language, create
`tela_certa/idiomas/<code>.json` with `"_name"` (shown in Settings) and one entry per English text. Missing entries fall
back to English.

## Tests

```powershell
python -m unittest discover -s tests -t .
```

They run on Windows, Linux and macOS: the layout math (`tela_certa/telas/displayconfig.py` — the `Layout` class and the
functions above "Windows: leitura"), the Steam VDF reader, the profiles, the game session (`tela_certa/jogos/iniciar.py`,
with fake screens and processes) and the structure sizes. `tests/test_interface.py` opens the real window with fake screens
when tkinter and a display are available. No test ever changes your real screens.

## Running for development

```powershell
python jogo_na_tela_certa.pyw --ignorar-instancia
```

To test without touching your real games list, use a separate data folder:

```powershell
$env:LOCALAPPDATA = "$env:TEMP\jtc-test"; python jogo_na_tela_certa.pyw --ignorar-instancia
```

Other arguments: `--jogar <id>` (what the per-game desktop shortcut runs), `--restaurar` (restores the saved layout and
exits), `--minimizado` (starts in the tray).

## Style

- Identifiers are in Portuguese, like the rest of the code (`tela` = screen, `jogo` = game, `perfil` = game profile,
  `partida` = one play session, `restaurar` = restore).
- Visual components live in `tela_certa/tema.py` (same look as Device Hub and Tidy Screen). Reuse them instead of new styles.
- One page per file in `tela_certa/paginas/`, receiving `(pai, app)`, with an optional `atualizar_estado()`.

## Sending

1. Open an *issue* describing the problem or idea (mention the game, your monitors/TV, graphics card and Windows version).
2. Fork, create a branch and open a *pull request* describing what changed and how you tested it.
