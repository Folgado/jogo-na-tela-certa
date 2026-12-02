"""Perfis de jogos, validações, layout pendente e a sessão de jogo (com telas e processos falsos)."""
import json
import queue
import tempfile
import time
import unittest
from pathlib import Path

from tests.apoio import DC, chave, montar, posicoes
from tela_certa import dados as D
from tela_certa.jogos import iniciar as I
from tela_certa.jogos import processos as P


class Validacoes(unittest.TestCase):
    def test_caminhos(self):
        for ok in (r"C:\Games\Jogo.exe", r"D:\Atalhos\Elden Ring.lnk", r"C:\Users\Zé\Desktop\Jogo.url",
                   r"\\servidor\jogos\x.exe"):
            self.assertTrue(D.arquivo_valido(ok), ok)
        for ruim in ("jogo.exe", r"C:\x.bat", r"C:\x.ps1", "", "C:\\a\x00.exe", "https://x/y.exe", None, 5):
            self.assertFalse(D.arquivo_valido(ruim), ruim)

    def test_processo(self):
        self.assertTrue(D.processo_valido("eldenring.exe"))
        for ruim in ("C:\\x\\a.exe", "a.bat", ".exe", "a|b.exe", ""):
            self.assertFalse(D.processo_valido(ruim), ruim)

    def test_nome_de_atalho(self):
        self.assertEqual(D.nome_de_arquivo('Jogo: "Edição" <GOTY>?'), "Jogo Edição GOTY")
        self.assertEqual(D.nome_de_arquivo("..."), "Jogo")


class PerfisEmArquivo(unittest.TestCase):
    def test_salvar_ler_e_ignorar_invalidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp, "perfis.json")
            ps = D.Perfis(arq)
            p = D.novo_perfil("ELDEN RING", "steam", "1245620", "tela-tv", "TV")
            ps.adicionar(p)
            ps.adicionar(D.novo_perfil("Fortnite", "arquivo", r"C:\Atalhos\Fortnite.url", "tela-a"))
            dados = json.loads(arq.read_text(encoding="utf-8"))
            dados.append({"id": "x", "tipo": "steam", "alvo": "1; calc"})   # editado à mão: ignorado
            dados.append(dict(p, id="abcdefabcdef", alvo="1 && calc"))
            arq.write_text(json.dumps(dados), encoding="utf-8")
            lidos = D.Perfis(arq)
            self.assertEqual([x["nome"] for x in lidos.lista], ["ELDEN RING", "Fortnite"])
            p2 = lidos.obter(p["id"])
            p2["processo"] = "eldenring.exe"
            lidos.atualizar(p2)
            lidos.remover(lidos.lista[1]["id"])
            self.assertEqual(D.Perfis(arq).lista[0]["processo"], "eldenring.exe")
            self.assertEqual(len(D.Perfis(arq).lista), 1)

    def test_perfil_invalido_nao_entra(self):
        with self.assertRaises(ValueError):
            D.novo_perfil("x", "steam", "abc", "t")
        with self.assertRaises(ValueError):
            D.novo_perfil("x", "arquivo", r"C:\x.bat", "t")


class Pendente(unittest.TestCase):
    def test_guarda_o_primeiro_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp, "layout_pendente.json")
            self.assertIsNone(D.ler_pendente(arq))
            D.guardar_pendente({"a": 1}, "jogo 1", arq)
            D.guardar_pendente({"a": 2}, "jogo 2", arq)
            self.assertEqual(D.ler_pendente(arq)["layout"], {"a": 1})
            D.limpar_pendente(arq)
            D.limpar_pendente(arq)
            self.assertIsNone(D.ler_pendente(arq))


class ProcessosNovos(unittest.TestCase):
    def test_sugestoes_sem_lancadores(self):
        antes = {"explorer.exe", "steam.exe"}
        depois = antes | {"eldenring.exe", "steamwebhelper.exe", "easyanticheat.exe", "start_protected_game.exe"}
        self.assertEqual(P.novos(antes, depois), ["eldenring.exe", "start_protected_game.exe"])


