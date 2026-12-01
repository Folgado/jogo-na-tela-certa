"""🏠 Início: quantas telas, qual é a principal, aviso de telas não restauradas e os jogos com ▶ Jogar."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import dados as D
from ..idioma import NOME, t
from ..tema import COR, FONTE, Destaque, ListaRolavel, cabecalho, cartao, dica, texto


class PaginaInicio(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("🏠 Home", "🏠 Início"),
                  t("Pick a game and click ▶ Play: it opens on the screen you chose, and your screens go back as they were "
                    "when it closes.",
                    "Escolha um jogo e clique em ▶ Jogar: ele abre na tela que você escolheu, e suas telas voltam como "
                    "estavam quando ele fechar."))
        self.faixa = tk.Frame(self, bg=COR["aviso"], padx=14, pady=8)
        self.lbl_faixa = tk.Label(self.faixa, bg=COR["aviso"], fg=COR["aviso_txt"], font=(FONTE, 10, "bold"),
                                  wraplength=640, justify="left")
        self.lbl_faixa.pack(side="left")
        ttk.Button(self.faixa, text=t("↩ Restore now", "↩ Restaurar agora"), command=app.restaurar_telas).pack(side="right")
        self.topo = Destaque(self, COR["azul"], t("YOUR SCREENS", "SUAS TELAS"), "🖥")
        self.topo.pack(fill="x", pady=(0, 10))
        texto(self, t("My games", "Meus jogos"), 13, True).pack(fill="x", pady=(4, 2))
        self.lista = ListaRolavel(self)
        self.lista.pack(fill="both", expand=True)

    def atualizar_estado(self):
        app = self.app
        pend = D.ler_pendente()
        if pend and not (app.partida and app.partida.ativa):
            self.lbl_faixa.configure(text=t("⚠ Your screens weren't put back last time. Restore them now.",
                                            "⚠ Suas telas não foram restauradas da última vez. Restaure agora."))
            self.faixa.pack(fill="x", pady=(0, 8), before=self.topo)
        else:
            self.faixa.pack_forget()
        telas = app.telas
        principal = next((x for x in telas if x.principal), None)
        if not telas:
            self.topo.definir(nome=t("Couldn't read the screens", "Não consegui ler as telas"), info="")
        else:
            nome = app.nome_tela(principal.chave) if principal else "—"
            self.topo.definir(nome=t("You have {n} screen(s). The main one now is: {p}",
                                     "Você tem {n} tela(s). A principal agora é: {p}", n=len(telas), p=nome), info="")
        if app.partida and app.partida.ativa:
            self.topo.definir(info=t("▶ {j}", "▶ {j}", j=app.partida.perfil["nome"]), cor=COR["verde"])
        else:
            self.topo.definir(cor=COR["azul"])

        self.lista.limpar()
        corpo = self.lista.interno
        if not app.perfis.lista:
            c = cartao(corpo, faixa=COR["realce"])
            texto(c, t("No games yet", "Nenhum jogo ainda"), 12, True).pack(fill="x")
            texto(c, t("Add a game from Steam or any other launcher (Epic, GOG, Xbox app, emulators…) and choose the screen "
                       "it should open on.",
                       "Adicione um jogo da Steam ou de qualquer outro lugar (Epic, GOG, app Xbox, emuladores…) e escolha "
                       "em qual tela ele deve abrir."), 10, cor=COR["cinza"], wraplength=760).pack(fill="x", pady=(2, 8))
            ttk.Button(c, text=t("➕ Add a game", "➕ Adicionar jogo"), style="Grande.TButton",
                       command=lambda: (app.ir("jogos"), app.paginas["jogos"].adicionar())).pack(anchor="w")
            if len(app.telas) < 2:
                dica(corpo, t("Tip: {n} is made for PCs with two or more screens (or a monitor + TV).",
                              "Dica: o {n} é feito para PCs com duas ou mais telas (ou monitor + TV).", n=NOME))
            return
        ocupado = bool(app.partida and app.partida.ativa)
        for p in app.perfis.lista:
            c = cartao(corpo, faixa=COR["verde_vivo"])
            esq = tk.Frame(c, bg=COR["branco"])
            esq.pack(side="left", fill="x", expand=True)
            texto(esq, p["nome"], 12, True).pack(fill="x")
            texto(esq, t("Opens on: {t}", "Abre em: {t}", t=app.nome_tela(p["tela"], p.get("nome_tela", ""))), 10,
                  cor=COR["cinza"]).pack(fill="x")
            b = ttk.Button(c, text=t("▶ Play", "▶ Jogar"), style="Grande.TButton", command=lambda x=p: app.jogar(x))
            b.pack(side="right")
            if ocupado:
                b.state(["disabled"])
