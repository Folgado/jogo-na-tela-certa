"""💜 Apoiar o projeto: a forma oficial de apoiar o autor original (igual à Central de Dispositivos)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..idioma import NOME, t
from ..tema import COR, EMOJI, cabecalho, cartao, dica, texto

PIX = "8fdf6d27-f792-4caf-8461-f8955889804c"   # chave Pix oficial do projeto


class PaginaApoio(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("💜 Support the project", "💜 Apoiar o projeto"),
                  t("{n} is free and open source. If it makes your day easier, consider supporting its development.",
                    "O {n} é gratuito e de código aberto. Se ela facilita o seu dia, considere apoiar o desenvolvimento.", n=NOME))
        f = cartao(self, faixa=COR["roxo"])
        tk.Label(f, text="💠", font=(EMOJI, 20), bg=COR["branco"]).pack(side="left", padx=(0, 10))
        meio = tk.Frame(f, bg=COR["branco"])
        meio.pack(side="left", fill="x", expand=True)
        texto(meio, "Pix", 12, True).pack(fill="x")
        texto(meio, t("Instant payment in Brazil: copy the key and pay in your bank's app.",
                      "Para quem está no Brasil: copie a chave e pague no app do seu banco."), 9, cor=COR["cinza"]).pack(fill="x")
        texto(meio, t("Key: {k}", "Chave: {k}", k=PIX), 10, True, cor=COR["roxo"]).pack(fill="x", pady=(2, 0))
        ttk.Button(f, text=t("📋 Copy key", "📋 Copiar chave"), command=self._copiar).pack(side="right")

        f = cartao(self)
        texto(f, t("Other ways to help (free)", "Outras formas de ajudar (de graça)"), 12, True).pack(fill="x")
        for linha in (t("⭐ Star the repository on GitHub — it helps other people find the program.",
                        "⭐ Dê uma estrela no repositório do GitHub — ajuda outras pessoas a encontrarem o programa."),
                      t("🐞 Found a problem? Open an issue telling the game, your monitors/TV, your graphics card and Windows version.",
                        "🐞 Encontrou um problema? Abra uma “issue” contando o jogo, seus monitores/TV, a placa de vídeo e a versão do Windows."),
                      t("🧩 Can you code? See CONTRIBUTING.md: fixes and translations are very welcome.",
                        "🧩 Sabe programar? Veja o CONTRIBUTING.md: correções e traduções são muito bem-vindas."),
                      t("📣 Tell friends who play with two monitors (or monitor + TV).",
                        "📣 Indique para amigos que jogam com dois monitores (ou monitor + TV).")):
            texto(f, linha, 10, wraplength=820).pack(fill="x", pady=2)
        f = cartao(self)
        texto(f, t("From the same author", "Do mesmo autor"), 12, True).pack(fill="x")
        texto(f, t("🎛 Device Hub — controllers, sound and monitors of Windows in one place.",
                   "🎛 Central de Dispositivos — controles, som e monitores do Windows num lugar só."), 10).pack(fill="x", pady=2)
        texto(f, t("🗂 Tidy Screen — puts your desktop icons back in place after gaming.",
                   "🗂 Tela Arrumada — devolve os ícones da área de trabalho ao lugar depois de jogar."), 10).pack(fill="x", pady=2)
        texto(f, "github.com/Folgado", 9, cor=COR["cinza"]).pack(fill="x")
        dica(self, t("The program never opens anything or sends anything by itself.",
                     "O programa nunca abre nada nem envia nada sozinho."))

    def _copiar(self):
        self.app.clipboard_clear()
        self.app.clipboard_append(PIX)
        self.app.status_msg(t("Pix key copied.", "Chave Pix copiada."))
