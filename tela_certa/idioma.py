"""Idioma da interface. Inglês é o padrão; português (Brasil) vem embutido.

Todo texto mostrado às pessoas passa por t():
    t("Saved “{name}”.", "“{name}” guardado.", name=a["nome"])
O primeiro argumento é o inglês (também a chave para outros idiomas), o segundo é o português.

Outros idiomas: crie tela_certa/idiomas/<código>.json com {"_name": "Español", "<texto em inglês>": "<tradução>", ...}.
O que faltar cai no inglês. O idioma é lido uma vez ao abrir (trocar reinicia o programa)."""
from __future__ import annotations

import json
from pathlib import Path

from . import DADOS

PASTA_EXTRAS = Path(__file__).resolve().parent / "idiomas"
EMBUTIDOS = {"en": "English", "pt": "Português (Brasil)"}


def _ler(arquivo: Path) -> dict:
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def disponiveis() -> dict[str, str]:
    """{código: nome} — idiomas embutidos mais os JSON em tela_certa/idiomas/."""
    res = dict(EMBUTIDOS)
    for arq in sorted(PASTA_EXTRAS.glob("*.json")):
        res.setdefault(arq.stem, _ler(arq).get("_name", arq.stem))
    return res


ATUAL = str(_ler(DADOS / "config.json").get("idioma") or "en")
if ATUAL not in disponiveis():
    ATUAL = "en"
_EXTRA = _ler(PASTA_EXTRAS / f"{ATUAL}.json") if ATUAL not in EMBUTIDOS else {}


def t(en: str, pt: str | None = None, **kw) -> str:
    if ATUAL == "pt" and pt is not None:
        s = pt
    elif ATUAL == "en":
        s = en
    else:
        s = _EXTRA.get(en) or en
    return s.format(**kw) if kw else s


def em_portugues() -> bool:
    return ATUAL == "pt"


NOME = t("Game on the Right Screen", "Jogo na Tela Certa")   # nome mostrado (o id interno continua o mesmo)
NOMES_ATALHO = ("Game on the Right Screen", "Jogo na Tela Certa")   # nomes de atalho em todos os idiomas embutidos
