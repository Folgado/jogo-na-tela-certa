"""Leitor de libraryfolders.vdf e appmanifest_*.acf (bibliotecas em vários discos, espaços e acentos)."""
import tempfile
import unittest
from pathlib import Path

import tests.apoio  # noqa: F401  (ajusta o sys.path)
from tela_certa.jogos import steam as S

LIBRARYFOLDERS = r'''
"libraryfolders"
{
	"0"
	{
		"path"		"C:\\Program Files (x86)\\Steam"
		"label"		""
		"apps"
		{
			"228980"		"370000000"
			"1245620"		"60000000000"
		}
	}
	"1"
	{
		"path"		"D:\\Jogos Ação\\SteamLibrary"   // comentário
		"apps" { "2050650" "1" }
	}
	"2"
	{
		"path"		"E:\\Steam Library"
	}
}
'''

ANTIGO = '''"LibraryFolders"
{
	"TimeNextStatsReport"		"1700000000"
	"ContentStatsID"		"-123"
	"1"		"D:\\\\SteamLibrary"
}'''

MANIFESTO = '''"AppState"
{
	"appid"		"1245620"
	"Universe"		"1"
	"name"		"ELDEN RING"
	"installdir"		"ELDEN RING"
	"UserConfig" { "language" "brazilian" }
}'''


class LeitorVdf(unittest.TestCase):
    def test_estrutura(self):
        d = S.ler_vdf(LIBRARYFOLDERS)
        self.assertEqual(d["libraryfolders"]["1"]["path"], "D:\\Jogos Ação\\SteamLibrary")
        self.assertEqual(d["libraryfolders"]["0"]["apps"]["228980"], "370000000")

    def test_texto_quebrado_nao_explode(self):
        self.assertIsInstance(S.ler_vdf('"a" { "b" "c" '), dict)
        self.assertIsInstance(S.ler_vdf('}}} "x"'), dict)
        self.assertEqual(S.ler_vdf(""), {})

    def test_bibliotecas_em_varios_discos(self):
        raiz = Path("C:/Program Files (x86)/Steam")
        pastas = S.pastas_de_biblioteca(raiz, LIBRARYFOLDERS)
        self.assertEqual([str(p).replace("\\", "/") for p in pastas],
                         ["C:/Program Files (x86)/Steam/steamapps", "D:/Jogos Ação/SteamLibrary/steamapps",
                          "E:/Steam Library/steamapps"])

    def test_formato_antigo(self):
        pastas = S.pastas_de_biblioteca(Path("C:/Steam"), ANTIGO)
        self.assertEqual(len(pastas), 2)
        self.assertTrue(str(pastas[1]).replace("\\", "/").startswith("D:/SteamLibrary"))

    def test_manifesto(self):
        j = S.ler_manifesto(MANIFESTO)
        self.assertEqual((j.appid, j.nome), ("1245620", "ELDEN RING"))

    def test_ignora_ferramentas_e_appid_invalido(self):
        self.assertIsNone(S.ler_manifesto('"AppState" { "appid" "228980" "name" "Steamworks Common Redistributables" }'))
        self.assertIsNone(S.ler_manifesto('"AppState" { "appid" "12a" "name" "X" }'))
        self.assertIsNone(S.ler_manifesto('"AppState" { "appid" "1" }'))

    def test_jogos_em_pastas_reais(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, "C", "steamapps"), Path(tmp, "D com espaço", "steamapps")
            a.mkdir(parents=True)
            b.mkdir(parents=True)
            (a / "appmanifest_1245620.acf").write_text(MANIFESTO, encoding="utf-8")
            (b / "appmanifest_2050650.acf").write_text('"AppState" { "appid" "2050650" "name" "Resident Evil 4" }',
                                                         encoding="utf-8")
            (b / "appmanifest_1245620.acf").write_text(MANIFESTO, encoding="utf-8")   # repetido: aparece uma vez
            jogos = S.jogos_nas_pastas([a, b, Path(tmp, "nao-existe")])
        self.assertEqual([j.nome for j in jogos], ["ELDEN RING", "Resident Evil 4"])

    def test_endereco_so_aceita_digitos(self):
        self.assertEqual(S.endereco("730"), "steam://rungameid/730")
        for ruim in ("730;calc", "", "12 3", "../1", "٣٤"):
            with self.assertRaises(ValueError):
                S.endereco(ruim)


if __name__ == "__main__":
    unittest.main()
