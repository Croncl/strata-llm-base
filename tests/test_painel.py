import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))

import painel


class TestPainel(unittest.TestCase):
    def test_servidor_parado(self):
        self.assertFalse(painel.no_ar("http://127.0.0.1:9", espera=0.5))

    def test_fim_do_log(self):
        with tempfile.TemporaryDirectory() as pasta:
            log = Path(pasta) / "painel.log"
            self.assertEqual(painel.fim_do_log(log), "")
            log.write_text("um\ndois\ntres\n")
            self.assertEqual(painel.fim_do_log(log, 2), "dois\ntres")

    def test_progresso_do_log(self):
        with tempfile.TemporaryDirectory() as pasta:
            log = Path(pasta) / "painel.log"
            log.write_text("Baixando x\nPROGRESSO 37.5% de 16.0 GiB, 12.0 MB/s, faltam 14 min\n")
            self.assertEqual(
                painel.progresso_do_log(log), (37.5, "37.5% de 16.0 GiB, 12.0 MB/s, faltam 14 min")
            )
            log.write_text("PROGRESSO 100.0% de 1.0 GiB, 1.0 MB/s, faltam 0 min\nConferindo x\n")
            self.assertIsNone(painel.progresso_do_log(log))

    def test_linha_da_tabela(self):
        o = painel.diagnostico.Opcao(
            "llamacpp", "UD-IQ3_XXS", 26.8, 18.5, "apertado", "boa", True, "Qwen4 35B, UD-IQ3_XXS"
        )
        nome = "Qwen4 35B, UD-IQ3_XXS  (recomendado)"
        self.assertEqual(painel.linha_da_tabela(o, False), (nome, "apertado", "boa", "18 GB", "27 GB"))
        self.assertEqual(painel.linha_da_tabela(o, True)[-1], "já está aqui")

    def test_cores_do_lxqt(self):
        with tempfile.TemporaryDirectory() as pasta:
            conf = Path(pasta) / "lxqt" / "lxqt.conf"
            conf.parent.mkdir()
            conf.write_text(
                "[Palette]\nwindow_color=#323232\nwindow_text_color=#f9f9f9\n"
                "highlight_color=#3d427e\nhighlighted_text_color=#ffffff\n"
            )
            self.assertEqual(painel.cores_do_sistema(Path(pasta))["destaque"], "#3d427e")

    def test_cores_do_kde(self):
        with tempfile.TemporaryDirectory() as pasta:
            (Path(pasta) / "kdeglobals").write_text(
                "[Colors:Window]\nBackgroundNormal=239,240,241\nForegroundNormal=35,38,41\n"
                "[Colors:Selection]\nBackgroundNormal=61,174,233\nForegroundNormal=255,255,255\n"
            )
            self.assertEqual(painel.cores_do_sistema(Path(pasta))["fundo"], "#eff0f1")

    def test_misturar(self):
        self.assertEqual(painel.misturar("#000000", "#ffffff", 0.5), "#808080")


if __name__ == "__main__":
    unittest.main()
