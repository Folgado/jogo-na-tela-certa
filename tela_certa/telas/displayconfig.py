"""Layout das telas (monitores): ler, salvar, tornar uma tela a principal, desligar as outras e restaurar.

Usa a API de configuração de vídeo do Windows (QueryDisplayConfig / SetDisplayConfig / DisplayConfigGetDeviceInfo)
via ctypes, sem administrador. Se SetDisplayConfig recusar a troca do monitor principal, tenta o caminho antigo
(ChangeDisplaySettingsExW com CDS_SET_PRIMARY).

Organização:
- estruturas do Windows (ctypes puro: dá para criar e testar em qualquer sistema);
- lógica pura sobre um Layout (tornar principal, só esta tela, serializar, remapear adaptadores) — testada no Linux;
- chamadas ao Windows (ler, aplicar, nomes, retângulos) — só funcionam no Windows e carregam as DLLs na hora.

Glossário (só no código; a interface fala "tela"): path = ligação fonte→monitor; mode = resolução/posição;
LUID = identificador da placa de vídeo, que MUDA a cada reinício do PC (por isso o remapeamento)."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass, field

from ..win import BOOL, DWORD, FUNCTYPE, HDC, HMONITOR, HWND, LONG, LPARAM, RECT, SHORT, WORD, fn

# ---------------------------------------------------------------- estruturas (wingdi.h)
UINT32 = ctypes.c_uint32
INT32 = ctypes.c_int32


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", DWORD), ("HighPart", LONG)]

    def chave(self) -> tuple[int, int]:
        return (int(self.LowPart), int(self.HighPart))


class DISPLAYCONFIG_RATIONAL(ctypes.Structure):
    _fields_ = [("Numerator", UINT32), ("Denominator", UINT32)]


class DISPLAYCONFIG_PATH_SOURCE_INFO(ctypes.Structure):
    _fields_ = [("adapterId", LUID), ("id", UINT32), ("modeInfoIdx", UINT32), ("statusFlags", UINT32)]


class DISPLAYCONFIG_PATH_TARGET_INFO(ctypes.Structure):
    _fields_ = [("adapterId", LUID), ("id", UINT32), ("modeInfoIdx", UINT32), ("outputTechnology", UINT32),
                ("rotation", UINT32), ("scaling", UINT32), ("refreshRate", DISPLAYCONFIG_RATIONAL),
                ("scanLineOrdering", UINT32), ("targetAvailable", BOOL), ("statusFlags", UINT32)]


class DISPLAYCONFIG_PATH_INFO(ctypes.Structure):
    _fields_ = [("sourceInfo", DISPLAYCONFIG_PATH_SOURCE_INFO), ("targetInfo", DISPLAYCONFIG_PATH_TARGET_INFO),
                ("flags", UINT32)]


class DISPLAYCONFIG_2DREGION(ctypes.Structure):
    _fields_ = [("cx", UINT32), ("cy", UINT32)]


class DISPLAYCONFIG_VIDEO_SIGNAL_INFO(ctypes.Structure):
    _fields_ = [("pixelRate", ctypes.c_uint64), ("hSyncFreq", DISPLAYCONFIG_RATIONAL),
                ("vSyncFreq", DISPLAYCONFIG_RATIONAL), ("activeSize", DISPLAYCONFIG_2DREGION),
                ("totalSize", DISPLAYCONFIG_2DREGION), ("videoStandard", UINT32), ("scanLineOrdering", UINT32)]


class DISPLAYCONFIG_TARGET_MODE(ctypes.Structure):
    _fields_ = [("targetVideoSignalInfo", DISPLAYCONFIG_VIDEO_SIGNAL_INFO)]


class POINTL(ctypes.Structure):
    _fields_ = [("x", LONG), ("y", LONG)]


class RECTL(ctypes.Structure):
    _fields_ = [("left", LONG), ("top", LONG), ("right", LONG), ("bottom", LONG)]


class DISPLAYCONFIG_SOURCE_MODE(ctypes.Structure):
    _fields_ = [("width", UINT32), ("height", UINT32), ("pixelFormat", UINT32), ("position", POINTL)]


class DISPLAYCONFIG_DESKTOP_IMAGE_INFO(ctypes.Structure):
    _fields_ = [("PathSourceSize", POINTL), ("DesktopImageRegion", RECTL), ("DesktopImageClip", RECTL)]


class _MODE_UNION(ctypes.Union):
    _fields_ = [("targetMode", DISPLAYCONFIG_TARGET_MODE), ("sourceMode", DISPLAYCONFIG_SOURCE_MODE),
                ("desktopImageInfo", DISPLAYCONFIG_DESKTOP_IMAGE_INFO)]


class DISPLAYCONFIG_MODE_INFO(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("infoType", UINT32), ("id", UINT32), ("adapterId", LUID), ("u", _MODE_UNION)]


class DISPLAYCONFIG_DEVICE_INFO_HEADER(ctypes.Structure):
    _fields_ = [("type", UINT32), ("size", UINT32), ("adapterId", LUID), ("id", UINT32)]


class DISPLAYCONFIG_SOURCE_DEVICE_NAME(ctypes.Structure):
    _fields_ = [("header", DISPLAYCONFIG_DEVICE_INFO_HEADER), ("viewGdiDeviceName", ctypes.c_wchar * 32)]


class DISPLAYCONFIG_TARGET_DEVICE_NAME(ctypes.Structure):
    _fields_ = [("header", DISPLAYCONFIG_DEVICE_INFO_HEADER), ("flags", UINT32), ("outputTechnology", UINT32),
                ("edidManufactureId", ctypes.c_uint16), ("edidProductCodeId", ctypes.c_uint16),
                ("connectorInstance", UINT32), ("monitorFriendlyDeviceName", ctypes.c_wchar * 64),
                ("monitorDevicePath", ctypes.c_wchar * 128)]


# Tamanhos documentados (x86 e x64 iguais). Conferidos nos testes.
TAMANHOS = {DISPLAYCONFIG_PATH_INFO: 72, DISPLAYCONFIG_MODE_INFO: 64, DISPLAYCONFIG_PATH_SOURCE_INFO: 20,
            DISPLAYCONFIG_PATH_TARGET_INFO: 48, DISPLAYCONFIG_VIDEO_SIGNAL_INFO: 48, DISPLAYCONFIG_SOURCE_MODE: 20,
            DISPLAYCONFIG_DESKTOP_IMAGE_INFO: 40, DISPLAYCONFIG_DEVICE_INFO_HEADER: 20,
            DISPLAYCONFIG_SOURCE_DEVICE_NAME: 84, DISPLAYCONFIG_TARGET_DEVICE_NAME: 420}

QDC_ALL_PATHS = 0x1
QDC_ONLY_ACTIVE_PATHS = 0x2
DISPLAYCONFIG_PATH_ACTIVE = 0x1
MODO_FONTE, MODO_ALVO, MODO_IMAGEM = 1, 2, 3
IDX_INVALIDO = 0xFFFFFFFF
SDC_USE_SUPPLIED_DISPLAY_CONFIG = 0x20
SDC_VALIDATE = 0x40
SDC_APPLY = 0x80
SDC_SAVE_TO_DATABASE = 0x200
SDC_ALLOW_CHANGES = 0x400
FLAGS_APLICAR = SDC_APPLY | SDC_USE_SUPPLIED_DISPLAY_CONFIG | SDC_ALLOW_CHANGES | SDC_SAVE_TO_DATABASE
ERROR_SUCCESS = 0
ERROR_INSUFFICIENT_BUFFER = 122
GET_SOURCE_NAME, GET_TARGET_NAME = 1, 2


# ---------------------------------------------------------------- lógica pura
@dataclass
class Tela:
    """Uma tela ligada, como a pessoa vê. `chave` é estável (caminho do dispositivo do monitor)."""
    chave: str
    nome: str
    largura: int
    altura: int
    hz: int
    x: int
    y: int
    principal: bool
    gdi: str = ""          # \\.\DISPLAY1 (muda; usado só na hora)


@dataclass
class Layout:
    """Fotografia completa das telas: paths + modes (exatamente como o Windows devolveu) e, para cada path,
    o nome amigável, o caminho estável do monitor e o nome GDI."""
    paths: list = field(default_factory=list)      # [DISPLAYCONFIG_PATH_INFO]
    modes: list = field(default_factory=list)      # [DISPLAYCONFIG_MODE_INFO]
    info: list = field(default_factory=list)       # [{"nome", "caminho", "gdi"}] paralelo a paths

    # ------------------------------------------------ serialização (para layout_pendente.json)
    def para_dict(self) -> dict:
        return {"versao": 1,
                "paths": [bytes(p).hex() for p in self.paths],
                "modes": [bytes(m).hex() for m in self.modes],
                "info": [dict(i) for i in self.info]}

    @classmethod
    def de_dict(cls, d: dict) -> "Layout":
        if not isinstance(d, dict) or d.get("versao") != 1:
            raise ValueError("layout em formato desconhecido")
        paths = [_de_hex(DISPLAYCONFIG_PATH_INFO, h) for h in d.get("paths", [])]
        modes = [_de_hex(DISPLAYCONFIG_MODE_INFO, h) for h in d.get("modes", [])]
        info = [i if isinstance(i, dict) else {} for i in d.get("info", [])]
        info += [{} for _ in range(len(paths) - len(info))]
        lay = cls(paths, modes, info[:len(paths)])
        lay.validar()
        return lay

    def copia(self) -> "Layout":
        return Layout([_copiar(p) for p in self.paths], [_copiar(m) for m in self.modes], [dict(i) for i in self.info])

    def validar(self) -> None:
        """Índices dentro do limite (um arquivo corrompido nunca chega ao Windows)."""
        n = len(self.modes)
        if not self.paths:
            raise ValueError("layout vazio")
        for p in self.paths:
            for idx in (p.sourceInfo.modeInfoIdx, p.targetInfo.modeInfoIdx):
                if idx != IDX_INVALIDO and idx >= n:
                    raise ValueError("índice de modo fora do limite")

    # ------------------------------------------------ leitura amigável
    def ativos(self) -> list[int]:
        return [i for i, p in enumerate(self.paths) if p.flags & DISPLAYCONFIG_PATH_ACTIVE]

    def chave_do_path(self, i: int) -> str:
        p = self.paths[i]
        caminho = (self.info[i] if i < len(self.info) else {}).get("caminho") or ""
        return caminho or f"alvo:{p.targetInfo.id}"

    def modo_fonte(self, i: int):
        idx = self.paths[i].sourceInfo.modeInfoIdx
        if idx == IDX_INVALIDO or idx >= len(self.modes) or self.modes[idx].infoType != MODO_FONTE:
            return None
        return self.modes[idx]

    def telas(self) -> list[Tela]:
        res = []
        for i in self.ativos():
            m = self.modo_fonte(i)
            if m is None:
                continue
            p = self.paths[i]
            sm = m.sourceMode
            rr = p.targetInfo.refreshRate
            hz = round(rr.Numerator / rr.Denominator) if rr.Denominator else 0
            info = self.info[i] if i < len(self.info) else {}
            res.append(Tela(self.chave_do_path(i), info.get("nome") or "", int(sm.width), int(sm.height), hz,
                            int(sm.position.x), int(sm.position.y), sm.position.x == 0 and sm.position.y == 0,
                            info.get("gdi") or ""))
        return sorted(res, key=lambda t: (not t.principal, t.x, t.y))

    def indice_da_tela(self, chave: str) -> int | None:
        return next((i for i in self.ativos() if self.chave_do_path(i) == chave and self.modo_fonte(i) is not None), None)


def _de_hex(tipo, h: str):
    dados = bytes.fromhex(h)
    if len(dados) != ctypes.sizeof(tipo):
        raise ValueError("tamanho de estrutura errado")
    return tipo.from_buffer_copy(dados)


def _copiar(estrutura):
    return type(estrutura).from_buffer_copy(bytes(estrutura))


def deslocar(posicoes: list[tuple[int, int]], escolhida: int) -> list[tuple[int, int]]:
    """Leva a tela `escolhida` para (0,0) mantendo as posições relativas de todas (o principal é o que está em 0,0)."""
    dx, dy = posicoes[escolhida]
    return [(x - dx, y - dy) for x, y in posicoes]


def tornar_principal(layout: Layout, chave: str) -> Layout:
    """Novo layout em que a tela `chave` é a principal. As telas continuam no mesmo lugar uma em relação à outra."""
    i = layout.indice_da_tela(chave)
    if i is None:
        raise KeyError(chave)
    novo = layout.copia()
    idx_fontes = sorted({p.sourceInfo.modeInfoIdx for k, p in enumerate(novo.paths)
                         if k in novo.ativos() and novo.modo_fonte(k) is not None})
    escolhida = idx_fontes.index(novo.paths[i].sourceInfo.modeInfoIdx)
    posicoes = [(novo.modes[j].sourceMode.position.x, novo.modes[j].sourceMode.position.y) for j in idx_fontes]
    for j, (x, y) in zip(idx_fontes, deslocar(posicoes, escolhida)):
        novo.modes[j].sourceMode.position.x = x
        novo.modes[j].sourceMode.position.y = y
    return novo


def so_esta(layout: Layout, chave: str) -> Layout:
    """Novo layout com só a tela `chave` ligada (as outras ficam fora da área de trabalho) e ela como principal.
    Os modos são compactados e os índices refeitos, para o Windows receber só o que é usado."""
    i = layout.indice_da_tela(chave)
    if i is None:
        raise KeyError(chave)
    base = tornar_principal(layout, chave)
    p = _copiar(base.paths[i])
    novos_modes, mapa = [], {}
    for campo in ("sourceInfo", "targetInfo"):
        info = getattr(p, campo)
        idx = info.modeInfoIdx
        if idx != IDX_INVALIDO:
            if idx not in mapa:
                mapa[idx] = len(novos_modes)
                novos_modes.append(_copiar(base.modes[idx]))
            info.modeInfoIdx = mapa[idx]
    return Layout([p], novos_modes, [dict(base.info[i])])


def remapear_adaptadores(salvo: Layout, atual_por_caminho: dict[str, tuple[int, int]]) -> Layout:
    """Depois de reiniciar o PC, o identificador da placa de vídeo (LUID) muda. Troca os LUIDs antigos pelos atuais,
    descobertos pelo caminho estável de cada monitor. LUIDs sem correspondência ficam como estão."""
    mapa: dict[tuple[int, int], tuple[int, int]] = {}
    for i, p in enumerate(salvo.paths):
        caminho = (salvo.info[i] if i < len(salvo.info) else {}).get("caminho")
        if caminho and caminho in atual_por_caminho:
            mapa[p.targetInfo.adapterId.chave()] = atual_por_caminho[caminho]
            mapa.setdefault(p.sourceInfo.adapterId.chave(), atual_por_caminho[caminho])
    novo = salvo.copia()

    def troca(luid: LUID):
        alvo = mapa.get(luid.chave())
        if alvo:
            luid.LowPart, luid.HighPart = alvo

    for p in novo.paths:
        troca(p.sourceInfo.adapterId)
        troca(p.targetInfo.adapterId)
    for m in novo.modes:
        troca(m.adapterId)
    return novo


def mesmo_layout(a: Layout, b: Layout) -> bool:
    """As mesmas telas ligadas, nas mesmas posições e resoluções (para saber se a restauração deu certo)."""
    def resumo(lay: Layout):
        return sorted((t.chave, t.x, t.y, t.largura, t.altura) for t in lay.telas())
    return resumo(a) == resumo(b)


# ---------------------------------------------------------------- Windows: leitura
def _consultar(flags: int) -> tuple[list, list]:
    tamanhos = fn("user32", "GetDisplayConfigBufferSizes", LONG, UINT32, ctypes.POINTER(UINT32), ctypes.POINTER(UINT32))
    consulta = fn("user32", "QueryDisplayConfig", LONG, UINT32, ctypes.POINTER(UINT32), ctypes.c_void_p,
                  ctypes.POINTER(UINT32), ctypes.c_void_p, ctypes.c_void_p)
    for _ in range(5):   # as telas podem mudar entre as duas chamadas: tenta de novo
        np_, nm = UINT32(), UINT32()
        r = tamanhos(flags, ctypes.byref(np_), ctypes.byref(nm))
        if r != ERROR_SUCCESS:
            raise OSError(r, "GetDisplayConfigBufferSizes")
        paths = (DISPLAYCONFIG_PATH_INFO * max(1, np_.value))()
        modes = (DISPLAYCONFIG_MODE_INFO * max(1, nm.value))()
        r = consulta(flags, ctypes.byref(np_), paths, ctypes.byref(nm), modes, None)
        if r == ERROR_INSUFFICIENT_BUFFER:
            continue
        if r != ERROR_SUCCESS:
            raise OSError(r, "QueryDisplayConfig")
        return [_copiar(p) for p in paths[:np_.value]], [_copiar(m) for m in modes[:nm.value]]
    raise OSError(ERROR_INSUFFICIENT_BUFFER, "QueryDisplayConfig")


def _info_do_path(p) -> dict:
    obter = fn("user32", "DisplayConfigGetDeviceInfo", LONG, ctypes.c_void_p)
    res = {"nome": "", "caminho": "", "gdi": ""}
    alvo = DISPLAYCONFIG_TARGET_DEVICE_NAME()
    alvo.header = DISPLAYCONFIG_DEVICE_INFO_HEADER(GET_TARGET_NAME, ctypes.sizeof(alvo), p.targetInfo.adapterId,
                                                   p.targetInfo.id)
    if obter(ctypes.byref(alvo)) == ERROR_SUCCESS:
        res["nome"] = alvo.monitorFriendlyDeviceName
        res["caminho"] = alvo.monitorDevicePath
    fonte = DISPLAYCONFIG_SOURCE_DEVICE_NAME()
    fonte.header = DISPLAYCONFIG_DEVICE_INFO_HEADER(GET_SOURCE_NAME, ctypes.sizeof(fonte), p.sourceInfo.adapterId,
                                                    p.sourceInfo.id)
    if obter(ctypes.byref(fonte)) == ERROR_SUCCESS:
        res["gdi"] = fonte.viewGdiDeviceName
    return res


def ler() -> Layout:
    """Layout atual: só as telas ligadas, com nomes."""
    paths, modes = _consultar(QDC_ONLY_ACTIVE_PATHS)
    return Layout(paths, modes, [_info_do_path(p) for p in paths])


def adaptadores_atuais() -> dict[str, tuple[int, int]]:
    """{caminho do monitor: LUID atual da placa} de todos os monitores conectados (ligados ou não)."""
    paths, _ = _consultar(QDC_ALL_PATHS)
    res: dict[str, tuple[int, int]] = {}
    for p in paths:
        if not p.targetInfo.targetAvailable:
            continue
        caminho = _info_do_path(p)["caminho"]
        if caminho:
            res.setdefault(caminho, p.targetInfo.adapterId.chave())
    return res


# ---------------------------------------------------------------- Windows: aplicar
def _set(layout: Layout, flags: int) -> int:
    layout.validar()
    aplicar = fn("user32", "SetDisplayConfig", LONG, UINT32, ctypes.c_void_p, UINT32, ctypes.c_void_p, UINT32)
    paths = (DISPLAYCONFIG_PATH_INFO * len(layout.paths))(*layout.paths)
    modes = (DISPLAYCONFIG_MODE_INFO * max(1, len(layout.modes)))(*layout.modes)
    return int(aplicar(len(layout.paths), paths, len(layout.modes), modes if layout.modes else None, flags))


def aplicar(layout: Layout) -> int:
    """Aplica um layout completo. Devolve o código do Windows (0 = deu certo). Testa antes (SDC_VALIDATE)."""
    r = _set(layout, SDC_VALIDATE | SDC_USE_SUPPLIED_DISPLAY_CONFIG | SDC_ALLOW_CHANGES)
    if r != ERROR_SUCCESS:
        return r
    return _set(layout, FLAGS_APLICAR)


def restaurar(salvo: Layout) -> int:
    """Põe as telas exatamente como estavam. Se o PC reiniciou no meio (placa com outro LUID), remapeia e tenta de novo."""
    r = aplicar(salvo)
    if r == ERROR_SUCCESS:
        return r
    try:
        return aplicar(remapear_adaptadores(salvo, adaptadores_atuais()))
    except (OSError, ValueError):
        return r


# ---------------------------------------------------------------- Windows: caminho alternativo (ChangeDisplaySettingsExW)
class DEVMODEW(ctypes.Structure):
    _fields_ = [("dmDeviceName", ctypes.c_wchar * 32), ("dmSpecVersion", WORD), ("dmDriverVersion", WORD),
                ("dmSize", WORD), ("dmDriverExtra", WORD), ("dmFields", DWORD),
                ("dmPositionX", LONG), ("dmPositionY", LONG), ("dmDisplayOrientation", DWORD),
                ("dmDisplayFixedOutput", DWORD),
                ("dmColor", SHORT), ("dmDuplex", SHORT), ("dmYResolution", SHORT), ("dmTTOption", SHORT),
                ("dmCollate", SHORT), ("dmFormName", ctypes.c_wchar * 32), ("dmLogPixels", WORD),
                ("dmBitsPerPel", DWORD), ("dmPelsWidth", DWORD), ("dmPelsHeight", DWORD), ("dmDisplayFlags", DWORD),
                ("dmDisplayFrequency", DWORD), ("dmICMMethod", DWORD), ("dmICMIntent", DWORD),
                ("dmMediaType", DWORD), ("dmDitherType", DWORD), ("dmReserved1", DWORD), ("dmReserved2", DWORD),
                ("dmPanningWidth", DWORD), ("dmPanningHeight", DWORD)]


ENUM_CURRENT_SETTINGS = 0xFFFFFFFF
DM_POSITION = 0x20
CDS_UPDATEREGISTRY = 0x1
CDS_SET_PRIMARY = 0x10
CDS_NORESET = 0x10000000
DISP_CHANGE_SUCCESSFUL = 0


def tornar_principal_alternativo(layout: Layout, chave: str) -> int:
    """Plano B para trocar o principal: grava a posição nova de cada tela no registro (sem aplicar) e aplica tudo
    de uma vez no final. Devolve 0 se deu certo."""
    novo = tornar_principal(layout, chave)
    alvo = novo.indice_da_tela(chave)
    ler_modo = fn("user32", "EnumDisplaySettingsW", BOOL, ctypes.c_wchar_p, DWORD, ctypes.POINTER(DEVMODEW))
    mudar = fn("user32", "ChangeDisplaySettingsExW", LONG, ctypes.c_wchar_p, ctypes.POINTER(DEVMODEW), HWND, DWORD,
               ctypes.c_void_p)
    feitos = set()
    ordem = [alvo] + [i for i in novo.ativos() if i != alvo]   # o novo principal primeiro
    for i in ordem:
        gdi = novo.info[i].get("gdi") if i < len(novo.info) else ""
        m = novo.modo_fonte(i)
        if not gdi or m is None or gdi in feitos:
            continue
        feitos.add(gdi)
        dm = DEVMODEW()
        dm.dmSize = ctypes.sizeof(DEVMODEW)
        if not ler_modo(gdi, ENUM_CURRENT_SETTINGS, ctypes.byref(dm)):
            return -1
        dm.dmFields = DM_POSITION
        dm.dmPositionX, dm.dmPositionY = m.sourceMode.position.x, m.sourceMode.position.y
        flags = CDS_UPDATEREGISTRY | CDS_NORESET | (CDS_SET_PRIMARY if i == alvo else 0)
        r = mudar(gdi, ctypes.byref(dm), None, flags, None)
        if r != DISP_CHANGE_SUCCESSFUL:
            return int(r)
    return int(mudar(None, None, None, 0, None))


# ---------------------------------------------------------------- Windows: onde fica cada tela (para "Identificar")
class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", DWORD),
                ("szDevice", ctypes.c_wchar * 32)]


MONITORENUMPROC = FUNCTYPE(BOOL, HMONITOR, HDC, ctypes.POINTER(RECT), LPARAM)


def retangulos() -> dict[str, tuple[int, int, int, int]]:
    """{"\\\\.\\DISPLAY1": (x, y, largura, altura)} nas coordenadas que a janela do programa usa."""
    res: dict[str, tuple[int, int, int, int]] = {}
    info_fn = fn("user32", "GetMonitorInfoW", BOOL, HMONITOR, ctypes.POINTER(MONITORINFOEXW))

    def cada(hmon, _hdc, _rc, _lp):
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if info_fn(hmon, ctypes.byref(mi)):
            res[mi.szDevice] = mi.rcMonitor.tupla()
        return True

    cb = MONITORENUMPROC(cada)
    fn("user32", "EnumDisplayMonitors", BOOL, HDC, ctypes.POINTER(RECT), MONITORENUMPROC, LPARAM)(None, None, cb, 0)
    return res
