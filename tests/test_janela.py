"""Opção "Mover a janela do jogo": cálculo de onde a janela vai parar (sem Windows) e a sessão chamando a opção."""
import unittest

import tests.apoio  # noqa: F401
from tela_certa.jogos.janela import Retangulo as R, cobre_a_tela, monitor_da_janela, novo_retangulo

ULTRAWIDE = R(0, 0, 3440, 1440)
ULTRAWIDE_UTIL = R(0, 0, 3440, 1392)           # sem a barra de tarefas
CIMA = R(481, -1080, 2560, 1080)              # o 34GL750 do teste real, acima e um pouco à direita
CIMA_UTIL = R(481, -1080, 2560, 1032)


class Calculo(unittest.TestCase):
    def test_sem_bordas_ocupa_a_tela_de_destino_inteira(self):
        jogo = R(0, 0, 3440, 1440)
        self.assertTrue(cobre_a_tela(jogo, ULTRAWIDE))
        self.assertEqual(novo_retangulo(jogo, ULTRAWIDE, CIMA, CIMA_UTIL), CIMA)

    def test_janela_comum_mantem_posicao_relativa(self):
        jogo = R(100, 50, 1280, 720)
        self.assertEqual(novo_retangulo(jogo, ULTRAWIDE, CIMA, CIMA_UTIL), R(581, -1030, 1280, 720))

    def test_janela_maior_que_o_destino_encolhe_e_nao_passa_da_borda(self):
        jogo = R(200, 100, 3000, 1300)
        n = novo_retangulo(jogo, ULTRAWIDE, CIMA, CIMA_UTIL)
        self.assertEqual((n.largura, n.altura), (2560, 1032))
        self.assertEqual((n.x, n.y), (481, -1080))

    def test_janela_perto_da_borda_direita_fica_dentro(self):
        jogo = R(3000, 200, 1000, 600)
        n = novo_retangulo(jogo, ULTRAWIDE, CIMA, CIMA_UTIL)
        self.assertLessEqual(n.direita, CIMA_UTIL.direita)
        self.assertGreaterEqual(n.x, CIMA_UTIL.x)

    def test_qual_monitor(self):
        telas = [ULTRAWIDE, CIMA, R(-1080, -1130, 1080, 2560)]
        self.assertIs(monitor_da_janela(R(600, -900, 800, 600), telas), CIMA)
        self.assertIs(monitor_da_janela(R(10, 10, 800, 600), telas), ULTRAWIDE)
        self.assertIsNone(monitor_da_janela(R(90000, 90000, 10, 10), telas))


if __name__ == "__main__":
    unittest.main()
