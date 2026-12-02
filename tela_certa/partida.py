"""Liga a Sessao (thread que mexe nas telas e espera o jogo) à interface: avisos, "Ficou bom?", "qual destes é o jogo?"
e o "Restaurar minhas telas agora". Usado pela janela principal e pelo atalho de cada jogo (--jogar)."""
from __future__ import annotations

import queue
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

from . import dados as D
from . import sistema as SIS
from .idioma import NOME, t
from .jogos import iniciar as I
from .jogos import processos as P
from .tema import COR, FONTE, JanelaAviso
from .telas import displayconfig as DC

TESTE_S = 15   # "Ficou bom? Voltando em 15 s…"


def restaurar_pendente() -> tuple[bool, str]:
    """Põe as telas como estavam antes da última mudança (arquivo layout_pendente.json). (deu_certo, mensagem)"""
    pend = D.ler_pendente()
    if not pend:
        return True, t("Your screens are already as they were.", "Suas telas já estão como estavam.")
    try:
        salvo = DC.Layout.de_dict(pend["layout"])
        r = DC.restaurar(salvo)
    except (OSError, ValueError) as ex:
        D.registrar("restaurar pendente", ex)
        return False, t("I couldn't read the saved screen layout.", "Não consegui ler o layout de telas guardado.")
    D.registrar(f"restaurar pendente: código {r}")
    if r == 0:
        D.limpar_pendente()
        return True, t("Your screens are back as they were.", "Suas telas voltaram como estavam.")
    return False, t("Windows didn't accept the saved layout (code {c}). Check the screens in Windows Settings › "
                    "System › Display.",
                    "O Windows não aceitou o layout guardado (código {c}). Confira as telas em Configurações do Windows › "
                    "Sistema › Tela.", c=r)


