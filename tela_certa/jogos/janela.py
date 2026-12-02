"""Opção "Mover a janela do jogo para esta tela" (desligada por padrão, marcada por jogo).

Para jogos que lembram sozinhos a última tela (comum em jogos feitos em Unity): depois que o jogo abre, a janela dele
é levada para a tela escolhida, como o atalho Win+Shift+Seta faria.

O que este arquivo faz — e só ele no programa mexe na janela de um jogo:
- acha a janela pelo PID do jogo (o PID vem da mesma "foto" de processos por nome; nada é aberto);
- move e redimensiona a janela com SetWindowPos (a mesma coisa que arrastar a janela com o mouse).
Não abre o processo, não lê memória, não injeta nada. Mesmo assim, mexer na janela pode incomodar alguns anticheats,
por isso a opção vem desligada e a interface avisa para não usar em jogos online com anticheat."""
from __future__ import annotations

import ctypes
import threading
import time
from dataclasses import dataclass

from ..win import BOOL, DWORD, FUNCTYPE, HWND, LPARAM, RECT, fn

ESPERA_JANELA_S = 90       # até quanto tempo esperar a janela do jogo aparecer (depois do processo)
ASSENTAR_S = 2.0           # espera a janela "assentar" (jogos costumam se reposicionar logo ao abrir)
CONFERIR_S = 3.0           # depois de mover, confere se o jogo não voltou sozinho para a outra tela
TENTATIVAS = 4
TAMANHO_MINIMO = 300       # janelas menores que isto são telas de carregamento, avisos etc.


@dataclass(frozen=True)
class Retangulo:
    x: int
    y: int
    largura: int
    altura: int

    @property
    def direita(self) -> int:
        return self.x + self.largura

    @property
    def baixo(self) -> int:
        return self.y + self.altura

    def centro(self) -> tuple[int, int]:
        return (self.x + self.largura // 2, self.y + self.altura // 2)

    def contem(self, ponto: tuple[int, int]) -> bool:
        return self.x <= ponto[0] < self.direita and self.y <= ponto[1] < self.baixo


# ---------------------------------------------------------------- cálculo puro (testado no Linux)
def cobre_a_tela(janela: Retangulo, monitor: Retangulo, folga: int = 2) -> bool:
    """A janela ocupa a tela inteira (tela cheia em janela / sem bordas)?"""
    return (abs(janela.x - monitor.x) <= folga and abs(janela.y - monitor.y) <= folga
            and abs(janela.direita - monitor.direita) <= folga and abs(janela.baixo - monitor.baixo) <= folga)


def monitor_da_janela(janela: Retangulo, monitores: list[Retangulo]) -> Retangulo | None:
    """O monitor onde está o centro da janela (ou o que tem mais área dela)."""
    c = janela.centro()
    for m in monitores:
        if m.contem(c):
            return m

    def area(m: Retangulo) -> int:
        w = min(janela.direita, m.direita) - max(janela.x, m.x)
        h = min(janela.baixo, m.baixo) - max(janela.y, m.y)
        return max(0, w) * max(0, h)
    melhor = max(monitores, key=area, default=None)
    return melhor if melhor and area(melhor) > 0 else None


def novo_retangulo(janela: Retangulo, origem: Retangulo, destino: Retangulo, area_util: Retangulo) -> Retangulo:
    """Onde a janela deve ficar na tela de destino.
    - Ocupava a tela inteira (sem bordas): ocupa a tela de destino inteira.
    - Janela comum: mesmo lugar relativo, sem passar da área útil (fora da barra de tarefas); encolhe se não couber."""
    if cobre_a_tela(janela, origem):
        return destino
    largura = min(janela.largura, area_util.largura)
    altura = min(janela.altura, area_util.altura)
    x = area_util.x + (janela.x - origem.x)
    y = area_util.y + (janela.y - origem.y)
    x = max(area_util.x, min(x, area_util.direita - largura))
    y = max(area_util.y, min(y, area_util.baixo - altura))
    return Retangulo(x, y, largura, altura)


# ---------------------------------------------------------------- Windows
WNDENUMPROC = FUNCTYPE(BOOL, HWND, LPARAM)
GW_OWNER = 4
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x80
SW_RESTORE, SW_MAXIMIZE = 9, 3
SWP_NOZORDER, SWP_NOACTIVATE, SWP_NOOWNERZORDER, SWP_ASYNCWINDOWPOS = 0x4, 0x10, 0x200, 0x4000
MONITOR_DEFAULTTONEAREST = 2
DPI_POR_MONITOR_V2 = ctypes.c_void_p(-4)   # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", DWORD),
                ("szDevice", ctypes.c_wchar * 32)]


def _ret(rc: RECT) -> Retangulo:
    return Retangulo(*rc.tupla())


def _pixels_reais() -> None:
    """Nesta thread, coordenadas em pixels reais em todas as telas (zoom diferente em cada tela não atrapalha)."""
    try:
        fn("user32", "SetThreadDpiAwarenessContext", ctypes.c_void_p, ctypes.c_void_p)(DPI_POR_MONITOR_V2)
    except (AttributeError, OSError):
        pass   # Windows antigo: segue com o modo do processo


