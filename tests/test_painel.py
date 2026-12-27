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


if __name__ == "__main__":
    unittest.main()