class Partida:
    """Uma partida com interface. ao_terminar(partida) é chamado no fim (sempre)."""

    def __init__(self, raiz: tk.Misc, perfil: dict, perfis: D.Perfis, cfg: D.Config, bandeja, icone: str,
                 ao_terminar, so_testar: bool = False, status=None):
        self.raiz, self.perfil, self.perfis, self.cfg = raiz, perfil, perfis, cfg
        self.bandeja, self.icone, self.ao_terminar = bandeja, icone, ao_terminar
        self.so_testar = so_testar
        self.status = status or (lambda msg: None)
        self.sessao: I.Sessao | None = None
        self.ativa = False
        self._aviso = None
        self._escolha = None

    # ------------------------------------------------ início
    def iniciar(self) -> bool:
        if D.ler_pendente():
            if not messagebox.askyesno(NOME, t(
                    "Your screens weren't restored last time. Restore them now before continuing?",
                    "Suas telas não foram restauradas da última vez. Restaurar agora antes de continuar?"), parent=self.raiz):
                return False
            ok, msg = restaurar_pendente()
            if not ok:
                messagebox.showwarning(NOME, msg, parent=self.raiz)
                return False
        if not SIS.reservar_partida():
            messagebox.showinfo(NOME, t("Another game is already using {n}. Close it (or click “Restore my screens now”) first.",
                                        "Outro jogo já está usando o {n}. Feche-o (ou clique em “Restaurar minhas telas "
                                        "agora”) antes.", n=NOME), parent=self.raiz)
            return False
        self.ativa = True
        self.sessao = I.Sessao(self.perfil, so_testar=self.so_testar,
                               pedir_confirmacao=not self.cfg.get("ja_testou_layout"))
        self.sessao.iniciar()
        self.status(t("Preparing the screens for {n}…", "Preparando as telas para {n}…", n=self.perfil["nome"]))
        self.raiz.after(300, self._ouvir)
        return True

    # ------------------------------------------------ comandos (botões e bandeja)
    def restaurar_agora(self):
        if self.sessao:
            self.sessao.restaurar_agora()

    def parar_de_esperar(self):
        if self.sessao:
            self.sessao.parar_de_esperar()

    def itens_bandeja(self) -> list:
        return [(t("↩ Restore my screens now", "↩ Restaurar minhas telas agora"), "partida_restaurar", False),
                (t("⏹ Stop waiting for the game", "⏹ Parar de esperar o jogo"), "partida_parar", False)]

    # ------------------------------------------------ eventos da sessão
    def _ouvir(self):
        s = self.sessao
        try:
            while True:
                tipo, det = s.eventos.get_nowait()
                getattr(self, f"_ev_{tipo}", lambda d: None)(det)
                if tipo == "fim":
                    return
        except queue.Empty:
            pass
        except Exception as ex:   # a interface nunca pode parar de ouvir a sessão
            D.registrar("partida", ex)
        self.raiz.after(300, self._ouvir)

    def _balao(self, titulo: str, texto: str):
        if self.bandeja:
            self.bandeja.aviso(titulo, texto)

    def _ev_aplicado(self, _):
        self.status(t("Screens ready.", "Telas prontas."))

    def _ev_sem_mudanca(self, _):
        self.status(t("Nothing to change: that screen is already the main one.",
                      "Nada para mudar: essa tela já é a principal."))
        messagebox.showinfo(NOME, t("That screen is already the main one, so there was nothing to change.",
                                    "Essa tela já é a principal, então não havia nada para mudar."), parent=self.raiz)

    def _ev_confirmar(self, _):
        def manter():
            self.cfg["ja_testou_layout"] = True
            self.cfg.salvar()
            self.sessao.confirmar(True)

        self._aviso = JanelaAviso(
            self.raiz, t("Does it look right?", "Ficou bom?"),
            t("“{t}” is now the main screen{o}. If something looks wrong, just wait: everything goes back by itself.",
              "“{t}” agora é a tela principal{o}. Se algo ficou estranho, é só esperar: tudo volta sozinho.",
              t=self.perfil.get("nome_tela") or t("the chosen screen", "a tela escolhida"),
              o=t(" and the others are off", " e as outras estão desligadas") if self.perfil.get("desligar_outras") else ""),
            datetime.now() + timedelta(seconds=TESTE_S),
            [(t("✅ Keep", "✅ Manter"), manter), (t("↩ Undo", "↩ Desfazer"), lambda: self.sessao.confirmar(False))],
            icone_janela=self.icone, ao_esgotar=lambda: self.sessao.confirmar(False),
            rotulo_fim=t("until it goes back", "para voltar como estava"))

    def _ev_aberto(self, _):
        self.status(t("Playing {n}. Your screens go back by themselves when the game closes.",
                      "Jogando {n}. Suas telas voltam sozinhas quando o jogo fechar.", n=self.perfil["nome"]))
        self._balao(t("▶ {n}", "▶ {n}", n=self.perfil["nome"]),
                    t("Opening on the right screen. Right-click this icon to restore your screens at any time.",
                      "Abrindo na tela certa. Clique com o botão direito neste ícone para restaurar as telas quando quiser."))

    def _ev_viu_jogo(self, nome):
        self.status(t("Game running ({p}). Waiting for it to close…", "Jogo aberto ({p}). Esperando ele fechar…", p=nome))

    def _ev_janela(self, resultado):
        if resultado == "movida":
            self.status(t("I moved the game window to the right screen.", "Levei a janela do jogo para a tela certa."))
        elif resultado in ("falhou", "sem_janela", "erro"):
            self._balao(t("I couldn't move the game window", "Não consegui mover a janela do jogo"),
                        t("Try Win+Shift+← or → with the game in front. Some games in full screen can't be moved.",
                          "Tente Win+Shift+← ou → com o jogo na frente. Alguns jogos em tela cheia não se deixam mover."))

    def _ev_nao_apareceu(self, _):
        self._balao(t("I didn't see the game open", "Não vi o jogo abrir"),
                    t("When you're done, right-click this icon › Restore my screens now.",
                      "Quando terminar, clique com o botão direito neste ícone › Restaurar minhas telas agora."))

    def _ev_sem_processo(self, antes):
        self._perguntar_processo(antes or set())

    def _ev_restaurado(self, ok):
        if self._aviso is not None and self._aviso.winfo_exists():
            self._aviso.destroy()
        if ok:
            self.status(t("Your screens are back as they were.", "Suas telas voltaram como estavam."))
            self._balao(NOME, t("Your screens are back as they were.", "Suas telas voltaram como estavam."))
        else:
            messagebox.showwarning(NOME, t(
                "I couldn't put the screens back by myself. Click “Restore my screens now” (in the program or near the "
                "clock). If it still doesn't work, check Windows Settings › System › Display.",
                "Não consegui devolver as telas sozinho. Clique em “Restaurar minhas telas agora” (no programa ou perto "
                "do relógio). Se ainda assim não der, confira em Configurações do Windows › Sistema › Tela."), parent=self.raiz)

    def _ev_erro(self, texto):
        messagebox.showwarning(NOME, t("Something went wrong: {e}\n\nIf your screens changed, use “Restore my screens now”.",
                                       "Algo deu errado: {e}\n\nSe as telas mudaram, use “Restaurar minhas telas agora”.",
                                       e=texto), parent=self.raiz)

    def _ev_fim(self, _):
        self.ativa = False
        if self._escolha is not None and self._escolha.winfo_exists():
            self._escolha.destroy()
        SIS.liberar_partida()
        self.ao_terminar(self)

    # ------------------------------------------------ "qual destes é o jogo?"
    def _perguntar_processo(self, antes: set):
        top = self._escolha = tk.Toplevel(self.raiz)
        top.title(NOME)
        top.configure(bg=COR["branco"], padx=22, pady=18)
        top.attributes("-topmost", True)
        top.resizable(False, False)
        try:
            top.iconbitmap(self.icone)
        except tk.TclError:
            pass
        tk.Label(top, text=t("Which of these is {n}?", "Qual destes é o {n}?", n=self.perfil["nome"]), font=(FONTE, 14, "bold"),
                 bg=COR["branco"], fg=COR["texto"]).pack(anchor="w")
        tk.Label(top, text=t("These programs opened together with the game. Pick the game itself and I'll know when it "
                             "closes (from now on, every time).",
                             "Estes programas abriram junto com o jogo. Escolha o próprio jogo e eu vou saber quando ele "
                             "fechar (daqui para frente, sempre)."),
                 font=(FONTE, 10), bg=COR["branco"], fg=COR["cinza"], wraplength=460, justify="left").pack(anchor="w", pady=(4, 8))
        lista = tk.Listbox(top, height=7, width=48, font=(FONTE, 11), activestyle="none")
        lista.pack(fill="x")

        def recarregar():
            lista.delete(0, "end")
            try:
                for n in P.novos(antes, P.nomes_abertos()):
                    lista.insert("end", n)
            except OSError as ex:
                D.registrar("listar processos", ex)
            if lista.size():
                lista.selection_set(0)

        def escolher():
            sel = lista.curselection()
            if not sel:
                return
            nome = lista.get(sel[0])
            self.sessao.definir_processo(nome)
            p = self.perfis.obter(self.perfil["id"])
            if p:
                p["processo"] = nome
                p["fim"] = "processo"
                self.perfis.atualizar(p)
                self.perfil.update(p)
            top.destroy()
            self.status(t("Got it: {p}. I'll restore the screens when it closes.",
                          "Entendi: {p}. Vou restaurar as telas quando ele fechar.", p=nome))

        def nenhum():
            top.destroy()
            self.status(t("OK. When you're done, use “Restore my screens now”.",
                          "Certo. Quando terminar, use “Restaurar minhas telas agora”."))

        linha = tk.Frame(top, bg=COR["branco"])
        linha.pack(fill="x", pady=(10, 0))
        ttk.Button(linha, text=t("✅ This is the game", "✅ Este é o jogo"), style="Grande.TButton", command=escolher).pack(side="left")
        ttk.Button(linha, text=t("⟳ Look again", "⟳ Procurar de novo"), command=recarregar).pack(side="left", padx=8)
        ttk.Button(linha, text=t("None of these", "Nenhum destes"), command=nenhum).pack(side="left")
        top.protocol("WM_DELETE_WINDOW", nenhum)
        recarregar()
