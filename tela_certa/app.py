"""Janela principal (navegação igual à da Central), bandeja, partidas e o modo atalho (--jogar <id>)."""
from __future__ import annotations

import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from . import CONGELADO, VERSAO
from . import atualizador as U
from . import bandeja as B
from . import dados as D
from . import icone as ICO
from . import sistema as SIS
from .idioma import NOME, t
from .partida import Partida, restaurar_pendente
from .tema import COR, EMOJI, FONTE, aplicar_estilo
from .telas import displayconfig as DC

ATUALIZA_PELO_GIT = not CONGELADO   # um .exe empacotado não se atualiza com git


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = D.Config()
        self.perfis = D.Perfis()
        self.title(NOME)
        self.geometry("1120x760")
        self.minsize(940, 620)
        aplicar_estilo(self)
        self.icone = ICO.garantir()
        try:
            self.iconbitmap(str(self.icone))
        except tk.TclError:
            pass
        self.telas: list[DC.Tela] = []
        self.ler_telas()
        self.partida: Partida | None = None
        self._montar_ui()
        self.bandeja = B.Bandeja(NOME, t("Open {n}", "Abrir {n}", n=NOME), str(self.icone), "JogoNaTelaCertaBandeja")
        if not self.bandeja.iniciar():
            self.bandeja = None
        self._atualizar_bandeja()
        self._avisou_bandeja = False
        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.ir("inicio")
        self.after(400, self._loop)
        if ATUALIZA_PELO_GIT and self.cfg.get("verificar_atualizacoes"):
            self.after(3000, lambda: self.verificar_atualizacao(silencioso=True))
        if D.ler_pendente():
            self.after(700, self._oferecer_restauracao)

    # ------------------------------------------------------------ layout da janela
    def _montar_ui(self):
        from .paginas import apoio, config, inicio, jogos, telas

        lateral = tk.Frame(self, bg=COR["lateral"], width=230)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        topo = tk.Frame(lateral, bg=COR["lateral"], padx=16, pady=18)
        topo.pack(fill="x")
        tk.Label(topo, text="🎮", font=(EMOJI, 22), bg=COR["lateral"], fg="white").pack(side="left")
        tk.Label(topo, text=t("Game on the\nRight Screen", "Jogo na\nTela Certa"), font=(FONTE, 12, "bold"),
                 bg=COR["lateral"], fg="white", justify="left").pack(side="left", padx=(8, 0))

        self.paginas: dict[str, tk.Frame] = {}
        self.botoes_nav: dict[str, tk.Label] = {}
        conteudo = tk.Frame(self, bg=COR["fundo"])
        conteudo.pack(side="left", fill="both", expand=True)
        self.faixa_upd = tk.Frame(conteudo, bg=COR["aviso"], padx=16, pady=6)
        self.lbl_upd = tk.Label(self.faixa_upd, bg=COR["aviso"], fg=COR["aviso_txt"], font=(FONTE, 10, "bold"))
        self.lbl_upd.pack(side="left")
        ttk.Button(self.faixa_upd, text=t("Update now", "Atualizar agora"), command=self.atualizar_programa).pack(side="left", padx=10)
        self.area = tk.Frame(conteudo, bg=COR["fundo"], padx=22, pady=16)
        self.area.pack(fill="both", expand=True)
        base = tk.Frame(conteudo, bg=COR["fundo"], padx=22, pady=4)
        base.pack(fill="x")
        self.status = tk.Label(base, text="", bg=COR["fundo"], fg=COR["cinza"], anchor="w")
        self.status.pack(side="left", fill="x", expand=True)

        itens = [("inicio", "🏠", t("Home", "Início"), inicio.PaginaInicio),
                 ("telas", "🖥", t("My screens", "Minhas telas"), telas.PaginaTelas),
                 ("jogos", "🎮", t("My games", "Meus jogos"), jogos.PaginaJogos),
                 ("config", "⚙", t("Settings", "Configurações"), config.PaginaConfig),
                 ("apoio", "💜", t("Support the project", "Apoiar o projeto"), apoio.PaginaApoio)]
        for chave, ic, nome, classe in itens:
            lb = tk.Label(lateral, text=f"  {ic}   {nome}", font=(FONTE, 11), bg=COR["lateral"], fg=COR["lateral_txt"],
                          anchor="w", padx=12, pady=10, cursor="hand2")
            lb.pack(fill="x", padx=8, pady=1)
            lb.bind("<Button-1>", lambda e, c=chave: self.ir(c))
            lb.bind("<Enter>", lambda e, l=lb, c=chave: l.configure(bg=COR["lateral_ativo"]) if c != self.pagina_atual else None)
            lb.bind("<Leave>", lambda e, l=lb, c=chave: l.configure(bg=COR["lateral"]) if c != self.pagina_atual else None)
            self.botoes_nav[chave] = lb
            self.paginas[chave] = classe(self.area, self)
        self.pagina_atual = None

        rod = tk.Frame(lateral, bg=COR["lateral"], padx=16, pady=14)
        rod.pack(side="bottom", fill="x")
        b = tk.Label(rod, text=t("↩  Restore my screens now", "↩  Restaurar minhas telas agora"), font=(FONTE, 10, "bold"),
                     bg=COR["laranja"], fg="white", padx=10, pady=6, cursor="hand2", wraplength=180, justify="left")
        b.pack(fill="x", pady=(0, 10))
        b.bind("<Button-1>", lambda e: self.restaurar_telas())
        versao = t("version {v}", "versão {v}", v=VERSAO) + (f" • {U.versao_local()}" if ATUALIZA_PELO_GIT else "")
        self.lbl_versao = tk.Label(rod, text=versao, font=(FONTE, 8), bg=COR["lateral"], fg=COR["lateral_txt"], anchor="w")
        self.lbl_versao.pack(fill="x")
        if ATUALIZA_PELO_GIT:
            b = tk.Label(rod, text=t("⟳  Update program", "⟳  Atualizar programa"), font=(FONTE, 10, "bold"),
                         bg=COR["lateral_ativo"], fg="white", padx=10, pady=6, cursor="hand2")
            b.pack(fill="x", pady=(6, 0))
            b.bind("<Button-1>", lambda e: self.verificar_atualizacao(silencioso=False))

    def ir(self, chave: str):
        if self.pagina_atual == chave:
            return
        if self.pagina_atual:
            self.paginas[self.pagina_atual].pack_forget()
            self.botoes_nav[self.pagina_atual].configure(bg=COR["lateral"], fg=COR["lateral_txt"], font=(FONTE, 11))
        self.pagina_atual = chave
        self.botoes_nav[chave].configure(bg=COR["realce"], fg="white", font=(FONTE, 11, "bold"))
        pag = self.paginas[chave]
        pag.pack(fill="both", expand=True)
        if hasattr(pag, "atualizar_estado"):
            pag.atualizar_estado()

    def status_msg(self, msg: str):
        self.status.configure(text=msg)

    def atualizar_paginas(self):
        for p in self.paginas.values():
            if hasattr(p, "atualizar_estado"):
                try:
                    p.atualizar_estado()
                except Exception as ex:   # uma página com problema não pode travar as outras
                    D.registrar("atualizar página", ex)
        self._atualizar_bandeja()

    # ------------------------------------------------------------ telas
    def ler_telas(self) -> list[DC.Tela]:
        try:
            self.telas = DC.ler().telas()
        except (OSError, ValueError) as ex:
            D.registrar("ler telas", ex)
            self.telas = []
        return self.telas

    def nome_tela(self, chave: str, guardado: str = "") -> str:
        for i, tela in enumerate(self.telas, start=1):
            if tela.chave == chave:
                return tela.nome or t("Screen {n}", "Tela {n}", n=i)
        return guardado or t("a screen that isn't connected now", "uma tela que não está conectada agora")

    def identificar(self):
        from .telas import identificar
        self.ler_telas()
        try:
            ret = DC.retangulos()
        except OSError:
            ret = {}
        identificar.mostrar(self, self.telas, ret)

    def restaurar_telas(self):
        if self.partida and self.partida.ativa:
            self.partida.restaurar_agora()
            self.status_msg(t("Restoring your screens…", "Restaurando suas telas…"))
            return
        if not D.ler_pendente():
            self.status_msg(t("Your screens are already as they were. 👍", "Suas telas já estão como estavam. 👍"))
            return
        ok, msg = restaurar_pendente()
        self.status_msg(msg)
        if not ok:
            messagebox.showwarning(NOME, msg)
        self.after(1200, lambda: (self.ler_telas(), self.atualizar_paginas()))

    def _oferecer_restauracao(self):
        if self.partida and self.partida.ativa:
            return
        pend = D.ler_pendente() or {}
        self.mostrar()
        if messagebox.askyesno(NOME, t(
                "Your screens weren't put back last time (“{m}”, {q}). The program or the PC may have closed in the middle.\n\n"
                "Restore them now?",
                "Suas telas não foram devolvidas da última vez (“{m}”, {q}). O programa ou o PC pode ter fechado no meio.\n\n"
                "Restaurar agora?", m=pend.get("motivo", "?"), q=str(pend.get("quando", "?")).replace("T", " "))):
            self.restaurar_telas()
        self.atualizar_paginas()

    # ------------------------------------------------------------ jogar / testar
    def jogar(self, perfil: dict, so_testar: bool = False):
        if self.partida and self.partida.ativa:
            messagebox.showinfo(NOME, t("A game is already running with {n}. Close it first (or click “Restore my screens now”).",
                                        "Já tem um jogo aberto pelo {n}. Feche-o antes (ou clique em “Restaurar minhas telas "
                                        "agora”).", n=NOME))
            return
        self.ler_telas()
        if not any(x.chave == perfil["tela"] for x in self.telas):
            messagebox.showwarning(NOME, t("The screen chosen for {j} ({t}) isn't connected now. Edit the game and pick another "
                                           "screen.",
                                           "A tela escolhida para {j} ({t}) não está conectada agora. Edite o jogo e escolha "
                                           "outra tela.", j=perfil["nome"], t=perfil.get("nome_tela") or "?"))
            return
        if not perfil.get("tornar_principal", True) and not perfil.get("desligar_outras") and not perfil.get("mover_janela"):
            if messagebox.askyesno(NOME, t("“{j}” is set not to change anything (all options under “While the game is "
                                           "open” are off), so it would open wherever it wants.\n\nEdit the game now?",
                                           "“{j}” está configurado para não mudar nada (todas as opções em “Enquanto o "
                                           "jogo estiver aberto” estão desmarcadas), então ele abriria onde quisesse.\n\n"
                                           "Editar o jogo agora?", j=perfil["nome"])):
                from .paginas.jogos import FormJogo
                self.ir("jogos")
                FormJogo(self.paginas["jogos"], dict(perfil))
            return
        if so_testar and not perfil.get("tornar_principal", True) and not perfil.get("desligar_outras"):
            messagebox.showinfo(NOME, t("This game only moves its own window, which needs the game open. Use ▶ Play to try it.",
                                        "Este jogo só move a própria janela, o que precisa do jogo aberto. Use ▶ Jogar para "
                                        "experimentar."))
            return
        p = Partida(self, dict(perfil), self.perfis, self.cfg, self.bandeja, str(self.icone), self._fim_partida,
                    so_testar=so_testar, status=self.status_msg)
        if p.iniciar():
            self.partida = p
            self.atualizar_paginas()

    def _fim_partida(self, _p):
        self.partida = None
        self.perfis = D.Perfis()   # o processo do jogo pode ter sido descoberto nesta partida
        self.after(1200, lambda: (self.ler_telas(), self.atualizar_paginas()))

    # ------------------------------------------------------------ bandeja
    def _atualizar_bandeja(self):
        if not getattr(self, "bandeja", None):
            return
        itens = []
        if self.partida and self.partida.ativa:
            itens += self.partida.itens_bandeja()
        else:
            itens.append((t("↩ Restore my screens now", "↩ Restaurar minhas telas agora"),
                          "restaurar" if D.ler_pendente() else None, False))
        jogos = self.perfis.lista[:8]
        if jogos and not (self.partida and self.partida.ativa):
            itens.append(None)
            itens += [(t("▶ {n}", "▶ {n}", n=p["nome"][:40]), f"jogar:{p['id']}", False) for p in jogos]
        self.bandeja.itens = itens

    def _loop(self):
        try:
            if self.bandeja:
                while not self.bandeja.acoes.empty():
                    acao = self.bandeja.acoes.get_nowait()
                    if acao in ("abrir", "balao"):
                        self.mostrar()
                    elif acao == "sair":
                        self.sair()
                        return
                    elif acao == "restaurar":
                        self.restaurar_telas()
                    elif acao == "partida_restaurar" and self.partida:
                        self.partida.restaurar_agora()
                    elif acao == "partida_parar" and self.partida:
                        self.partida.parar_de_esperar()
                    elif acao.startswith("jogar:"):
                        p = self.perfis.obter(acao.split(":", 1)[1])
                        if p:
                            self.jogar(p)
            if SIS.pediram_para_mostrar():
                self.mostrar()
            self._atualizar_bandeja()
        except Exception as ex:   # o laço nunca pode morrer
            D.registrar("laço", ex)
        self.after(400, self._loop)

    def _fechar(self):
        if not (self.bandeja and self.cfg.get("fechar_para_bandeja", True)):
            self.sair()
            return
        self.withdraw()
        if not self._avisou_bandeja:
            self._avisou_bandeja = True
            self.bandeja.aviso(t("{n} is still running", "{n} continua aberto", n=NOME),
                               t("Click the icon to open it. Right-click: your games, Restore or Exit.",
                                 "Clique no ícone para abrir. Botão direito: seus jogos, Restaurar ou Sair."))

    def mostrar(self):
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()
        self.attributes("-topmost", True)
        self.after(400, lambda: self.attributes("-topmost", False))

    def sair(self):
        if self.partida and self.partida.ativa:
            if not messagebox.askyesno(NOME, t("A game is still running. Put your screens back and exit?",
                                               "Um jogo ainda está aberto. Devolver as telas e sair?")):
                return
            self.partida.restaurar_agora()
            self.after(800, self._sair_depois)
            return
        self._sair_depois()

    def _sair_depois(self):
        if self.partida and self.partida.ativa:
            self.after(400, self._sair_depois)
            return
        if self.bandeja:
            self.bandeja.remover()
        self.destroy()

    # ------------------------------------------------------------ atualização do programa
    def verificar_atualizacao(self, silencioso: bool):
        if not silencioso:
            self.status_msg(t("Checking the repository…", "Consultando o repositório…"))

        def tarefa():
            s = U.verificar()
            self.after(0, lambda: self._situacao(s, silencioso))
        threading.Thread(target=tarefa, daemon=True).start()

    def _situacao(self, s, silencioso: bool):
        self.lbl_versao.configure(text=t("version {v}", "versão {v}", v=VERSAO) + f" • {s.versao}")
        if s.atras > 0:
            self.lbl_upd.configure(text=t("New version available: {v} ({n} change(s)).", "Nova versão disponível: {v} ({n} mudança(s)).",
                                          v=s.remota, n=s.atras))
            self.faixa_upd.pack(fill="x", before=self.area)
        else:
            self.faixa_upd.pack_forget()
        if silencioso:
            return
        self.status_msg("")
        if s.erro or not s.disponivel:
            messagebox.showwarning(t("Update", "Atualizar"), s.erro or t("Updates are unavailable for this copy.",
                                                                        "Atualização indisponível nesta cópia."))
        elif s.atras == 0:
            messagebox.showinfo(t("Update", "Atualizar"), t("You already have the latest version ({v}).",
                                                            "Você já está na versão mais recente ({v}).", v=s.versao))
        else:
            self.atualizar_programa()

    def atualizar_programa(self):
        if self.partida and self.partida.ativa:
            messagebox.showinfo(NOME, t("Finish the game first.", "Termine o jogo primeiro."))
            return
        if not messagebox.askyesno(t("Update", "Atualizar"), t("Download the new version and restart the program?",
                                                               "Baixar a versão nova e reiniciar o programa?")):
            return
        self.status_msg(t("Downloading the update…", "Baixando atualização…"))

        def tarefa():
            ok, msg = U.atualizar()
            self.after(0, lambda: self._fim_atualizacao(ok, msg))
        threading.Thread(target=tarefa, daemon=True).start()

    def _fim_atualizacao(self, ok: bool, msg: str):
        self.status_msg(msg)
        if not ok:
            messagebox.showwarning(t("Update", "Atualizar"), msg)
            return
        messagebox.showinfo(t("Update", "Atualizar"), msg + t("\n\nThe program will restart now.", "\n\nO programa vai reiniciar agora."))
        self.reiniciar()

    def reiniciar(self):
        """Reinicia o programa (depois de atualizar ou trocar o idioma)."""
        if self.bandeja:
            self.bandeja.remover()
        U.reiniciar([a for a in sys.argv[1:] if a not in ("--minimizado", "--ignorar-instancia")] + ["--ignorar-instancia"])


