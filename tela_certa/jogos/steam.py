"""Jogos instalados na Steam — só leitura de libraryfolders.vdf e appmanifest_*.acf (nada é alterado).

O formato VDF (KeyValues da Valve) é simples: "chave" "valor" ou "chave" { ... }. O leitor abaixo é próprio,
pequeno e testado (bibliotecas em vários discos, caminhos com espaços e acentos)."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from ..dados import appid_valido

# Ferramentas que aparecem como "apps" mas não são jogos
IGNORAR_APPIDS = {"228980", "1070560", "1391110", "1628350", "1493710", "1826330", "2180100", "2348590"}
IGNORAR_NOMES = ("redistributable", "steam linux runtime", "proton ", "steamvr", "steamworks")


# ---------------------------------------------------------------- leitor VDF
def _tokens(texto: str):
    i, n = 0, len(texto)
    while i < n:
        c = texto[i]
        if c in " \t\r\n":
            i += 1
        elif c == "/" and texto.startswith("//", i):          # comentário até o fim da linha
            fim = texto.find("\n", i)
            i = n if fim < 0 else fim + 1
        elif c in "{}":
            yield c
            i += 1
        elif c == '"':
            i += 1
            partes = []
            while i < n and texto[i] != '"':
                if texto[i] == "\\" and i + 1 < n:
                    seg = texto[i + 1]
                    partes.append({"n": "\n", "t": "\t"}.get(seg, seg))
                    i += 2
                else:
                    partes.append(texto[i])
                    i += 1
            i += 1
            yield ("s", "".join(partes))
        elif c == "[":                                        # condicionais como [$WIN32]: ignorados
            fim = texto.find("]", i)
            i = n if fim < 0 else fim + 1
        else:                                                 # palavra sem aspas
            j = i
            while j < n and texto[j] not in ' \t\r\n{}"':
                j += 1
            yield ("s", texto[i:j])
            i = j


def ler_vdf(texto: str) -> dict:
    """Converte um texto VDF em dicionários aninhados. Chaves repetidas: fica a última. Texto quebrado → o que deu."""
    raiz: dict = {}
    pilha = [raiz]
    chave = None
    for tok in _tokens(texto.lstrip("\ufeff")):
        atual = pilha[-1]
        if tok == "{":
            novo: dict = {}
            if chave is not None:
                atual[chave] = novo
            pilha.append(novo)
            chave = None
        elif tok == "}":
            if len(pilha) > 1:
                pilha.pop()
            chave = None
        elif chave is None:
            chave = tok[1]
        else:
            atual[chave] = tok[1]
            chave = None
    return raiz


def _sem_maiusculas(d: dict) -> dict:
    """A Valve mistura "AppState"/"appstate": compara sem diferenciar maiúsculas."""
    return {str(k).lower(): (_sem_maiusculas(v) if isinstance(v, dict) else v) for k, v in d.items()}


# ---------------------------------------------------------------- bibliotecas e jogos
@dataclass(frozen=True)
class JogoSteam:
    appid: str
    nome: str
    pasta: str = ""


def pastas_de_biblioteca(raiz_steam: Path, texto_vdf: str | None = None) -> list[Path]:
    """Pastas "steamapps" de todas as bibliotecas (a principal primeiro, sem repetir)."""
    if texto_vdf is None:
        try:
            texto_vdf = (raiz_steam / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
        except OSError:
            texto_vdf = ""
    res = [raiz_steam / "steamapps"]
    dados = _sem_maiusculas(ler_vdf(texto_vdf)).get("libraryfolders", {})
    for chave in sorted((k for k in dados if k.isdigit()), key=int):
        item = dados[chave]
        caminho = item.get("path") if isinstance(item, dict) else item   # formato antigo: "1" "D:\\SteamLibrary"
        if isinstance(caminho, str) and caminho.strip():
            p = Path(caminho) / "steamapps"
            if not any(_igual(p, x) for x in res):
                res.append(p)
    return res


def _igual(a: Path, b: Path) -> bool:
    """Mesmo caminho no Windows (sem diferenciar maiúsculas nem \\ e /)."""
    return str(a).replace("\\", "/").rstrip("/").lower() == str(b).replace("\\", "/").rstrip("/").lower()


def ler_manifesto(texto: str) -> JogoSteam | None:
    estado = _sem_maiusculas(ler_vdf(texto)).get("appstate", {})
    appid, nome = str(estado.get("appid", "")), str(estado.get("name", "")).strip()
    if not appid_valido(appid) or not nome or appid in IGNORAR_APPIDS:
        return None
    if any(x in nome.lower() for x in IGNORAR_NOMES):
        return None
    return JogoSteam(appid, nome, str(estado.get("installdir", "")))


def jogos_nas_pastas(pastas: list[Path]) -> list[JogoSteam]:
    vistos: dict[str, JogoSteam] = {}
    for pasta in pastas:
        try:
            arquivos = sorted(pasta.glob("appmanifest_*.acf"))
        except OSError:
            continue
        for arq in arquivos:
            try:
                j = ler_manifesto(arq.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            if j and j.appid not in vistos:
                vistos[j.appid] = j
    return sorted(vistos.values(), key=lambda j: j.nome.lower())


def raiz_steam() -> Path | None:
    """Pasta da Steam: pelo registro do usuário (HKCU\\Software\\Valve\\Steam) ou o local padrão."""
    candidatos: list[Path] = []
    if sys.platform == "win32":
        import winreg
        for chave, valor in ((r"Software\Valve\Steam", "SteamPath"),):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
                    candidatos.append(Path(str(winreg.QueryValueEx(k, valor)[0])))
            except OSError:
                pass
        for var in ("ProgramFiles(x86)", "ProgramFiles"):
            if os.environ.get(var):
                candidatos.append(Path(os.environ[var]) / "Steam")
    return next((c for c in candidatos if (c / "steamapps").is_dir()), None)


def listar() -> list[JogoSteam]:
    raiz = raiz_steam()
    return jogos_nas_pastas(pastas_de_biblioteca(raiz)) if raiz else []


def endereco(appid: str) -> str:
    """steam://rungameid/<appid> — só depois de validar que o appid tem só dígitos."""
    if not appid_valido(appid):
        raise ValueError("appid inválido")
    return f"steam://rungameid/{appid}"
