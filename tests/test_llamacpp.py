"""Motor llama.cpp (ADR 0015): só confere o comando montado; não inicia nada."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


class TesteLlamaCpp(unittest.TestCase):
    def comando(self, conf: str) -> str:
        with tempfile.TemporaryDirectory() as pasta:
            (Path(pasta) / "ia-local").mkdir()
            (Path(pasta) / "ia-local" / "ia-local.env").write_text(conf)
            return subprocess.run(
                ["bash", str(SCRIPTS / "strata.sh"), "comando"],
                env={**os.environ, "XDG_CONFIG_HOME": pasta},
                capture_output=True, text=True, check=True,
            ).stdout

    def test_so_localhost_e_com_chave(self):
        saida = self.comando("MOTOR=llamacpp\nSTRATA_PORT=8099\nLLAMA_MODELO=/m.gguf\n")
        self.assertIn("--host 127.0.0.1 --port 8099", saida)
        self.assertIn("--api-key-file", saida)
        self.assertIn("-m /m.gguf", saida)

    def test_gravar_conf_troca_a_linha_e_protege_o_valor(self):
        with tempfile.TemporaryDirectory() as pasta:
            conf = Path(pasta) / "ia-local" / "ia-local.env"
            conf.parent.mkdir()
            conf.write_text("STRATA_PORT=8099\nLLAMA_PASTA=/velha\n")
            script = (
                f'. "{SCRIPTS}/lib.sh"; gravar_conf LLAMA_PASTA "/a b/$(echo x)"; '
                '. "$CONF_FILE"; echo "$LLAMA_PASTA"'
            )
            saida = subprocess.run(
                ["bash", "-c", script], env={**os.environ, "XDG_CONFIG_HOME": pasta},
                capture_output=True, text=True, check=True,
            ).stdout
            self.assertEqual(saida.strip(), "/a b/x")
            self.assertEqual(conf.read_text().count("LLAMA_PASTA="), 1)
            self.assertIn("STRATA_PORT=8099", conf.read_text())
            self.assertEqual(conf.stat().st_mode & 0o777, 0o600)

    def test_pasta_relativa_e_recusada(self):
        with tempfile.TemporaryDirectory() as pasta:
            r = subprocess.run(
                ["bash", str(SCRIPTS / "modelo.sh"), "UD-IQ3_XXS", "relativa", "--sim"],
                env={**os.environ, "XDG_CONFIG_HOME": pasta}, capture_output=True, text=True,
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("caminho completo", r.stderr)


if __name__ == "__main__":
    unittest.main()
