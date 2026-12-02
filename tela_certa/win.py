"""Tipos e acesso preguiçoso às DLLs do Windows.

Nada aqui carrega DLL na importação: assim todos os módulos podem ser importados (e testados) fora do Windows.
As funções da API são configuradas (argtypes/restype) na primeira chamada, por fn()."""
from __future__ import annotations

import ctypes
import sys
import uuid

EH_WINDOWS = sys.platform == "win32"

BOOL = ctypes.c_int
UINT = ctypes.c_uint
DWORD = ctypes.c_uint32
WORD = ctypes.c_uint16
LONG = ctypes.c_int32
SHORT = ctypes.c_int16
HANDLE = HWND = HMONITOR = HDC = HICON = HINSTANCE = HMENU = ctypes.c_void_p
WPARAM = ctypes.c_size_t
LPARAM = LRESULT = ctypes.c_ssize_t
HRESULT = getattr(ctypes, "HRESULT", ctypes.c_long)          # no Windows, HRESULT de falha vira OSError
FUNCTYPE = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)   # convenção stdcall (igual a cdecl no 64 bits)


class POINT(ctypes.Structure):
    _fields_ = [("x", LONG), ("y", LONG)]


class RECT(ctypes.Structure):
    _fields_ = [("left", LONG), ("top", LONG), ("right", LONG), ("bottom", LONG)]

    def tupla(self) -> tuple[int, int, int, int]:
        """(x, y, largura, altura)"""
        return (self.left, self.top, self.right - self.left, self.bottom - self.top)


class MSG(ctypes.Structure):
    _fields_ = [("hwnd", HWND), ("message", UINT), ("wParam", WPARAM), ("lParam", LPARAM), ("time", DWORD),
                ("pt", POINT), ("lPrivate", DWORD)]


class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16), ("Data3", ctypes.c_uint16),
                ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def de(cls, texto: str) -> "GUID":
        return cls.from_buffer_copy(uuid.UUID(texto).bytes_le)


_dlls: dict[str, object] = {}
_fns: dict[tuple[str, str], object] = {}


def dll(nome: str):
    if nome not in _dlls:
        _dlls[nome] = ctypes.WinDLL(nome, use_last_error=True)
    return _dlls[nome]


def fn(biblioteca: str, nome: str, restype, *argtypes):
    """Função da API do Windows, com tipos definidos (configurada uma vez só)."""
    chave = (biblioteca, nome)
    f = _fns.get(chave)
    if f is None:
        f = getattr(dll(biblioteca), nome)
        f.restype = restype
        f.argtypes = list(argtypes)
        _fns[chave] = f
    return f


# WNDPROC e janela oculta (usados pela bandeja e pelo vigia)
WNDPROC = FUNCTYPE(LRESULT, HWND, UINT, WPARAM, LPARAM)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", HINSTANCE), ("hIcon", HICON), ("hCursor", HANDLE), ("hbrBackground", HANDLE),
                ("lpszMenuName", ctypes.c_wchar_p), ("lpszClassName", ctypes.c_wchar_p)]


def def_window_proc(hwnd, msg, wparam, lparam):
    return fn("user32", "DefWindowProcW", LRESULT, HWND, UINT, WPARAM, LPARAM)(hwnd, msg, wparam, lparam)


def criar_janela_oculta(nome_classe: str, proc) -> int | None:
    """Cria uma janela de nível superior invisível (recebe mensagens transmitidas, como WM_DISPLAYCHANGE).
    `proc` deve ser um WNDPROC mantido vivo por quem chama."""
    hinst = fn("kernel32", "GetModuleHandleW", HINSTANCE, ctypes.c_wchar_p)(None)
    wc = WNDCLASSW(lpfnWndProc=proc, hInstance=hinst, lpszClassName=nome_classe)
    fn("user32", "RegisterClassW", ctypes.c_uint16, ctypes.POINTER(WNDCLASSW))(ctypes.byref(wc))
    criar = fn("user32", "CreateWindowExW", HWND, DWORD, ctypes.c_wchar_p, ctypes.c_wchar_p, DWORD, ctypes.c_int,
               ctypes.c_int, ctypes.c_int, ctypes.c_int, HWND, HMENU, HINSTANCE, ctypes.c_void_p)
    return criar(0, nome_classe, nome_classe, 0, 0, 0, 0, 0, None, None, hinst, None) or None


def laco_de_mensagens() -> None:
    msg = MSG()
    obter = fn("user32", "GetMessageW", BOOL, ctypes.POINTER(MSG), HWND, UINT, UINT)
    traduzir = fn("user32", "TranslateMessage", BOOL, ctypes.POINTER(MSG))
    despachar = fn("user32", "DispatchMessageW", LRESULT, ctypes.POINTER(MSG))
    while obter(ctypes.byref(msg), None, 0, 0) > 0:
        traduzir(ctypes.byref(msg))
        despachar(ctypes.byref(msg))