# ---------------------------------------------------------------- modo atalho: --jogar <id>
def jogar_pelo_atalho(pid: str) -> int:
    """Abre um jogo pelo atalho da área de trabalho, sem a janela principal: só o ícone na bandeja durante o jogo."""
    raiz = tk.Tk()
    raiz.withdraw()
    aplicar_estilo(raiz)
    icone = str(ICO.garantir())
    try:
        raiz.iconbitmap(icone)
    except tk.TclError:
        pass
    perfis = D.Perfis()
    perfil = perfis.obter(pid)
    if not perfil:
        messagebox.showwarning(NOME, t("This game is no longer in {n}. Open the program and add it again.",
                                       "Este jogo não está mais no {n}. Abra o programa e adicione de novo.", n=NOME))
        raiz.destroy()
        return 1
    bandeja = B.Bandeja(f"{NOME} — {perfil['nome']}"[:120], t("Open {n}", "Abrir {n}", n=NOME), icone,
                        "JogoNaTelaCertaAtalho")
    if not bandeja.iniciar():
        bandeja = None

    def fim(_p):
        if bandeja:
            bandeja.remover()
        raiz.after(4000, raiz.destroy)   # dá tempo de ver o aviso "Suas telas voltaram"

    partida = Partida(raiz, perfil, perfis, D.Config(), bandeja, icone, fim)
    if bandeja:
        bandeja.itens = partida.itens_bandeja()

    def loop():
        if bandeja:
            while not bandeja.acoes.empty():
                acao = bandeja.acoes.get_nowait()
                if acao == "partida_restaurar" or acao == "sair":
                    partida.restaurar_agora()
                elif acao == "partida_parar":
                    partida.parar_de_esperar()
                elif acao == "abrir":
                    _abrir_programa()
        raiz.after(400, loop)

    if not partida.iniciar():
        if bandeja:
            bandeja.remover()
        raiz.destroy()
        return 1
    raiz.after(400, loop)
    raiz.mainloop()
    return 0


def _abrir_programa():
    import subprocess
    from . import RAIZ, argumentos, executavel
    subprocess.Popen([executavel(), *argumentos()], cwd=str(RAIZ), close_fds=True)


def main() -> int:
    SIS.nitidez_dpi()
    if "--jogar" in sys.argv:
        i = sys.argv.index("--jogar")
        return jogar_pelo_atalho(sys.argv[i + 1] if i + 1 < len(sys.argv) else "")
    if "--restaurar" in sys.argv:
        raiz = tk.Tk()
        raiz.withdraw()
        ok, msg = restaurar_pendente()
        (messagebox.showinfo if ok else messagebox.showwarning)(NOME, msg)
        raiz.destroy()
        return 0 if ok else 1
    if not SIS.instancia_unica():
        return 0
    app = App()
    if "--minimizado" in sys.argv:
        app.after(800, (lambda: app.withdraw()) if app.bandeja else app.iconify)
    app.mainloop()
    return 0
