"""Layouts de exemplo montados à mão (como o Windows devolveria), para testar sem Windows."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tela_certa.telas import displayconfig as DC  # noqa: E402


def montar(telas, luid=(0x1234, 0)):
    """telas: [(nome, x, y, largura, altura, hz)]. Cada tela tem um path ativo, um modo de fonte e um de alvo."""
    paths, modes, info = [], [], []
    for i, (nome, x, y, w, h, hz) in enumerate(telas):
        fonte = DC.DISPLAYCONFIG_MODE_INFO()
        fonte.infoType, fonte.id = DC.MODO_FONTE, i
        fonte.adapterId.LowPart, fonte.adapterId.HighPart = luid
        fonte.sourceMode.width, fonte.sourceMode.height, fonte.sourceMode.pixelFormat = w, h, 4
        fonte.sourceMode.position.x, fonte.sourceMode.position.y = x, y
        alvo = DC.DISPLAYCONFIG_MODE_INFO()
        alvo.infoType, alvo.id = DC.MODO_ALVO, 100 + i
        alvo.adapterId.LowPart, alvo.adapterId.HighPart = luid
        alvo.targetMode.targetVideoSignalInfo.activeSize.cx = w
        alvo.targetMode.targetVideoSignalInfo.activeSize.cy = h
        p = DC.DISPLAYCONFIG_PATH_INFO()
        p.sourceInfo.adapterId.LowPart, p.sourceInfo.adapterId.HighPart = luid
        p.sourceInfo.id, p.sourceInfo.modeInfoIdx = i, len(modes)
        modes.append(fonte)
        p.targetInfo.adapterId.LowPart, p.targetInfo.adapterId.HighPart = luid
        p.targetInfo.id, p.targetInfo.modeInfoIdx = 100 + i, len(modes)
        modes.append(alvo)
        p.targetInfo.refreshRate.Numerator, p.targetInfo.refreshRate.Denominator = hz * 1000, 1000
        p.targetInfo.targetAvailable = 1
        p.flags = DC.DISPLAYCONFIG_PATH_ACTIVE
        paths.append(p)
        info.append({"nome": nome, "caminho": f"\\\\?\\DISPLAY#{nome}#{i}", "gdi": f"\\\\.\\DISPLAY{i + 1}"})
    return DC.Layout(paths, modes, info)


def chave(layout, nome):
    return next(t.chave for t in layout.telas() if t.nome == nome)


def posicoes(layout):
    return {t.nome: (t.x, t.y) for t in layout.telas()}
