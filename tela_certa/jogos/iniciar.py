"""Jogar: guarda as telas → aplica o layout do perfil → abre o jogo → espera ele fechar → devolve as telas.

A `Sessao` roda numa thread e não conhece a interface: recebe funções (ler/aplicar/restaurar telas, abrir o jogo,
listar processos) e avisa o que acontece pela fila `eventos`. Assim a lógica inteira é testada sem Windows."""
from __future__ import annotations

import ctypes
import os
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from .. import dados as D
from ..telas import displayconfig as DC
from ..win import HWND, fn
from . import janela as J
from . import processos as P
from . import steam

ESPERA_APARECER_S = 180   # até 3 min para o jogo aparecer na lista de processos
CHECAGEM_S = 3.0          # de quanto em quanto tempo confere se o jogo continua aberto
SUMIU_VEZES = 2           # precisa sumir 2 vezes seguidas (evita restaurar quando o jogo reinicia sozinho)
SW_SHOWNORMAL = 1


# ---------------------------------------------------------------- abrir o jogo (ShellExecuteW, sem shell de comandos)
def alvo_do_perfil(p: dict) -> str:
    if p["tipo"] == "steam":
        return steam.endereco(p["alvo"])
    if not D.arquivo_valido(p["alvo"]):
        raise ValueError("arquivo inválido")
    return p["alvo"]


def abrir(p: dict) -> None:
    """Abre o jogo como um clique duplo: verbo fixo "open", caminho como argumento separado.
    Nunca monta linha de comando nem passa por um interpretador de comandos."""
    alvo = alvo_do_perfil(p)
    if p["tipo"] == "arquivo" and not os.path.isfile(alvo):
        raise FileNotFoundError(alvo)
    pasta = os.path.dirname(alvo) if p["tipo"] == "arquivo" else None
    r = fn("shell32", "ShellExecuteW", ctypes.c_void_p, HWND, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_wchar_p,
           ctypes.c_wchar_p, ctypes.c_int)(None, "open", alvo, None, pasta, SW_SHOWNORMAL)
    if (r or 0) <= 32:   # ShellExecute devolve > 32 quando deu certo
        raise OSError(int(r or 0), "ShellExecuteW")


# ---------------------------------------------------------------- planejamento puro
def layout_do_perfil(original: DC.Layout, p: dict) -> DC.Layout | None:
    """O layout a aplicar para este perfil (None = não precisa mudar nada)."""
    if original.indice_da_tela(p["tela"]) is None:
        raise KeyError(p["tela"])
    if p.get("desligar_outras") and len(original.telas()) > 1:
        return DC.so_esta(original, p["tela"])
    if p.get("tornar_principal", True):
        tela = next(t for t in original.telas() if t.chave == p["tela"])
        return None if tela.principal else DC.tornar_principal(original, p["tela"])
    return None


@dataclass
class Funcoes:
    """O que a sessão usa do mundo real (trocado por falsos nos testes)."""
    ler: Callable[[], DC.Layout] = DC.ler
    aplicar: Callable[[DC.Layout], int] = DC.aplicar
    restaurar: Callable[[DC.Layout], int] = DC.restaurar
    principal_alternativo: Callable[[DC.Layout, str], int] = DC.tornar_principal_alternativo
    abrir: Callable[[dict], None] = abrir
    abertos: Callable[[], set] = P.nomes_abertos
    agora: Callable[[], float] = time.monotonic
    pendente_guardar: Callable[[dict, str], None] = D.guardar_pendente
    pendente_limpar: Callable[[], None] = D.limpar_pendente
    mover_janela: Callable[[str, str, threading.Event], str] = J.levar_para_tela


