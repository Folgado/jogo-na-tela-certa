"""Gera o ícone do programa (.ico) só com Python padrão: duas telas, a da frente com um "▶ jogar".

Uso: python -m tela_certa.icone  -> recria tela_certa/icone.ico (o programa também cria se faltar)."""
from __future__ import annotations

import struct
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent / "icone.ico"


def _pixel(x: float, y: float) -> tuple[int, int, int, int]:
    def caixa(x0, y0, x1, y1, r):
        cx, cy = min(max(x, x0 + r), x1 - r), min(max(y, y0 + r), y1 - r)
        return (x - cx) ** 2 + (y - cy) ** 2 <= r * r and x0 <= x <= x1 and y0 <= y <= y1

    def triangulo(ax, ay, bx, by, cx, cy):
        d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by)
        d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy)
        d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

    # tela da frente (a certa): branca com o "▶ jogar" azul
    if triangulo(0.42, 0.36, 0.42, 0.62, 0.64, 0.49):
        return (79, 140, 255, 255)
    if caixa(0.22, 0.26, 0.84, 0.72, 0.05):
        return (255, 255, 255, 255)
    if caixa(0.47, 0.72, 0.59, 0.80, 0.0) or caixa(0.38, 0.79, 0.68, 0.83, 0.02):   # pé do monitor
        return (255, 255, 255, 255)
    if caixa(0.12, 0.16, 0.66, 0.56, 0.05):          # tela de trás (a outra), apagada
        return (150, 170, 215, 255)
    if caixa(0.04, 0.04, 0.96, 0.96, 0.20):          # fundo
        t = y                                        # degradê vertical (roxo → azul)
        return (int(92 - 40 * t), int(70 + 20 * t), int(200 + 20 * t), 255)
    return (0, 0, 0, 0)


def _imagem(n: int) -> bytes:
    ss = 4
    linhas = []
    for py in range(n):
        linha = bytearray()
        for px in range(n):
            soma = [0, 0, 0, 0]
            for i in range(ss):
                for j in range(ss):
                    r, g, b, a = _pixel((px + (i + 0.5) / ss) / n, (py + (j + 0.5) / ss) / n)
                    soma[0] += r * a
                    soma[1] += g * a
                    soma[2] += b * a
                    soma[3] += a
            a = soma[3]
            r, g, b = ((round(soma[k] / a) for k in range(3)) if a else (0, 0, 0))
            linha += bytes((b, g, r, round(a / (ss * ss))))
        linhas.append(bytes(linha))
    cab = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    return cab + b"".join(reversed(linhas)) + b"\x00" * (((n + 31) // 32) * 4 * n)


def gerar(arquivo: Path = ARQUIVO) -> Path:
    tamanhos = (16, 24, 32, 48, 64, 128)
    imagens = [_imagem(n) for n in tamanhos]
    saida = struct.pack("<HHH", 0, 1, len(tamanhos))
    pos = 6 + 16 * len(tamanhos)
    for n, img in zip(tamanhos, imagens):
        saida += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(img), pos)
        pos += len(img)
    arquivo.write_bytes(saida + b"".join(imagens))
    return arquivo


def garantir(arquivo: Path = ARQUIVO) -> Path:
    if not arquivo.exists():
        gerar(arquivo)
    return arquivo


if __name__ == "__main__":
    print(gerar())
