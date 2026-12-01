"""Tamanhos das estruturas do Windows (iguais aos documentados em wingdi.h e tlhelp32.h)."""
import ctypes
import sys
import unittest

import tests.apoio  # noqa: F401
from tela_certa.jogos import processos as P
from tela_certa.telas import displayconfig as DC

WCHAR = ctypes.sizeof(ctypes.c_wchar)   # 2 no Windows, 4 no Linux


class Tamanhos(unittest.TestCase):
    def test_displayconfig(self):
        com_texto = {DC.DISPLAYCONFIG_SOURCE_DEVICE_NAME: 20 + 32 * WCHAR,
                     DC.DISPLAYCONFIG_TARGET_DEVICE_NAME: 36 + 192 * WCHAR}
        for tipo, esperado in DC.TAMANHOS.items():
            if tipo in com_texto:
                if WCHAR == 2:
                    self.assertEqual(ctypes.sizeof(tipo), esperado, tipo.__name__)
                self.assertEqual(ctypes.sizeof(tipo), com_texto[tipo], tipo.__name__)
            else:
                self.assertEqual(ctypes.sizeof(tipo), esperado, tipo.__name__)

    def test_alinhamento_do_modo(self):
        self.assertEqual(DC.DISPLAYCONFIG_MODE_INFO.u.offset, 16)
        self.assertEqual(DC.DISPLAYCONFIG_PATH_INFO.flags.offset, 68)
        self.assertEqual(DC.DISPLAYCONFIG_PATH_INFO.targetInfo.offset, 20)

    @unittest.skipUnless(sys.maxsize > 2 ** 32 and WCHAR == 2, "só no Windows 64 bits")
    def test_processentry_64bits(self):
        self.assertEqual(ctypes.sizeof(P.PROCESSENTRY32W), 568)

    @unittest.skipUnless(sys.platform == "win32", "só no Windows")
    def test_ler_as_telas_de_verdade(self):
        """Só lê (não muda nada): no Windows com tela, o layout atual tem pelo menos uma tela ativa."""
        try:
            lay = DC.ler()
        except OSError as ex:
            self.skipTest(f"sem tela (CI): {ex}")
        if not lay.paths:
            self.skipTest("sem tela")
        lay.validar()
        self.assertTrue(DC.Layout.de_dict(lay.para_dict()).paths)


if __name__ == "__main__":
    unittest.main()
