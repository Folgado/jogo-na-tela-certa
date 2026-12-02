"""Quais programas estão abertos — só pelo NOME do executável, numa "foto" da lista de processos do Windows.

Seguro para jogos com anticheat: usa só CreateToolhelp32Snapshot + Process32FirstW/NextW. Nunca abre o processo
de ninguém, não lê memória, não injeta nada e não mexe na janela nem nos arquivos do jogo."""
from __future__ import annotations

import ctypes

from ..win import BOOL, DWORD, HANDLE, LONG, fn

# Programas que aparecem ao abrir um jogo mas não são o jogo (lançadores, ajudantes, sistema)
NAO_SAO_JOGOS = {
    "steam.exe", "steamwebhelper.exe", "steamservice.exe", "gameoverlayui.exe", "gameoverlayui64.exe",
    "steamerrorreporter.exe", "steamerrorreporter64.exe", "crashhandler.exe",
    "epicgameslauncher.exe", "epicwebhelper.exe", "unrealcefsubprocess.exe", "crashreportclient.exe",
    "galaxyclient.exe", "galaxyclient helper.exe", "gogGalaxy.exe".lower(), "galaxycommunication.exe",
    "eadesktop.exe", "eabackgroundservice.exe", "ealauncher.exe", "origin.exe", "originwebhelperservice.exe",
    "ubisoftconnect.exe", "upc.exe", "uplaywebcore.exe", "battle.net.exe", "agent.exe",
    "riotclientservices.exe", "riotclientux.exe", "riotclientuxrender.exe", "riotclientcrashhandler.exe",
    "xboxpcapp.exe", "gamingservices.exe", "gamingservicesnet.exe", "gamebar.exe", "gamebarftserver.exe",
    "xboxappservices.exe", "easyanticheat.exe", "easyanticheat_eos.exe", "beservice.exe", "vgc.exe", "vgtray.exe",
    "conhost.exe", "dllhost.exe", "svchost.exe", "runtimebroker.exe", "backgroundtaskhost.exe", "searchhost.exe",
    "searchprotocolhost.exe", "searchfilterhost.exe", "wmiprvse.exe", "audiodg.exe", "taskhostw.exe",
    "werfault.exe", "consent.exe", "smartscreen.exe", "msedge.exe", "msedgewebview2.exe", "explorer.exe",
    "powershell.exe", "python.exe", "pythonw.exe", "ctfmon.exe", "sihost.exe", "dwm.exe",
    "nvcontainer.exe", "nvidia share.exe", "nvidia overlay.exe", "radeonsoftware.exe", "amdrsserv.exe",
    "discord.exe", "obs64.exe", "unitycrashhandler64.exe", "unitycrashhandler32.exe",
}

TH32CS_SNAPPROCESS = 0x2
INVALID_HANDLE = ctypes.c_void_p(-1).value


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", DWORD), ("cntUsage", DWORD), ("th32ProcessID", DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", DWORD), ("cntThreads", DWORD),
                ("th32ParentProcessID", DWORD), ("pcPriClassBase", LONG), ("dwFlags", DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


def foto() -> list[tuple[int, str]]:
    """(pid, nome em minúsculas) de todos os executáveis abertos agora — só a lista do Windows, nada é aberto."""
    k = "kernel32"
    h = fn(k, "CreateToolhelp32Snapshot", HANDLE, DWORD, DWORD)(TH32CS_SNAPPROCESS, 0)
    if not h or h == INVALID_HANDLE:
        raise OSError(ctypes.get_last_error(), "CreateToolhelp32Snapshot")
    res: list[tuple[int, str]] = []
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        primeiro = fn(k, "Process32FirstW", BOOL, HANDLE, ctypes.POINTER(PROCESSENTRY32W))
        proximo = fn(k, "Process32NextW", BOOL, HANDLE, ctypes.POINTER(PROCESSENTRY32W))
        ok = primeiro(h, ctypes.byref(e))
        while ok:
            if e.szExeFile:
                res.append((int(e.th32ProcessID), e.szExeFile.lower()))
            ok = proximo(h, ctypes.byref(e))
    finally:
        fn(k, "CloseHandle", BOOL, HANDLE)(h)
    return res


def nomes_abertos() -> set[str]:
    """Nomes (em minúsculas) de todos os executáveis abertos agora."""
    return {nome for _, nome in foto()}


def pids(nome: str) -> set[int]:
    """Números (PID) dos programas abertos com este nome — usados só para achar a janela do jogo."""
    nome = nome.lower()
    return {pid for pid, n in foto() if n == nome}


def esta_aberto(nome: str) -> bool:
    return nome.lower() in nomes_abertos()


def novos(antes: set[str], depois: set[str]) -> list[str]:
    """Programas que apareceram depois de abrir o jogo (sugestões para "qual destes é o jogo?"), sem lançadores."""
    return sorted(n for n in depois - antes if n.endswith(".exe") and n not in NAO_SAO_JOGOS)