# ---------------------------------------------------------------- sessão com o mundo falso
class Mundo:
    def __init__(self, layout):
        self.layout = layout
        self.aplicados = []
        self.restauros = []
        self.abertos_agora = set()
        self.pendente = None
        self.abriu = []
        self.movidas = []

    def funcoes(self):
        def aplicar(lay):
            self.aplicados.append(lay)
            self.layout = lay
            return 0

        def restaurar(lay):
            self.restauros.append(lay)
            self.layout = lay
            return 0

        return I.Funcoes(ler=lambda: self.layout, aplicar=aplicar, restaurar=restaurar,
                         principal_alternativo=lambda lay, c: 1, abrir=lambda p: self.abriu.append(p["nome"]),
                         abertos=lambda: set(self.abertos_agora),
                         pendente_guardar=lambda d, m: setattr(self, "pendente", d),
                         pendente_limpar=lambda: setattr(self, "pendente", None),
                         mover_janela=lambda proc, tela, parar: (self.movidas.append((proc, tela)), "movida")[1])


def esperar_evento(fila: queue.Queue, tipo: str, limite=8.0):
    fim = time.monotonic() + limite
    vistos = []
    while time.monotonic() < fim:
        try:
            ev = fila.get(timeout=0.1)
        except queue.Empty:
            continue
        vistos.append(ev[0])
        if ev[0] == tipo:
            return ev
    raise AssertionError(f"evento {tipo} não chegou; vistos: {vistos}")


