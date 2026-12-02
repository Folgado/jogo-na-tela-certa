"""Configurações, perfis de jogos, layout pendente e registro — tudo local (só no PC de cada pessoa).

Nada aqui é enviado para lugar nenhum: são arquivos JSON legíveis em %LOCALAPPDATA%\\JogoNaTelaCerta.
Esta parte é lógica pura (testável em qualquer sistema)."""
from __future__ import annotations

import json
import os
import re
import traceback
import uuid
from datetime import datetime
from pathlib import Path

from . import DADOS

CONFIG = DADOS / "config.json"
PERFIS = DADOS / "perfis.json"
PENDENTE = DADOS / "layout_pendente.json"
LOG = DADOS / "log.txt"
LOG_MAX = 256 * 1024   # acima disso, o log atual vira log.txt.1 (rotação simples)

PADRAO = {
    "idioma": "en",
    "fechar_para_bandeja": True,       # o X esconde a janela; o programa segue na bandeja
    "verificar_atualizacoes": False,   # só consulta o GitHub se a pessoa ligar
    "ja_testou_layout": False,         # a primeira mudança de telas sempre vem com "Ficou bom? Voltando em 15 s"
}

TIPOS_ARQUIVO = (".exe", ".lnk", ".url")


def ler_json(arquivo: Path, padrao):
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def salvar_json(arquivo: Path, dados) -> None:
    """Grava de forma atômica (arquivo temporário + os.replace), para nunca deixar JSON pela metade."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    tmp = arquivo.with_name(arquivo.name + ".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, arquivo)


class Config(dict):
    def __init__(self, arquivo: Path = CONFIG):
        super().__init__(PADRAO)
        self.arquivo = arquivo
        lido = ler_json(arquivo, {})
        if isinstance(lido, dict):
            self.update(lido)

    def salvar(self) -> None:
        salvar_json(self.arquivo, dict(self))


def registrar(contexto: str, ex: BaseException | None = None, arquivo: Path = LOG) -> None:
    """Acrescenta uma linha ao log.txt (com rotação simples). Nunca levanta exceção.
    Só entram nomes de jogos/monitores e erros técnicos — nada pessoal."""
    try:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        if arquivo.exists() and arquivo.stat().st_size > LOG_MAX:
            os.replace(arquivo, arquivo.with_name(arquivo.name + ".1"))
        detalhe = "".join(traceback.format_exception(type(ex), ex, ex.__traceback__)) if ex else ""
        with open(arquivo, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {contexto}\n{detalhe}")
    except OSError:
        pass


# ---------------------------------------------------------------- validações
def appid_valido(appid) -> bool:
    """O appid da Steam só pode ter dígitos (vai dentro de steam://rungameid/<appid>)."""
    return isinstance(appid, str) and appid.isascii() and appid.isdigit() and 0 < len(appid) <= 12


def arquivo_valido(caminho) -> bool:
    """Caminho absoluto de um .exe, .lnk ou .url (escolhido pela pessoa no diálogo de arquivos)."""
    if not isinstance(caminho, str) or not caminho.strip() or "\x00" in caminho or len(caminho) > 1024:
        return False
    if not re.match(r"^(?:[A-Za-z]:[\\/]|\\\\[^\\/]+[\\/])", caminho):   # C:\... ou \\servidor\...
        return False
    return caminho.lower().endswith(TIPOS_ARQUIVO)


def processo_valido(nome) -> bool:
    """Só o nome do executável (ex.: eldenring.exe), sem pastas."""
    return (isinstance(nome, str) and nome.lower().endswith(".exe") and 4 < len(nome) <= 260
            and not any(c in nome for c in '\\/:*?"<>|\x00'))


def nome_de_arquivo(nome: str) -> str:
    """Nome seguro para o atalho na área de trabalho (sem caracteres proibidos no Windows)."""
    limpo = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", nome).strip().rstrip(".")
    return limpo[:80] or "Jogo"


# ---------------------------------------------------------------- perfis de jogos
def novo_perfil(nome: str, tipo: str, alvo: str, tela: str, nome_tela: str = "") -> dict:
    """tipo: 'steam' (alvo = appid) ou 'arquivo' (alvo = caminho do .exe/.lnk/.url).
    tela: identificador estável do monitor (caminho do dispositivo), nunca o número 1/2."""
    if tipo == "steam" and not appid_valido(alvo):
        raise ValueError("appid inválido")
    if tipo == "arquivo" and not arquivo_valido(alvo):
        raise ValueError("arquivo inválido")
    if tipo not in ("steam", "arquivo"):
        raise ValueError("tipo inválido")
    return {"id": uuid.uuid4().hex[:12], "nome": (nome.strip() or "Jogo")[:100], "tipo": tipo, "alvo": alvo,
            "tela": tela, "nome_tela": nome_tela, "tornar_principal": True, "desligar_outras": False, "mover_janela": False,
            "fim": "processo", "processo": "", "criado": datetime.now().isoformat(timespec="seconds")}


def perfil_valido(p) -> bool:
    if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not re.fullmatch(r"[0-9a-f]{12}", p["id"]):
        return False
    if p.get("tipo") == "steam":
        ok = appid_valido(p.get("alvo"))
    elif p.get("tipo") == "arquivo":
        ok = arquivo_valido(p.get("alvo"))
    else:
        return False
    return ok and isinstance(p.get("tela"), str) and isinstance(p.get("nome"), str) and \
        (not p.get("processo") or processo_valido(p["processo"]))


class Perfis:
    """Lista de jogos em perfis.json. Entradas inválidas (arquivo editado à mão) são ignoradas."""

    def __init__(self, arquivo: Path = PERFIS):
        self.arquivo = arquivo
        lidos = ler_json(arquivo, [])
        self.lista: list[dict] = [p for p in lidos if perfil_valido(p)] if isinstance(lidos, list) else []

    def salvar(self) -> None:
        salvar_json(self.arquivo, self.lista)

    def obter(self, pid: str | None) -> dict | None:
        return next((p for p in self.lista if p["id"] == pid), None)

    def adicionar(self, p: dict) -> None:
        if not perfil_valido(p):
            raise ValueError("perfil inválido")
        self.lista.append(p)
        self.salvar()

    def atualizar(self, p: dict) -> None:
        if not perfil_valido(p):
            raise ValueError("perfil inválido")
        self.lista = [p if x["id"] == p["id"] else x for x in self.lista]
        self.salvar()

    def remover(self, pid: str) -> None:
        self.lista = [x for x in self.lista if x["id"] != pid]
        self.salvar()


# ---------------------------------------------------------------- layout pendente (o "desfazer" que sobrevive a quedas)
def guardar_pendente(layout: dict, motivo: str, arquivo: Path = PENDENTE) -> None:
    """Guarda o layout ORIGINAL antes de qualquer mudança. Se já houver um pendente, ele é mantido:
    o original de verdade é o primeiro (não o layout já mudado de uma tentativa anterior)."""
    if ler_pendente(arquivo):
        return
    salvar_json(arquivo, {"motivo": motivo, "quando": datetime.now().isoformat(timespec="seconds"), "layout": layout})


def ler_pendente(arquivo: Path = PENDENTE) -> dict | None:
    d = ler_json(arquivo, None)
    if isinstance(d, dict) and isinstance(d.get("layout"), dict):
        return d
    return None


def limpar_pendente(arquivo: Path = PENDENTE) -> None:
    try:
        arquivo.unlink()
    except FileNotFoundError:
        pass
