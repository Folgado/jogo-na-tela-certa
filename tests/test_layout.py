"""Cálculo do novo layout, "só esta tela", serialização e remapeamento depois de reiniciar o PC."""
import json
import unittest

from tests.apoio import DC, chave, montar, posicoes


class TornarPrincipal(unittest.TestCase):
    def test_dois_monitores_lado_a_lado(self):
        lay = montar([("Monitor", 0, 0, 1920, 1080, 144), ("TV", 1920, 0, 3840, 2160, 60)])
        novo = DC.tornar_principal(lay, chave(lay, "TV"))
        self.assertEqual(posicoes(novo), {"TV": (0, 0), "Monitor": (-1920, 0)})
        self.assertEqual([t.nome for t in novo.telas() if t.principal], ["TV"])
        self.assertEqual(posicoes(lay), {"Monitor": (0, 0), "TV": (1920, 0)})   # o original não muda

    def test_tres_monitores_com_posicoes_negativas(self):
        lay = montar([("A", 0, 0, 2560, 1440, 165), ("B", -1920, 200, 1920, 1080, 60), ("C", 2560, -1080, 1920, 1080, 60)])
        novo = DC.tornar_principal(lay, chave(lay, "B"))
        self.assertEqual(posicoes(novo), {"B": (0, 0), "A": (1920, -200), "C": (4480, -1280)})

    def test_monitor_acima(self):
        lay = montar([("Baixo", 0, 0, 1920, 1080, 60), ("Cima", 0, -1080, 1920, 1080, 60)])
        novo = DC.tornar_principal(lay, chave(lay, "Cima"))
        self.assertEqual(posicoes(novo), {"Cima": (0, 0), "Baixo": (0, 1080)})

    def test_deslocar_puro(self):
        self.assertEqual(DC.deslocar([(0, 0), (1920, 0)], 1), [(-1920, 0), (0, 0)])

    def test_tela_inexistente(self):
        lay = montar([("A", 0, 0, 1920, 1080, 60)])
        with self.assertRaises(KeyError):
            DC.tornar_principal(lay, "nao-existe")


class SoEsta(unittest.TestCase):
    def test_desliga_as_outras_e_refaz_indices(self):
        lay = montar([("A", 0, 0, 1920, 1080, 60), ("B", 1920, 0, 1920, 1080, 60), ("C", 3840, 0, 1920, 1080, 60)])
        novo = DC.so_esta(lay, chave(lay, "C"))
        self.assertEqual(len(novo.paths), 1)
        self.assertEqual(len(novo.modes), 2)
        p = novo.paths[0]
        self.assertEqual((p.sourceInfo.modeInfoIdx, p.targetInfo.modeInfoIdx), (0, 1))
        self.assertEqual(posicoes(novo), {"C": (0, 0)})
        novo.validar()


class Serializacao(unittest.TestCase):
    def test_ida_e_volta_identica(self):
        lay = montar([("Monitor ção", 0, 0, 1920, 1080, 144), ("TV", -3840, 0, 3840, 2160, 60)])
        d = json.loads(json.dumps(lay.para_dict()))
        volta = DC.Layout.de_dict(d)
        self.assertEqual([bytes(p) for p in volta.paths], [bytes(p) for p in lay.paths])
        self.assertEqual([bytes(m) for m in volta.modes], [bytes(m) for m in lay.modes])
        self.assertTrue(DC.mesmo_layout(lay, volta))

    def test_arquivo_corrompido_e_recusado(self):
        d = montar([("A", 0, 0, 1920, 1080, 60)]).para_dict()
        for ruim in ({}, {"versao": 2}, dict(d, paths=["00"]), dict(d, modes=[]), dict(d, paths=[])):
            with self.assertRaises(ValueError):
                DC.Layout.de_dict(ruim)

    def test_hz_e_dados_da_tela(self):
        t = montar([("Monitor", 0, 0, 2560, 1440, 165)]).telas()[0]
        self.assertEqual((t.nome, t.largura, t.altura, t.hz, t.principal), ("Monitor", 2560, 1440, 165, True))


class Remapear(unittest.TestCase):
    def test_luid_novo_depois_de_reiniciar(self):
        salvo = montar([("A", 0, 0, 1920, 1080, 60), ("B", 1920, 0, 1920, 1080, 60)], luid=(0x1111, 0))
        atual = {i["caminho"]: (0x2222, 0) for i in salvo.info}
        novo = DC.remapear_adaptadores(salvo, atual)
        for p in novo.paths:
            self.assertEqual(p.sourceInfo.adapterId.chave(), (0x2222, 0))
            self.assertEqual(p.targetInfo.adapterId.chave(), (0x2222, 0))
        self.assertTrue(all(m.adapterId.chave() == (0x2222, 0) for m in novo.modes))
        self.assertEqual(salvo.paths[0].targetInfo.adapterId.chave(), (0x1111, 0))

    def test_sem_correspondencia_fica_igual(self):
        salvo = montar([("A", 0, 0, 1920, 1080, 60)], luid=(0x1111, 0))
        novo = DC.remapear_adaptadores(salvo, {})
        self.assertEqual(bytes(novo.paths[0]), bytes(salvo.paths[0]))


if __name__ == "__main__":
    unittest.main()
