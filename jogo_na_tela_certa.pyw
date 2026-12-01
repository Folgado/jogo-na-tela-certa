"""Abre o Jogo na Tela Certa / Game on the Right Screen (sem janela de console).

Uso: pythonw jogo_na_tela_certa.pyw [--jogar <id do jogo>] [--restaurar] [--minimizado]"""
import os
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from tela_certa.app import main
    codigo = main()
except Exception:   # pythonw não tem console: deixa o erro num lugar que dá para achar
    pasta = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JogoNaTelaCerta"
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / "log.txt", "a", encoding="utf-8") as f:
        f.write(f"--- {sys.argv[1:]}\n{traceback.format_exc()}\n")
    raise
sys.exit(codigo)