def _janelas_do_jogo(pids: set[int]) -> list[tuple[int, Retangulo]]:
    """Janelas principais visíveis dos PIDs do jogo, maiores primeiro."""
    u = "user32"
    visivel = fn(u, "IsWindowVisible", BOOL, HWND)
    dono = fn(u, "GetWindow", HWND, HWND, ctypes.c_uint)
    pid_de = fn(u, "GetWindowThreadProcessId", DWORD, HWND, ctypes.POINTER(DWORD))
    estilo = fn(u, "GetWindowLongW", ctypes.c_long, HWND, ctypes.c_int)
    retangulo = fn(u, "GetWindowRect", BOOL, HWND, ctypes.POINTER(RECT))
    achadas: list[tuple[int, Retangulo]] = []

    def cada(hwnd, _lp):
        if not visivel(hwnd) or dono(hwnd, GW_OWNER) or estilo(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
            return True
        pid = DWORD()
        pid_de(hwnd, ctypes.byref(pid))
        if pid.value in pids:
            rc = RECT()
            if retangulo(hwnd, ctypes.byref(rc)):
                r = _ret(rc)
                if r.largura >= TAMANHO_MINIMO and r.altura >= TAMANHO_MINIMO:
                    achadas.append((hwnd, r))
        return True

    cb = WNDENUMPROC(cada)
    fn(u, "EnumWindows", BOOL, WNDENUMPROC, LPARAM)(cb, 0)
    return sorted(achadas, key=lambda a: -(a[1].largura * a[1].altura))


def _monitores() -> dict[str, tuple[Retangulo, Retangulo]]:
    """{"\\\\.\\DISPLAY1": (tela inteira, área útil)} em pixels reais."""
    from ..telas.displayconfig import MONITORENUMPROC
    res: dict[str, tuple[Retangulo, Retangulo]] = {}
    info_fn = fn("user32", "GetMonitorInfoW", BOOL, ctypes.c_void_p, ctypes.POINTER(MONITORINFOEXW))

    def cada(hmon, _hdc, _rc, _lp):
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if info_fn(hmon, ctypes.byref(mi)):
            res[mi.szDevice] = (_ret(mi.rcMonitor), _ret(mi.rcWork))
        return True

    cb = MONITORENUMPROC(cada)
    fn("user32", "EnumDisplayMonitors", BOOL, ctypes.c_void_p, ctypes.c_void_p, MONITORENUMPROC, LPARAM)(None, None, cb, 0)
    return res


def _gdi_da_tela(chave: str) -> str:
    from ..telas import displayconfig as DC
    lay = DC.ler()
    i = lay.indice_da_tela(chave)
    return (lay.info[i].get("gdi") or "") if i is not None else ""


def _mover(hwnd: int, alvo: Retangulo) -> bool:
    u = "user32"
    maximizada = bool(fn(u, "IsZoomed", BOOL, HWND)(hwnd))
    mostrar = fn(u, "ShowWindow", BOOL, HWND, ctypes.c_int)
    if maximizada:
        mostrar(hwnd, SW_RESTORE)
    ok = bool(fn(u, "SetWindowPos", BOOL, HWND, HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                 ctypes.c_uint)(hwnd, None, alvo.x, alvo.y, alvo.largura, alvo.altura,
                                SWP_NOZORDER | SWP_NOACTIVATE | SWP_NOOWNERZORDER
                                | (0 if maximizada else SWP_ASYNCWINDOWPOS)))   # maximizada: espera mover antes
    if maximizada:
        mostrar(hwnd, SW_MAXIMIZE)   # maximiza de novo, agora na tela certa
    return ok


def levar_para_tela(processo: str, chave_tela: str, parar: threading.Event, pids_fn=None) -> str:
    """Espera a janela do jogo e a leva para a tela escolhida. Devolve um resumo para o log:
    'movida', 'ja_estava', 'sem_janela', 'sem_tela' ou 'falhou'."""
    from . import processos as P
    pids_fn = pids_fn or P.pids
    _pixels_reais()
    gdi = _gdi_da_tela(chave_tela)
    fim = time.monotonic() + ESPERA_JANELA_S
    movidas = 0
    while time.monotonic() < fim and not parar.is_set():
        try:
            monitores = _monitores()
            janelas = _janelas_do_jogo(pids_fn(processo))
        except OSError:
            janelas, monitores = [], {}
        if gdi not in monitores:
            return "sem_tela"
        if not janelas:
            parar.wait(0.5)
            continue
        destino, util = monitores[gdi]
        hwnd, r = janelas[0]
        if destino.contem(r.centro()):
            if movidas:
                # já movemos: confere mais uma vez se o jogo não a puxou de volta
                if parar.wait(CONFERIR_S):
                    break
                janelas = _janelas_do_jogo(pids_fn(processo))
                if janelas and destino.contem(janelas[0][1].centro()):
                    return "movida"
                continue
            return "ja_estava"
        if movidas >= TENTATIVAS:
            return "falhou"
        if parar.wait(ASSENTAR_S):
            break
        janelas = _janelas_do_jogo(pids_fn(processo))
        if not janelas:
            continue
        hwnd, r = janelas[0]
        origem = monitor_da_janela(r, [m for m, _ in monitores.values()]) or r
        _mover(hwnd, novo_retangulo(r, origem, destino, util))   # assíncrono: um jogo travado não trava o programa
        movidas += 1
        parar.wait(0.7)
    return "sem_janela" if not movidas else "falhou"
