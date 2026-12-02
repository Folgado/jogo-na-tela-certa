"""🖥 Minhas telas: cartão por tela (nome, resolução, Hz, ★ principal) e o botão Identificar."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..idioma import t
from ..tema import COR, FONTE, cabecalho, cartao, dica, texto


class PaginaTelas(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("🖥 My screens", "🖥 Minhas telas"),
                  t("The screens connected to this PC. The main screen (★) is where most games open.",
                    "As telas conectadas neste PC. A tela principal (★) é onde a maioria dos jogos abre."))
        linha = tk.Frame(self, bg=COR["fundo"])
        linha.pack(fill="x", pady=(0, 8))
        ttk.Button(linha, text=t("🔢 Identify", "🔢 Identificar"), style="Grande.TButton", command=app.identificar).pack(side="left")
        ttk.Button(linha, text=t("⟳ Check again", "⟳ Conferir de novo"), command=self._recarregar).pack(side="left", padx=8)
        self.caixa = tk.Frame(self, bg=COR["fundo"])
        self.caixa.pack(fill="x")
        dica(self, t("“Identify” shows a big number on each screen for 3 seconds, in the same order as this list.",
                     "“Identificar” mostra um número grande em cada tela por 3 segundos, na mesma ordem desta lista."))
        dica(self, t("Games are linked to the screen itself (by its name and connection), not to the number 1/2 — "
                     "so they keep working even if Windows changes the numbers.",
                     "Os jogos ficam ligados à própria tela (pelo nome e pela conexão), não ao número 1/2 — assim continuam "
                     "funcionando mesmo se o Windows trocar os números."))

    def _recarregar(self):
        self.app.ler_telas()
        self.app.atualizar_paginas()
        self.app.status_msg(t("Screens checked.", "Telas conferidas."))

    def atualizar_estado(self):
        for w in self.caixa.winfo_children():
            w.destroy()
        if not self.app.telas:
            texto(self.caixa, t("Couldn't read the screens.", "Não consegui ler as telas."), cor=COR["cinza"]).pack(fill="x")
        for n, tela in enumerate(self.app.telas, start=1):
            c = cartao(self.caixa, faixa=COR["realce"] if tela.principal else COR["borda"])
            tk.Label(c, text=str(n), font=(FONTE, 22, "bold"), bg=COR["branco"], fg=COR["realce"], width=2).pack(side="left")
            esq = tk.Frame(c, bg=COR["branco"])
            esq.pack(side="left", fill="x", expand=True, padx=(8, 0))
            texto(esq, ("★ " if tela.principal else "") + self.app.nome_tela(tela.chave), 12, True).pack(fill="x")
            texto(esq, t("{w}×{h} · {hz} Hz", "{w}×{h} · {hz} Hz", w=tela.largura, h=tela.altura, hz=tela.hz), 10,
                  cor=COR["cinza"]).pack(fill="x")
            if tela.principal:
                texto(c, t("Main screen", "Tela principal"), 10, True, cor=COR["realce"]).pack(side="right")
