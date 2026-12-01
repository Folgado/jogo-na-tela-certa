"""Atualização do programa a partir do repositório no GitHub (via git), igual à Central de Dispositivos.

Só acontece quando a pessoa pede (ou liga "procurar atualizações"). O git é chamado pelo caminho completo,
encontrado com shutil.which e validado (nunca da pasta do programa nem da pasta atual)."""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import RAIZ, argumentos, executavel
from .idioma import t

PASTA = RAIZ
CREATE_NO_WINDOW = 0x08000000


@dataclass
class Situacao:
    disponivel: bool          # é uma cópia git com remoto configurado
    atras: int = 0            # commits novos no GitHub
    local_alterado: bool = False
    versao: str = "?"
    remota: str = ""
    erro: str = ""


def caminho_git() -> str | None:
    """Caminho completo e validado do git, ou None."""
    achado = shutil.which("git")
    if not achado:
        return None
    p = Path(achado).resolve()
    proibidas = {PASTA.resolve(), Path.cwd().resolve()}
    if not p.is_file() or p.stem.lower() != "git" or p.parent in proibidas or PASTA.resolve() in p.parents:
        return None
    return str(p)


def _git(*args: str, timeout: int = 30) -> subprocess.CompletedProcess:
    git = caminho_git()
    if not git:
        raise FileNotFoundError("git")
    return subprocess.run([git, "-C", str(PASTA), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)


def versao_local() -> str:
    try:
        r = _git("log", "-1", "--format=%h (%cd)", "--date=format:%d/%m/%Y")
        return r.stdout.strip() or "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


def verificar() -> Situacao:
    """Consulta o GitHub (git fetch) e diz se há versão nova. Não altera nada."""
    if not (PASTA / ".git").exists():
        return Situacao(False, erro=t("This folder is not a copy of the repository (no .git).",
                                      "Esta pasta não é uma cópia do repositório (falta .git)."))
    try:
        if _git("remote", "get-url", "origin").returncode != 0:
            return Situacao(False, erro=t("The repository has no 'origin' remote.", "O repositório não tem o remoto 'origin'."))
        f = _git("fetch", "--quiet", "origin", timeout=60)
        if f.returncode != 0:
            return Situacao(True, versao=versao_local(),
                            erro=t("Could not reach GitHub: ", "Não consegui consultar o GitHub: ") + f.stderr.strip()[-200:])
        atras = _git("rev-list", "--count", "HEAD..@{u}")
        n = int(atras.stdout.strip() or 0) if atras.returncode == 0 else 0
        sujo = bool(_git("status", "--porcelain", "--untracked-files=no").stdout.strip())
        remota = _git("log", "-1", "--format=%h (%cd)", "--date=format:%d/%m/%Y", "@{u}").stdout.strip()
        return Situacao(True, atras=n, local_alterado=sujo, versao=versao_local(), remota=remota)
    except FileNotFoundError:
        return Situacao(False, erro=t("git is not installed on this computer.", "O git não está instalado neste computador."))
    except (OSError, subprocess.SubprocessError, ValueError) as ex:
        return Situacao(True, versao=versao_local(), erro=str(ex))


def atualizar() -> tuple[bool, str]:
    """Baixa e aplica a versão nova (só avanço direto; nunca sobrescreve alterações locais)."""
    s = verificar()
    if not s.disponivel or s.erro:
        return False, s.erro or t("Update unavailable.", "Atualização indisponível.")
    if s.local_alterado:
        return False, t("The program files have local changes. To keep them, the update was cancelled. "
                        "Undo them (git checkout .) or commit them first.",
                        "Há alterações locais nos arquivos do programa. Para não perdê-las, a atualização foi "
                        "cancelada. Desfaça-as (git checkout .) ou faça commit antes.")
    if s.atras == 0:
        return True, t("You already have the latest version.", "Você já está na versão mais recente.")
    r = _git("pull", "--ff-only", "--quiet", timeout=120)
    if r.returncode != 0:
        return False, t("Update failed: ", "Falha ao atualizar: ") + (r.stderr or r.stdout).strip()[-300:]
    return True, t("Updated to {v} ({n} change(s)).", "Atualizado para {v} ({n} mudança(s)).", v=versao_local(), n=s.atras)


def reiniciar(args: list[str]) -> None:
    """Abre o programa de novo (versão atualizada) e encerra este processo."""
    subprocess.Popen([executavel(), *argumentos(*args)], cwd=str(PASTA), close_fds=True)
    os._exit(0)
