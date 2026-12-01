"""Ícone na bandeja do sistema (perto do relógio) com a API do Windows via ctypes (mesma abordagem da Central).

Roda numa thread própria com o loop de mensagens do Windows. O menu do botão direito é montado a partir de
`self.itens` (lista atualizada pela janela) e as escolhas viram ações na fila `self.acoes`, que a janela
consulta periodicamente — o Tk não pode ser chamado de outra thread."""
from __future__ import annotations

import ctypes
import os
import queue
import threading

from .idioma import t
from .win import (BOOL, DWORD, HICON, HINSTANCE, HMENU, HWND, LPARAM, POINT, UINT, WPARAM, WNDPROC, criar_janela_oculta,
                  def_window_proc, fn, laco_de_mensagens)

WM_DESTROY, WM_CLOSE, WM_USER = 0x0002, 0x0010, 0x0400
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
NIN_BALLOONUSERCLICK = WM_USER + 5
WM_BANDEJA = WM_USER + 20
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
MF_STRING, MF_GRAYED, MF_CHECKED, MF_SEPARATOR = 0x0, 0x1, 0x8, 0x800
TPM_RETURNCMD, TPM_NONOTIFY, TPM_RIGHTBUTTON = 0x100, 0x80, 0x2


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", DWORD), ("hWnd", HWND), ("uID", UINT), ("uFlags", UINT),
                ("uCallbackMessage", UINT), ("hIcon", HICON), ("szTip", ctypes.c_wchar * 128),
                ("dwState", DWORD), ("dwStateMask", DWORD), ("szInfo", ctypes.c_wchar * 256),
                ("uVersion", UINT), ("szInfoTitle", ctypes.c_wchar * 64), ("dwInfoFlags", DWORD),
                ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", HICON)]


def _notificar(acao: int, nid) -> None:
    fn("shell32", "Shell_NotifyIconW", BOOL, DWORD, ctypes.POINTER(NOTIFYICONDATAW))(acao, ctypes.byref(nid))


class Bandeja:
    """b = Bandeja(...); b.iniciar(); b.itens = [(texto, acao|None, marcado), None (separador), ...]
    Ações chegam em b.acoes: 'abrir', 'sair', 'balao' (clicou no aviso) ou a string de ação de um item."""

    def __init__(self, dica: str, texto_abrir: str, arquivo_icone: str, nome_classe: str):
        self.dica, self.texto_abrir = dica, texto_abrir
        self.arquivo_icone, self.nome_classe = arquivo_icone, nome_classe
        self.itens: list = []
        self.acoes: queue.Queue[str] = queue.Queue()
        self._hwnd = None
        self._nid = None
        self._pronto = threading.Event()
        self._proc = WNDPROC(self._wndproc)

    def iniciar(self) -> bool:
        threading.Thread(target=self._loop, daemon=True, name="bandeja").start()
        self._pronto.wait(5)
        return self._hwnd is not None

    def atualizar_dica(self, dica: str) -> None:
        self.dica = dica
        if self._nid:
            self._nid.szTip = dica[:127]
            self._nid.uFlags = NIF_TIP
            _notificar(NIM_MODIFY, self._nid)

    def aviso(self, titulo: str, texto: str) -> None:
        if self._nid:
            self._nid.szInfoTitle = titulo[:63]
            self._nid.szInfo = texto[:255]
            self._nid.dwInfoFlags = 1
            self._nid.uFlags = NIF_INFO
            _notificar(NIM_MODIFY, self._nid)

    def remover(self) -> None:
        if self._nid:
            _notificar(NIM_DELETE, self._nid)
            self._nid = None
        if self._hwnd:
            fn("user32", "PostMessageW", BOOL, HWND, UINT, WPARAM, LPARAM)(self._hwnd, WM_CLOSE, 0, 0)

    # ---------------------------------------------------------------- interno
    def _loop(self):
        self._hwnd = criar_janela_oculta(f"{self.nome_classe}{os.getpid()}", self._proc)
        if not self._hwnd:
            self._pronto.set()
            return
        hinst = fn("kernel32", "GetModuleHandleW", HINSTANCE, ctypes.c_wchar_p)(None)
        icone = (fn("shell32", "ExtractIconW", HICON, HINSTANCE, ctypes.c_wchar_p, UINT)(hinst, self.arquivo_icone, 0)
                 or fn("user32", "LoadIconW", HICON, HINSTANCE, ctypes.c_void_p)(None, ctypes.c_void_p(32512)))
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd, nid.uID = self._hwnd, 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_BANDEJA
        nid.hIcon = icone
        nid.szTip = self.dica[:127]
        _notificar(NIM_ADD, nid)
        self._nid = nid
        self._pronto.set()
        laco_de_mensagens()

    def _menu(self, hwnd):
        u = "user32"
        menu = fn(u, "CreatePopupMenu", HMENU)()
        anexar = fn(u, "AppendMenuW", BOOL, HMENU, UINT, ctypes.c_size_t, ctypes.c_wchar_p)
        acoes = {1: "abrir", 2: "sair"}
        prox = 100
        for item in list(self.itens):
            if item is None:
                anexar(menu, MF_SEPARATOR, 0, None)
                continue
            texto, acao, marcado = item
            flags = MF_STRING | (MF_CHECKED if marcado else 0) | (MF_GRAYED if acao is None else 0)
            anexar(menu, flags, prox, texto)
            if acao:
                acoes[prox] = acao
            prox += 1
        if self.itens:
            anexar(menu, MF_SEPARATOR, 0, None)
        anexar(menu, MF_STRING, 1, self.texto_abrir)
        anexar(menu, MF_STRING, 2, t("Exit", "Sair"))
        pt = POINT()
        fn(u, "GetCursorPos", BOOL, ctypes.POINTER(POINT))(ctypes.byref(pt))
        fn(u, "SetForegroundWindow", BOOL, HWND)(hwnd)
        cmd = fn(u, "TrackPopupMenu", BOOL, HMENU, UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, HWND, ctypes.c_void_p)(
            menu, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, pt.x, pt.y, 0, hwnd, None)
        fn(u, "DestroyMenu", BOOL, HMENU)(menu)
        if cmd in acoes:
            self.acoes.put(acoes[cmd])

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_BANDEJA:
            evento = lparam & 0xFFFF
            if evento in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                self.acoes.put("abrir")
            elif evento == WM_RBUTTONUP:
                self._menu(hwnd)
            elif evento == NIN_BALLOONUSERCLICK:
                self.acoes.put("balao")
            return 0
        if msg == WM_CLOSE:
            if self._nid:
                _notificar(NIM_DELETE, self._nid)
                self._nid = None
            fn("user32", "DestroyWindow", BOOL, HWND)(hwnd)
            return 0
        if msg == WM_DESTROY:
            fn("user32", "PostQuitMessage", None, ctypes.c_int)(0)
            return 0
        return def_window_proc(hwnd, msg, wparam, lparam)
