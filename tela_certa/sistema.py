"""Integrações simples com o Windows: instância única, nitidez (DPI) e atalhos (área de trabalho / iniciar com o Windows)."""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from pathlib import Path

from . import RAIZ, argumentos, executavel, programa_do_sistema
from .dados import nome_de_arquivo
from .idioma import NOME, NOMES_ATALHO, t
from .win import BOOL, DWORD, HANDLE, fn

CREATE_NO_WINDOW = 0x08000000
MUTEX = "Local\\JogoNaTelaCerta"
EVENTO_MOSTRAR = "Local\\JogoNaTelaCerta_Mostrar"
MUTEX_PARTIDA = "Local\\JogoNaTelaCerta_Partida"   # só uma partida mexendo nas telas por vez
ERROR_ALREADY_EXISTS = 183
_evento = None
_mutex = None
_partida = None


def instancia_unica() -> bool:
    """True = pode abrir. False = já havia uma janela aberta (ela foi avisada para reaparecer)."""
    global _evento, _mutex
    _mutex = fn("kernel32", "CreateMutexW", HANDLE, ctypes.c_void_p, BOOL, ctypes.c_wchar_p)(None, False, MUTEX)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS and "--ignorar-instancia" not in sys.argv:
        ev = fn("kernel32", "OpenEventW", HANDLE, DWORD, BOOL, ctypes.c_wchar_p)(0x0002, False, EVENTO_MOSTRAR)
        if ev:
            fn("kernel32", "SetEvent", BOOL, HANDLE)(ev)
            fn("kernel32", "CloseHandle", BOOL, HANDLE)(ev)
            return False
    _evento = fn("kernel32", "CreateEventW", HANDLE, ctypes.c_void_p, BOOL, BOOL, ctypes.c_wchar_p)(
        None, False, False, EVENTO_MOSTRAR)
    return True


def pediram_para_mostrar() -> bool:
    return bool(_evento) and fn("kernel32", "WaitForSingleObject", DWORD, HANDLE, DWORD)(_evento, 0) == 0


def nitidez_dpi() -> None:
    """Coordenadas reais em pixels (para pôr o número de "Identificar" no meio de cada tela)."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)   # igual à Central (ciente do DPI do sistema)
    except (OSError, AttributeError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (OSError, AttributeError):
            pass


# ---------------------------------------------------------------- atalhos
def _pasta(especial: str) -> Path:
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command",
                        f"[Environment]::GetFolderPath('{especial}')"],
                       capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
    return Path(r.stdout.strip())


def caminho_atalho(onde: str, nome: str | None = None) -> Path:
    return _pasta("Startup" if onde == "inicializacao" else "Desktop") / f"{nome or NOME}.lnk"


def existe_atalho(onde: str) -> bool:
    pasta = caminho_atalho(onde).parent
    return any((pasta / f"{n}.lnk").exists() for n in NOMES_ATALHO)


def criar_atalho(onde: str, icone: Path, nome: str | None = None) -> tuple[bool, str]:
    remover_atalho(onde)   # um atalho em outro idioma abriria o programa duas vezes
    destino = caminho_atalho(onde, nome)
    args = subprocess.list2cmdline(argumentos(*(["--minimizado"] if onde == "inicializacao" else [])))
    # os valores vão por variáveis de ambiente, nunca colados dentro do script
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ALVO_LNK);"
          "$s.TargetPath=$env:ALVO_EXE;$s.Arguments=$env:ALVO_ARGS;$s.WorkingDirectory=$env:ALVO_DIR;"
          "$s.IconLocation=$env:ALVO_ICO;$s.Description=$env:ALVO_DESC;$s.Save()")
    amb = dict(os.environ, ALVO_LNK=str(destino), ALVO_EXE=executavel(), ALVO_ARGS=args, ALVO_DIR=str(RAIZ),
               ALVO_ICO=f"{icone},0", ALVO_DESC=t("Opens each game on the screen you choose",
                                                  "Abre cada jogo na tela que você escolher"))
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command", ps],
                       capture_output=True, text=True, env=amb, creationflags=CREATE_NO_WINDOW)
    return destino.exists(), (r.stderr or "").strip()[-300:]


def remover_atalho(onde: str) -> None:
    pasta = caminho_atalho(onde).parent
    for n in NOMES_ATALHO:
        try:
            (pasta / f"{n}.lnk").unlink()
        except OSError:
            pass


# ---------------------------------------------------------------- uma partida por vez
def reservar_partida() -> bool:
    """True = ninguém mais está mexendo nas telas agora (janela principal ou atalho de jogo)."""
    global _partida
    if _partida:
        return False
    ctypes.set_last_error(0)
    h = fn("kernel32", "CreateMutexW", HANDLE, ctypes.c_void_p, BOOL, ctypes.c_wchar_p)(None, False, MUTEX_PARTIDA)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        fn("kernel32", "CloseHandle", BOOL, HANDLE)(h)
        return False
    _partida = h
    return True


def liberar_partida() -> None:
    global _partida
    if _partida:
        fn("kernel32", "CloseHandle", BOOL, HANDLE)(_partida)
        _partida = None


# ---------------------------------------------------------------- atalho de cada jogo
def caminho_atalho_jogo(perfil: dict) -> Path:
    nome = t("{n} (right screen)", "{n} (tela certa)", n=nome_de_arquivo(perfil["nome"]))
    return _pasta("Desktop") / f"{nome}.lnk"


def criar_atalho_jogo(perfil: dict, icone: Path) -> tuple[bool, str, Path]:
    """Atalho na área de trabalho que abre o jogo já na tela certa, sem abrir a janela principal."""
    destino = caminho_atalho_jogo(perfil)
    args = subprocess.list2cmdline(argumentos("--jogar", perfil["id"]))
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ALVO_LNK);"
          "$s.TargetPath=$env:ALVO_EXE;$s.Arguments=$env:ALVO_ARGS;$s.WorkingDirectory=$env:ALVO_DIR;"
          "$s.IconLocation=$env:ALVO_ICO;$s.Description=$env:ALVO_DESC;$s.Save()")
    amb = dict(os.environ, ALVO_LNK=str(destino), ALVO_EXE=executavel(), ALVO_ARGS=args, ALVO_DIR=str(RAIZ),
               ALVO_ICO=_icone_do_jogo(perfil, icone),
               ALVO_DESC=t("Opens {n} on the right screen", "Abre {n} na tela certa", n=perfil["nome"])[:250])
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command", ps],
                       capture_output=True, text=True, env=amb, creationflags=CREATE_NO_WINDOW)
    return destino.exists(), (r.stderr or "").strip()[-300:], destino


def _icone_do_jogo(perfil: dict, icone: Path) -> str:
    """Usa o ícone do próprio .exe quando dá; senão, o do programa."""
    if perfil.get("tipo") == "arquivo" and perfil.get("alvo", "").lower().endswith(".exe") and Path(perfil["alvo"]).is_file():
        return f"{perfil['alvo']},0"
    return f"{icone},0"