class SessaoDeJogo(unittest.TestCase):
    def setUp(self):
        self._checagem = I.CHECAGEM_S
        I.CHECAGEM_S = 0.05
        self._log = D.LOG
        self.tmp = tempfile.TemporaryDirectory()
        D.LOG = Path(self.tmp.name, "log.txt")

    def tearDown(self):
        I.CHECAGEM_S = self._checagem
        D.LOG = self._log
        self.tmp.cleanup()

    def novo(self, **extra):
        lay = montar([("Monitor", 0, 0, 1920, 1080, 144), ("TV", 1920, 0, 3840, 2160, 60)])
        mundo = Mundo(lay)
        p = D.novo_perfil("Jogo", "steam", "730", chave(lay, "TV"))
        p.update(processo="cs2.exe", **extra)
        return mundo, p, lay

    def test_fluxo_completo(self):
        mundo, p, original = self.novo()
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "aberto")
        self.assertEqual(posicoes(mundo.layout)["TV"], (0, 0))
        self.assertIsNotNone(mundo.pendente)
        mundo.abertos_agora = {"cs2.exe"}
        esperar_evento(s.eventos, "viu_jogo")
        mundo.abertos_agora = set()
        ev = esperar_evento(s.eventos, "restaurado")
        self.assertTrue(ev[1])
        self.assertTrue(DC.mesmo_layout(mundo.layout, original))
        self.assertIsNone(mundo.pendente)
        self.assertEqual(mundo.abriu, ["Jogo"])

    def test_desligar_outras(self):
        mundo, p, original = self.novo(desligar_outras=True)
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "aberto")
        self.assertEqual([t.nome for t in mundo.layout.telas()], ["TV"])
        s.restaurar_agora()
        esperar_evento(s.eventos, "restaurado")
        self.assertEqual(len(mundo.layout.telas()), 2)

    def test_teste_sem_resposta_desfaz(self):
        mundo, p, original = self.novo()
        s = I.Sessao(p, so_testar=True, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "confirmar")
        s.confirmar(False)   # o aviso de 15 s acabou sem clique
        esperar_evento(s.eventos, "restaurado")
        self.assertTrue(DC.mesmo_layout(mundo.layout, original))
        self.assertEqual(mundo.abriu, [])

    def test_teste_manter_continua_mudado(self):
        mundo, p, original = self.novo()
        s = I.Sessao(p, so_testar=True, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "confirmar")
        s.confirmar(True)
        esperar_evento(s.eventos, "fim")
        self.assertEqual(posicoes(mundo.layout)["TV"], (0, 0))
        self.assertIsNotNone(mundo.pendente)   # "Restaurar minhas telas agora" ainda desfaz
        self.assertEqual(mundo.abriu, [])

    def test_ja_principal_nao_muda_nada(self):
        mundo, p, original = self.novo()
        p["tela"] = chave(original, "Monitor")
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "aberto")
        self.assertEqual(mundo.aplicados, [])
        s.restaurar_agora()
        esperar_evento(s.eventos, "fim")
        self.assertEqual(mundo.restauros, [])

    def test_falha_ao_aplicar_nao_abre_o_jogo(self):
        mundo, p, original = self.novo()
        f = mundo.funcoes()
        f.aplicar = lambda lay: 87
        s = I.Sessao(p, f=f)
        s.iniciar()
        esperar_evento(s.eventos, "erro")
        esperar_evento(s.eventos, "fim")
        self.assertEqual(mundo.abriu, [])
        self.assertIsNone(mundo.pendente)

    def test_erro_ao_abrir_jogo_restaura(self):
        mundo, p, original = self.novo()
        f = mundo.funcoes()

        def falha(_):
            raise FileNotFoundError("sumiu")
        f.abrir = falha
        s = I.Sessao(p, f=f)
        s.iniciar()
        esperar_evento(s.eventos, "restaurado")
        self.assertTrue(DC.mesmo_layout(mundo.layout, original))

    def test_parar_de_esperar_nao_restaura(self):
        mundo, p, original = self.novo()
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "aberto")
        s.parar_de_esperar()
        esperar_evento(s.eventos, "fim")
        self.assertEqual(mundo.restauros, [])
        self.assertIsNotNone(mundo.pendente)

    def test_jogo_reiniciando_rapido_nao_restaura(self):
        mundo, p, original = self.novo()
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        mundo.abertos_agora = {"cs2.exe"}
        esperar_evento(s.eventos, "viu_jogo")
        mundo.abertos_agora = set()
        time.sleep(0.06)            # some só uma checagem
        mundo.abertos_agora = {"cs2.exe"}
        time.sleep(0.3)
        self.assertEqual(mundo.restauros, [])
        mundo.abertos_agora = set()
        esperar_evento(s.eventos, "restaurado")

    def test_mover_janela_uma_vez_quando_o_jogo_aparece(self):
        mundo, p, original = self.novo(mover_janela=True)
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        mundo.abertos_agora = {"cs2.exe"}
        ev = esperar_evento(s.eventos, "janela")
        self.assertEqual(ev[1], "movida")
        time.sleep(0.2)
        self.assertEqual(mundo.movidas, [("cs2.exe", p["tela"])])
        mundo.abertos_agora = set()
        esperar_evento(s.eventos, "restaurado")

    def test_sem_a_opcao_nao_mexe_na_janela(self):
        mundo, p, original = self.novo()
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        mundo.abertos_agora = {"cs2.exe"}
        esperar_evento(s.eventos, "viu_jogo")
        mundo.abertos_agora = set()
        esperar_evento(s.eventos, "restaurado")
        self.assertEqual(mundo.movidas, [])

    def test_so_mover_sem_mudar_telas(self):
        mundo, p, original = self.novo(mover_janela=True, tornar_principal=False)
        s = I.Sessao(p, f=mundo.funcoes())
        s.iniciar()
        esperar_evento(s.eventos, "aberto")
        self.assertEqual(mundo.aplicados, [])
        mundo.abertos_agora = {"cs2.exe"}
        esperar_evento(s.eventos, "janela")
        mundo.abertos_agora = set()
        esperar_evento(s.eventos, "fim")
        self.assertEqual(mundo.restauros, [])


if __name__ == "__main__":
    unittest.main()
