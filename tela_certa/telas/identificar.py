"""“Identificar”: mostra um número grande no meio de cada tela por 3 segundos (como no Windows)."""
from __future__ import annotations

import tkinter as tk

from ..tema import COR, FONTE

DURACAO_MS = 3000


def mostrar(raiz: tk.Misc, telas: list, retangulos: dict[str, tuple[int, int, int, int]]) -> None:
    """telas: [Tela] na ordem mostrada na página (o número é a posição na lista, começando em 1)."""
    for n, tela in enumerate(telas, start=1):
        x, y, larg, alt = retangulos.get(tela.gdi) or (tela.x, tela.y, tela.largura, tela.altura)
        top = tk.Toplevel(raiz)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg=COR["lateral"], padx=40, pady=18, highlightthickness=4, highlightbackground=COR["realce"])
        tk.Label(top, text=str(n), font=(FONTE, 110, "bold"), bg=COR["lateral"], fg="white").pack()
        tk.Label(top, text=tela.nome or "", font=(FONTE, 16, "bold"), bg=COR["lateral"], fg=COR["lateral_txt"]).pack()
        top.update_idletasks()
        w, h = top.winfo_reqwidth(), top.winfo_reqheight()
        top.geometry(f"+{x + max(0, (larg - w) // 2)}+{y + max(0, (alt - h) // 2)}")
        top.after(DURACAO_MS, top.destroy)