@dataclass
class Sessao:
    """Uma partida. Eventos na fila (tipo, detalhe):
    ("aplicado", None) · ("sem_mudanca", None) · ("confirmar", None) → a interface chama confirmar(True/False) ·
    ("aberto", None) jogo aberto · ("viu_jogo", nome) · ("sem_processo", antes) → pode sugerir processos ·
    ("nao_apareceu", None) passou a espera: agora só com "Restaurar" · ("restaurado", ok) · ("erro", texto) · ("fim", None)"""
    perfil: dict
    so_testar: bool = False          # Testar: só aplica as telas (com 15 s para desfazer), sem abrir o jogo
    pedir_confirmacao: bool = False  # mostra "Ficou bom? Voltando em 15 s…" antes de abrir o jogo
    f: Funcoes = field(default_factory=Funcoes)
    eventos: queue.Queue = field(default_factory=queue.Queue)

    def __post_init__(self):
        self.original: DC.Layout | None = None
        self.mudou = False
        self._parar = threading.Event()        # "Restaurar agora"
        self._desistir = threading.Event()     # "Parar de esperar o jogo" (não restaura)
        self._resposta = threading.Event()
        self._confirmado = False
        self.processo = self.perfil.get("processo") or ""
        self.visto = False               # o jogo já apareceu na lista de processos
        self._movendo = False            # já começou a levar a janela do jogo para a tela certa
        self._parar_mover = threading.Event()
        self.antes: set[str] = set()

    # ------------------------------------------------ comandos vindos da interface/bandeja
    def restaurar_agora(self):
        self._parar.set()

    def parar_de_esperar(self):
        self._desistir.set()

    def confirmar(self, manter: bool):
        self._confirmado = bool(manter)
        self._resposta.set()

    def definir_processo(self, nome: str):
        """A pessoa escolheu o jogo na lista de programas abertos: ele já está aberto agora."""
        if D.processo_valido(nome):
            self.processo = nome.lower()
            self.visto = True

    # ------------------------------------------------ fluxo
    def iniciar(self) -> threading.Thread:
        th = threading.Thread(target=self.rodar, daemon=True, name="sessao")
        th.start()
        return th

    def _avisar(self, tipo: str, detalhe=None):
        self.eventos.put((tipo, detalhe))

    def rodar(self) -> None:
        try:
            self._rodar()
        except Exception as ex:   # nunca deixar as telas mudadas sem tentar voltar
            D.registrar("sessão", ex)
            self._avisar("erro", str(ex))
            if self.mudou:
                self._restaurar()
        finally:
            self._avisar("fim")

    def _rodar(self) -> None:
        self.original = self.f.ler()
        novo = layout_do_perfil(self.original, self.perfil)
        if novo is not None:
            self.f.pendente_guardar(self.original.para_dict(), self.perfil["nome"])
            r = self.f.aplicar(novo)
            if r != 0 and not self.perfil.get("desligar_outras"):
                r = self.f.principal_alternativo(self.original, self.perfil["tela"])
            if r != 0:
                self.f.pendente_limpar()
                self._avisar("erro", f"SetDisplayConfig {r}")
                return
            self.mudou = True
            D.registrar(f"telas aplicadas para {self.perfil['nome']}")
            self._avisar("aplicado")
            if self.so_testar or self.pedir_confirmacao:
                self._avisar("confirmar")
                if not self._esperar_resposta():
                    self._restaurar()
                    return
        else:
            D.registrar(f"telas sem mudança para {self.perfil['nome']} (a tela já é a principal ou as opções estão desligadas)")
            if self.so_testar:
                self._avisar("sem_mudanca")
        if self.so_testar:
            return   # "Manter": continua mudado; "Restaurar minhas telas agora" desfaz (o pendente ficou guardado)
        if self.processo:
            self.antes = set()
        else:
            try:
                self.antes = self.f.abertos()
            except OSError:
                self.antes = set()
        self.f.abrir(self.perfil)
        D.registrar(f"jogo aberto: {self.perfil['nome']}")
        self._avisar("aberto")
        self._esperar_fim()

    def _esperar_resposta(self) -> bool:
        """Espera Manter/Desfazer da interface. O próprio aviso chama confirmar(False) quando o tempo acaba."""
        while not self._resposta.wait(0.25):
            if self._parar.is_set():
                return False
        return self._confirmado

    def _dormir(self, s: float) -> bool:
        """Espera s segundos. True se pediram para restaurar ou parar."""
        fim = self.f.agora() + s
        while self.f.agora() < fim:
            if self._parar.is_set() or self._desistir.is_set():
                return True
            time.sleep(min(0.2, max(0.0, fim - self.f.agora())))
        return self._parar.is_set() or self._desistir.is_set()

    def _esperar_fim(self) -> None:
        if self.perfil.get("fim") == "processo":
            inicio = self.f.agora()
            avisou_sem = False
            sumiu = 0
            while True:
                if self._dormir(CHECAGEM_S):
                    break
                if not self.processo:
                    if not avisou_sem and self.f.agora() - inicio >= 15:
                        avisou_sem = True
                        self._avisar("sem_processo", self.antes)
                    continue
                try:
                    aberto = self.processo in self.f.abertos()
                except OSError:
                    continue
                if aberto:
                    if not self.visto:
                        self._avisar("viu_jogo", self.processo)
                    self.visto = True
                    sumiu = 0
                    self._comecar_a_mover()
                elif self.visto:
                    sumiu += 1
                    if sumiu >= SUMIU_VEZES:
                        break
                elif self.f.agora() - inicio > ESPERA_APARECER_S:
                    self._avisar("nao_apareceu")
                    while not self._dormir(1.0):
                        pass
                    break
        else:
            while not self._dormir(1.0):
                pass
        self._parar_mover.set()
        if self._desistir.is_set() and not self._parar.is_set():
            D.registrar("parou de esperar o jogo (telas não restauradas)")
            return
        if self.mudou:
            self._restaurar()

    def _comecar_a_mover(self) -> None:
        """Opção "Mover a janela do jogo para esta tela": uma vez por partida, numa thread própria."""
        if self._movendo or not self.perfil.get("mover_janela") or not self.processo:
            return
        self._movendo = True

        def tarefa():
            try:
                r = self.f.mover_janela(self.processo, self.perfil["tela"], self._parar_mover)
            except Exception as ex:   # mover a janela é extra: um erro aqui não pode atrapalhar a partida
                D.registrar("mover janela", ex)
                r = "erro"
            D.registrar(f"mover janela de {self.perfil['nome']}: {r}")
            self._avisar("janela", r)

        threading.Thread(target=tarefa, daemon=True, name="mover-janela").start()

    def _restaurar(self) -> None:
        if not self.original:
            return
        r = self.f.restaurar(self.original)
        ok = r == 0
        if ok:
            self.f.pendente_limpar()
            self.mudou = False
        D.registrar(f"restaurar telas: código {r}")
        self._avisar("restaurado", ok)
