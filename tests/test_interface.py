"""Abre a janela de verdade (com telas e bandeja falsas), passa por todas as páginas e fecha.
Só roda onde há tkinter e tela (no Windows do GitHub Actions, por exemplo); nunca muda as telas do PC."""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

try:
    import tkinter
    tkinter.Tk().destroy()
    TEM_TELA = True
except Exception:   # sem tkinter ou sem tela
    TEM_TELA = False


@unittest.skipUnless(TEM_TELA, "precisa de tkinter e de uma tela")
class Interface(unittest.TestCase):
    def test_todas_as_paginas_e_formulario(self):
        codigo = textwrap.dedent(f"""
            import sys
            sys.path.insert(0, {str(RAIZ)!r})
            from tests.apoio import montar
            from tela_certa import app as A, dados as D, bandeja as B, sistema as SIS
            from tela_certa.telas import displayconfig as DC
            from tela_certa.paginas import jogos as J
            lay = montar([("Monitor", 0, 0, 1920, 1080, 144), ("TV", 1920, 0, 3840, 2160, 60)])
            DC.ler = lambda: lay
            DC.retangulos = lambda: {{}}
            B.Bandeja.iniciar = lambda self: False
            SIS.existe_atalho = lambda onde: False
            p = D.novo_perfil("ELDEN RING", "steam", "1245620", lay.telas()[1].chave, "TV")
            D.Perfis().adicionar(p)
            D.guardar_pendente(lay.para_dict(), "teste")
            A.App._oferecer_restauracao = lambda self: None
            app = A.App()
            for pagina in ("inicio", "telas", "jogos", "config", "apoio", "inicio"):
                app.ir(pagina)
                app.update()
            app.atualizar_paginas()
            app.identificar()
            f = J.FormJogo(app.paginas["jogos"], dict(p))
            app.update()
            f.destroy()
            novo = J.FormJogo(app.paginas["jogos"], None, tipo="arquivo", alvo=r"C:\\Jogos\\x.exe", nome="X")
            app.update()
            from tkinter import messagebox
            avisos = []
            messagebox.showwarning = lambda *a, **k: avisos.append(a)
            novo.var_principal.set(False)
            novo.var_desligar.set(False)
            novo._salvar()                                   # as duas opções desmarcadas: não salva
            assert avisos and len(D.Perfis().lista) == 1, (avisos, D.Perfis().lista)
            novo.destroy()
            messagebox.askyesno = lambda *a, **k: False
            app.jogar(dict(p, tornar_principal=False, desligar_outras=False))   # avisa e não começa partida
            assert app.partida is None
            J.EscolherSteam(app.paginas["jogos"], [], lambda j: None).destroy()
            app.destroy()
            print("ok")
        """)
        with tempfile.TemporaryDirectory() as tmp:
            amb = dict(os.environ, LOCALAPPDATA=tmp)
            r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=120, env=amb,
                               cwd=str(RAIZ))
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        self.assertIn("ok", r.stdout)

    def test_partida_com_ficou_bom_e_escolha_do_processo(self):
        """Partida inteira pela interface: "Ficou bom?" → Manter → jogo abre → "qual destes é o jogo?" → fecha → restaura."""
        codigo = textwrap.dedent(f"""
            import sys, time
            sys.path.insert(0, {str(RAIZ)!r})
            from tests.apoio import montar, chave, posicoes
            from tela_certa import app as A, dados as D, bandeja as B, sistema as SIS, partida as PT
            from tela_certa.jogos import iniciar as I, processos as P
            from tela_certa.telas import displayconfig as DC
            from tkinter import messagebox
            estado = {{"lay": montar([("Monitor", 0, 0, 1920, 1080, 144), ("TV", 1920, 0, 3840, 2160, 60)]),
                       "abertos": {{"explorer.exe"}}, "msgs": []}}
            original = estado["lay"]
            def aplicar(l):
                estado["lay"] = l
                return 0
            I.CHECAGEM_S = 0.05
            velho_init = I.Funcoes.__init__
            def init(self, **kw):
                velho_init(self, ler=lambda: estado["lay"], aplicar=aplicar, restaurar=aplicar,
                           abrir=lambda p: estado["abertos"].update({{"steam.exe", "eldenring.exe"}}),
                           abertos=lambda: set(estado["abertos"]))
            I.Funcoes.__init__ = init
            P.nomes_abertos = lambda: set(estado["abertos"])
            DC.ler = lambda: estado["lay"]
            B.Bandeja.iniciar = lambda self: False
            SIS.existe_atalho = lambda onde: False
            SIS.reservar_partida = lambda: True
            SIS.liberar_partida = lambda: None
            for nome in ("showinfo", "showwarning"):
                setattr(messagebox, nome, lambda *a, **k: estado["msgs"].append(a))
            app = A.App()
            p = D.novo_perfil("ELDEN RING", "steam", "1245620", chave(original, "TV"), "TV")
            app.perfis.adicionar(p)
            app.jogar(p)
            def esperar(cond, limite=10):
                fim = time.time() + limite
                while time.time() < fim:
                    app.update()
                    if cond():
                        return
                    time.sleep(0.02)
                raise SystemExit("tempo esgotado: " + repr(estado["msgs"]) + repr(sorted(estado["abertos"])) + repr(posicoes(estado["lay"])))
            esperar(lambda: app.partida and app.partida._aviso is not None)
            botao = [w for w in app.partida._aviso.winfo_children()[-1].winfo_children()][0]
            botao.invoke()                                   # ✅ Manter
            assert app.cfg["ja_testou_layout"]
            esperar(lambda: posicoes(estado["lay"])["TV"] == (0, 0) and "eldenring.exe" in estado["abertos"])
            esperar(lambda: app.partida and app.partida._escolha is not None, limite=25)
            app.partida._escolha.update()
            lista = [w for w in app.partida._escolha.winfo_children() if w.winfo_class() == "Listbox"][0]
            assert list(lista.get(0, "end")) == ["eldenring.exe"], lista.get(0, "end")
            app.partida._escolha.winfo_children()[-1].winfo_children()[0].invoke()   # ✅ Este é o jogo
            assert D.Perfis().obter(p["id"])["processo"] == "eldenring.exe"
            estado["abertos"] = {{"explorer.exe"}}                                     # o jogo fechou
            esperar(lambda: app.partida is None)
            assert DC.mesmo_layout(estado["lay"], original)
            assert D.ler_pendente() is None
            app.destroy()
            print("ok")
        """)
        with tempfile.TemporaryDirectory() as tmp:
            amb = dict(os.environ, LOCALAPPDATA=tmp)
            r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=120, env=amb,
                               cwd=str(RAIZ))
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])
        self.assertIn("ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
