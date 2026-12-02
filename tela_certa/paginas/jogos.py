"""🎮 Meus jogos: adicionar (Steam ou outro), editar, testar as telas, criar atalho na área de trabalho e remover."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .. import dados as D
from .. import sistema as SIS
from ..idioma import NOME, t
from ..jogos import steam as S
from ..tema import COR, FONTE, ListaRolavel, cabecalho, cartao, dica, texto


class PaginaJogos(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("🎮 My games", "🎮 Meus jogos"),
                  t("Each game remembers which screen it should open on.", "Cada jogo lembra em qual tela deve abrir."))
        linha = tk.Frame(self, bg=COR["fundo"])
        linha.pack(fill="x", pady=(0, 8))
        ttk.Button(linha, text=t("➕ Add a Steam game", "➕ Adicionar jogo da Steam"), style="Grande.TButton",
                   command=self.adicionar_steam).pack(side="left")
        ttk.Button(linha, text=t("➕ Add another game (Epic, GOG, Xbox, .exe…)", "➕ Adicionar outro jogo (Epic, GOG, Xbox, .exe…)"),
                   command=self.adicionar_outro).pack(side="left", padx=8)
        self.lista = ListaRolavel(self)
        self.lista.pack(fill="both", expand=True)
        dica(self, t("The main screen only changes while the game is open. When the game closes, your original main "
                     "screen is the main one again — by itself.",
                     "A tela principal só muda enquanto o jogo estiver aberto. Quando o jogo fechar, a sua tela principal "
                     "de antes volta a ser a principal — sozinha."))
        dica(self, t("🧪 Test applies the screens for 15 seconds without opening the game. If you don't click Keep, "
                     "everything goes back by itself.",
                     "🧪 Testar aplica as telas por 15 segundos sem abrir o jogo. Se você não clicar em Manter, tudo volta "
                     "sozinho."))

    def adicionar(self):
        """Pergunta de onde é o jogo (usado pelo botão da página Início)."""
        r = messagebox.askyesnocancel(NOME, t("Is the game on Steam?\n\nYes = pick from your Steam games\n"
                                              "No = choose its .exe or shortcut (Epic, GOG, Xbox app, emulators…)",
                                              "O jogo é da Steam?\n\nSim = escolher entre seus jogos da Steam\n"
                                              "Não = escolher o .exe ou o atalho (Epic, GOG, app Xbox, emuladores…)"))
        if r is True:
            self.adicionar_steam()
        elif r is False:
            self.adicionar_outro()

    # ------------------------------------------------ lista
    def atualizar_estado(self):
        app = self.app
        self.lista.limpar()
        corpo = self.lista.interno
        if not app.perfis.lista:
            texto(corpo, t("No games yet. Use the buttons above.", "Nenhum jogo ainda. Use os botões acima."),
                  cor=COR["cinza"]).pack(fill="x", pady=8)
            return
        ocupado = bool(app.partida and app.partida.ativa)
        for p in app.perfis.lista:
            c = cartao(corpo, faixa=COR["verde_vivo"])
            topo = tk.Frame(c, bg=COR["branco"])
            topo.pack(fill="x")
            texto(topo, p["nome"], 12, True).pack(side="left")
            origem = "Steam" if p["tipo"] == "steam" else os.path.basename(p["alvo"])
            texto(topo, f"  ·  {origem}", 10, cor=COR["cinza"]).pack(side="left")
            partes = [t("opens on {t}", "abre em {t}", t=app.nome_tela(p["tela"], p.get("nome_tela", "")))]
            if p.get("desligar_outras"):
                partes.append(t("the other screens turn off", "as outras telas desligam"))
            elif p.get("tornar_principal", True):
                partes.append(t("it becomes the main screen until the game closes", "ela vira a principal até o jogo fechar"))
            if p.get("mover_janela"):
                partes.append(t("moves the game window there", "leva a janela do jogo para lá"))
            if p.get("fim") == "processo":
                partes.append(t("restores when {p} closes", "restaura quando {p} fechar", p=p["processo"]) if p.get("processo")
                              else t("finds out the game's program the first time", "descobre o programa do jogo na primeira vez"))
            else:
                partes.append(t("restores when you click Restore", "restaura quando você clicar em Restaurar"))
            texto(c, " · ".join(partes), 10, cor=COR["cinza"], wraplength=820).pack(fill="x", pady=(2, 6))
            bts = tk.Frame(c, bg=COR["branco"])
            bts.pack(fill="x")
            botoes = [ttk.Button(bts, text=t("▶ Play", "▶ Jogar"), style="Grande.TButton", command=lambda x=p: app.jogar(x)),
                      ttk.Button(bts, text=t("🧪 Test (15 s)", "🧪 Testar (15 s)"), command=lambda x=p: app.jogar(x, so_testar=True)),
                      ttk.Button(bts, text=t("✏ Edit", "✏ Editar"), command=lambda x=p: FormJogo(self, dict(x))),
                      ttk.Button(bts, text=t("🖥 Desktop shortcut", "🖥 Atalho na área de trabalho"), command=lambda x=p: self._atalho(x)),
                      ttk.Button(bts, text=t("🗑 Remove", "🗑 Remover"), command=lambda x=p: self._remover(x))]
            for i, b in enumerate(botoes):
                b.pack(side="left", padx=(0 if i == 0 else 6, 0))
                if ocupado and i < 2:
                    b.state(["disabled"])

    # ------------------------------------------------ ações
    def adicionar_steam(self):
        try:
            jogos = S.listar()
        except OSError as ex:
            D.registrar("steam", ex)
            jogos = []
        if not jogos:
            if messagebox.askyesno(NOME, t("I didn't find Steam games on this PC. Choose the game's .exe or shortcut instead?",
                                           "Não achei jogos da Steam neste PC. Escolher o .exe ou o atalho do jogo?")):
                self.adicionar_outro()
            return
        EscolherSteam(self, jogos, lambda j: FormJogo(self, None, tipo="steam", alvo=j.appid, nome=j.nome))

    def adicionar_outro(self):
        caminho = filedialog.askopenfilename(
            parent=self, title=t("Choose the game (.exe) or its shortcut", "Escolha o jogo (.exe) ou o atalho dele"),
            filetypes=[(t("Games and shortcuts", "Jogos e atalhos"), "*.exe *.lnk *.url"), (t("All files", "Todos os arquivos"), "*.*")])
        if not caminho:
            return
        caminho = os.path.normpath(caminho)
        if not D.arquivo_valido(caminho):
            messagebox.showwarning(NOME, t("Choose a .exe, .lnk or .url file.", "Escolha um arquivo .exe, .lnk ou .url."))
            return
        nome = os.path.splitext(os.path.basename(caminho))[0]
        FormJogo(self, None, tipo="arquivo", alvo=caminho, nome=nome)

    def _atalho(self, p: dict):
        ok, erro, destino = SIS.criar_atalho_jogo(p, self.app.icone)
        if ok:
            self.app.status_msg(t("Shortcut created on the desktop: {a}", "Atalho criado na área de trabalho: {a}", a=destino.stem))
        else:
            messagebox.showwarning(NOME, t("Couldn't create the shortcut: {e}", "Não consegui criar o atalho: {e}", e=erro))

    def _remover(self, p: dict):
        if not messagebox.askyesno(NOME, t("Remove “{n}” from the list? (The game itself isn't touched.)",
                                           "Remover “{n}” da lista? (O jogo em si não é mexido.)", n=p["nome"])):
            return
        self.app.perfis.remover(p["id"])
        try:
            SIS.caminho_atalho_jogo(p).unlink()
        except OSError:
            pass
        self.app.atualizar_paginas()


# ---------------------------------------------------------------- janela: escolher um jogo da Steam
class EscolherSteam(tk.Toplevel):
    def __init__(self, pagina: PaginaJogos, jogos: list, ao_escolher):
        super().__init__(pagina)
        self.title(t("Steam games", "Jogos da Steam"))
        self.configure(bg=COR["branco"], padx=20, pady=16)
        self.transient(pagina.winfo_toplevel())
        self.jogos, self.ao_escolher = jogos, ao_escolher
        try:
            self.iconbitmap(str(pagina.app.icone))
        except tk.TclError:
            pass
        tk.Label(self, text=t("Which game?", "Qual jogo?"), font=(FONTE, 14, "bold"), bg=COR["branco"]).pack(anchor="w")
        self.var = tk.StringVar()
        busca = ttk.Entry(self, textvariable=self.var, width=50)
        busca.pack(fill="x", pady=(6, 6))
        busca.focus_set()
        self.var.trace_add("write", lambda *a: self._filtrar())
        self.lista = tk.Listbox(self, height=14, width=56, font=(FONTE, 11), activestyle="none")
        self.lista.pack(fill="both", expand=True)
        self.lista.bind("<Double-Button-1>", lambda e: self._ok())
        linha = tk.Frame(self, bg=COR["branco"])
        linha.pack(fill="x", pady=(10, 0))
        ttk.Button(linha, text=t("Next ›", "Avançar ›"), style="Grande.TButton", command=self._ok).pack(side="left")
        ttk.Button(linha, text=t("Cancel", "Cancelar"), command=self.destroy).pack(side="left", padx=8)
        self._filtrar()

    def _filtrar(self):
        termo = self.var.get().strip().lower()
        self.visiveis = [j for j in self.jogos if termo in j.nome.lower()]
        self.lista.delete(0, "end")
        for j in self.visiveis:
            self.lista.insert("end", j.nome)
        if self.visiveis:
            self.lista.selection_set(0)

    def _ok(self):
        sel = self.lista.curselection()
        if not sel:
            return
        j = self.visiveis[sel[0]]
        self.destroy()
        self.ao_escolher(j)


# ---------------------------------------------------------------- janela: dados do jogo
class FormJogo(tk.Toplevel):
    """perfil=None → novo (tipo/alvo/nome vêm da escolha anterior); perfil=dict → editar."""

    def __init__(self, pagina: PaginaJogos, perfil: dict | None, tipo: str = "", alvo: str = "", nome: str = ""):
        super().__init__(pagina)
        self.pagina, self.app = pagina, pagina.app
        self.perfil = perfil
        self.tipo, self.alvo = (perfil["tipo"], perfil["alvo"]) if perfil else (tipo, alvo)
        self.title(t("Edit game", "Editar jogo") if perfil else t("Add game", "Adicionar jogo"))
        self.configure(bg=COR["branco"], padx=24, pady=18)
        self.transient(pagina.winfo_toplevel())
        self.resizable(False, False)
        try:
            self.iconbitmap(str(self.app.icone))
        except tk.TclError:
            pass
        b = COR["branco"]
        self.app.ler_telas()

        tk.Label(self, text=t("Name", "Nome"), font=(FONTE, 10, "bold"), bg=b).pack(anchor="w")
        self.var_nome = tk.StringVar(value=perfil["nome"] if perfil else nome)
        ttk.Entry(self, textvariable=self.var_nome, width=54).pack(anchor="w", pady=(2, 2))
        origem = (t("Steam (game {a})", "Steam (jogo {a})", a=self.alvo) if self.tipo == "steam" else self.alvo)
        tk.Label(self, text=origem, font=(FONTE, 9), bg=b, fg=COR["cinza"], wraplength=520, justify="left").pack(anchor="w")

        tk.Label(self, text=t("Open on which screen?", "Abrir em qual tela?"), font=(FONTE, 10, "bold"), bg=b).pack(anchor="w", pady=(12, 2))
        atual = perfil["tela"] if perfil else ""
        if not atual:
            nao_principal = [x for x in self.app.telas if not x.principal]
            atual = (nao_principal or self.app.telas or [None])[0]
            atual = atual.chave if atual else ""
        self.var_tela = tk.StringVar(value=atual)
        if not self.app.telas:
            tk.Label(self, text=t("Couldn't read the screens.", "Não consegui ler as telas."), bg=b, fg=COR["laranja"]).pack(anchor="w")
        for n, tela in enumerate(self.app.telas, start=1):
            rot = t("{n}. {t} — {w}×{h}{p}", "{n}. {t} — {w}×{h}{p}", n=n, t=self.app.nome_tela(tela.chave), w=tela.largura,
                    h=tela.altura, p=t(" (main now)", " (principal agora)") if tela.principal else "")
            ttk.Radiobutton(self, text=rot, value=tela.chave, variable=self.var_tela).pack(anchor="w")
        if atual and not any(x.chave == atual for x in self.app.telas):
            tk.Label(self, text=t("⚠ The screen saved for this game isn't connected now. Pick one above.",
                                  "⚠ A tela guardada para este jogo não está conectada agora. Escolha uma acima."),
                     bg=b, fg=COR["laranja"]).pack(anchor="w")
        ttk.Button(self, text=t("🔢 Identify screens", "🔢 Identificar telas"), command=self.app.identificar).pack(anchor="w", pady=(4, 0))

        tk.Label(self, text=t("While the game is open", "Enquanto o jogo estiver aberto"), font=(FONTE, 10, "bold"),
                 bg=b).pack(anchor="w", pady=(12, 2))
        self.var_principal = tk.BooleanVar(value=perfil.get("tornar_principal", True) if perfil else True)
        ttk.Checkbutton(self, text=t("Make this screen the main one while the game is open (works for most games)",
                                     "Tornar esta tela a principal enquanto o jogo estiver aberto (funciona na maioria dos jogos)"),
                        variable=self.var_principal).pack(anchor="w")
        self.var_desligar = tk.BooleanVar(value=bool(perfil.get("desligar_outras")) if perfil else False)
        ttk.Checkbutton(self, text=t("Turn the other screens off while the game is open (for stubborn games)",
                                     "Desligar as outras telas enquanto o jogo estiver aberto (para jogos teimosos)"),
                        variable=self.var_desligar).pack(anchor="w")
        self.var_mover = tk.BooleanVar(value=bool(perfil.get("mover_janela")) if perfil else False)
        ttk.Checkbutton(self, text=t("Move the game window to this screen after it opens (for games that remember the last "
                                     "screen)",
                                     "Mover a janela do jogo para esta tela depois que ele abrir (para jogos que lembram a "
                                     "última tela)"),
                        variable=self.var_mover).pack(anchor="w")
        tk.Label(self, text=t("⚠ Don't use it in online games with anti-cheat: it moves the game's window, like dragging it with "
                              "the mouse.",
                              "⚠ Não use em jogos online com anticheat: ela move a janela do jogo, como arrastar com o "
                              "mouse."),
                 font=(FONTE, 9), bg=b, fg=COR["laranja"], wraplength=520, justify="left").pack(anchor="w", padx=(24, 0))
        tk.Label(self, text=t("↩ When the game closes, everything goes back as it was: your original main screen is the main "
                              "one again and any screen that was turned off comes back on.",
                              "↩ Quando o jogo fechar, tudo volta como estava: a sua tela principal de antes volta a ser a "
                              "principal e as telas desligadas voltam a ligar."),
                 font=(FONTE, 9), bg=b, fg=COR["verde"], wraplength=520, justify="left").pack(anchor="w", pady=(2, 0))

        tk.Label(self, text=t("How do I know the game closed?", "Como saber que o jogo fechou?"), font=(FONTE, 10, "bold"),
                 bg=b).pack(anchor="w", pady=(12, 2))
        self.var_fim = tk.StringVar(value=perfil.get("fim", "processo") if perfil else "processo")
        ttk.Radiobutton(self, text=t("By the game's program name (I find it out the first time you play)",
                                     "Pelo nome do programa do jogo (descubro na primeira vez que você jogar)"),
                        value="processo", variable=self.var_fim).pack(anchor="w")
        linha = tk.Frame(self, bg=b)
        linha.pack(anchor="w", padx=(24, 0))
        tk.Label(linha, text=t("Program:", "Programa:"), bg=b, fg=COR["cinza"]).pack(side="left")
        self.var_proc = tk.StringVar(value=perfil.get("processo", "") if perfil else "")
        ttk.Entry(linha, textvariable=self.var_proc, width=28).pack(side="left", padx=6)
        tk.Label(linha, text=t("(optional, e.g. eldenring.exe)", "(opcional, ex.: eldenring.exe)"), bg=b, fg=COR["cinza"]).pack(side="left")
        ttk.Radiobutton(self, text=t("Only when I click “Restore my screens now”", "Só quando eu clicar em “Restaurar minhas telas agora”"),
                        value="manual", variable=self.var_fim).pack(anchor="w", pady=(2, 0))

        bts = tk.Frame(self, bg=b)
        bts.pack(fill="x", pady=(16, 0))
        ttk.Button(bts, text=t("💾 Save", "💾 Salvar"), style="Grande.TButton", command=self._salvar).pack(side="left")
        ttk.Button(bts, text=t("Cancel", "Cancelar"), command=self.destroy).pack(side="left", padx=8)
        self.grab_set()

    def _salvar(self):
        nome = self.var_nome.get().strip()
        tela = self.var_tela.get()
        proc = self.var_proc.get().strip().lower()
        if not nome:
            messagebox.showwarning(NOME, t("Type a name for the game.", "Digite um nome para o jogo."), parent=self)
            return
        if not any(x.chave == tela for x in self.app.telas):
            messagebox.showwarning(NOME, t("Choose a screen.", "Escolha uma tela."), parent=self)
            return
        if not (self.var_principal.get() or self.var_desligar.get() or self.var_mover.get()):
            messagebox.showwarning(NOME, t("Tick at least one option under “While the game is open”. With all of them off, the "
                                           "program doesn't change anything and the game opens wherever it wants.",
                                           "Marque pelo menos uma opção em “Enquanto o jogo estiver aberto”. Com todas "
                                           "desmarcadas, o programa não muda nada e o jogo abre onde quiser."), parent=self)
            return
        if self.var_mover.get() and self.var_fim.get() != "processo":
            messagebox.showwarning(NOME, t("To move the game window I need to know the game's program: choose “By the game's "
                                           "program name” below.",
                                           "Para mover a janela do jogo eu preciso saber qual é o programa do jogo: escolha "
                                           "“Pelo nome do programa do jogo” abaixo."), parent=self)
            return
        if proc and not D.processo_valido(proc):
            messagebox.showwarning(NOME, t("The program must be just a file name ending in .exe (e.g. eldenring.exe).",
                                           "O programa precisa ser só um nome de arquivo terminado em .exe (ex.: eldenring.exe)."),
                                   parent=self)
            return
        p = self.perfil or D.novo_perfil(nome, self.tipo, self.alvo, tela)
        p.update(nome=nome[:100], tela=tela, nome_tela=self.app.nome_tela(tela), tornar_principal=self.var_principal.get(),
                 desligar_outras=self.var_desligar.get(), mover_janela=self.var_mover.get(),
                 fim=self.var_fim.get(), processo=proc)
        try:
            (self.app.perfis.atualizar if self.perfil else self.app.perfis.adicionar)(p)
        except ValueError:
            messagebox.showwarning(NOME, t("Something in this game's data isn't valid.", "Algo nos dados deste jogo não é válido."),
                                   parent=self)
            return
        novo = self.perfil is None
        self.destroy()
        self.app.atualizar_paginas()
        self.app.status_msg(t("Saved: {n}.", "Salvo: {n}.", n=nome))
        if novo and messagebox.askyesno(NOME, t("Saved! Test the screens now (15 seconds, without opening the game)?",
                                                "Salvo! Testar as telas agora (15 segundos, sem abrir o jogo)?")):
            self.app.jogar(p, so_testar=True)
