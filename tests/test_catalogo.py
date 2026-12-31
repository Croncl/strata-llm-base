"""Catálogo de modelos: o do kit e o pessoal (ADR 0016)."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))

import catalogo as c

NADA = Path("/nao/existe")
ARQUIVO = {"caminho": "p/x.gguf", "bytes": 2**30, "sha256": "a" * 64}


class TestCatalogo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.seu = self.dir / "ia-local" / "modelos.json"

    def gravar(self, *modelos, versao=1):
        self.seu.parent.mkdir(exist_ok=True)
        self.seu.write_text(json.dumps({"versao": versao, "modelos": modelos}))

    def carregar(self):
        with contextlib.redirect_stderr(io.StringIO()) as aviso:
            return {m.id: m for m in c.carregar(self.seu)}, aviso.getvalue()

    def test_catalogo_do_kit_e_valido(self):
        modelos = c.carregar(NADA)
        self.assertEqual(len({m.id for m in modelos}), len(modelos))
        for m in modelos:
            self.assertGreater(m.nucleo_gib, 5, m.id)
            self.assertTrue(m.arquivos and m.fontes, m.id)

    def test_indicado_pela_memoria(self):
        modelos = c.carregar(NADA)
        esperado = {8: None, 16: "UD-IQ1_M", 31.2: "UD-IQ3_XXS", 64: "UD-Q4_K_XL"}
        for gib, ident in esperado.items():
            achado = c.indicado(gib, modelos)
            self.assertEqual(achado.id if achado else None, ident)

    def test_modelo_novo_so_com_json(self):
        self.gravar({"id": "novo", "fontes": ["https://exemplo.org/r"], "arquivos": [ARQUIVO]})
        modelos, _ = self.carregar()
        self.assertEqual(modelos["novo"].principal(Path("/p")), Path("/p/modelos/x.gguf"))
        self.assertAlmostEqual(modelos["novo"].memoria_gib, 1 + c.FOLGA_GIB)

    def test_pode_usar_a_familia_do_kit_e_substituir_um_id(self):
        self.gravar({"id": "UD-IQ3_XXS", "familia": "qwen4-35b-a3b", "titulo": "meu", "arquivos": [ARQUIVO]})
        modelos, _ = self.carregar()
        self.assertEqual(modelos["UD-IQ3_XXS"].titulo, "meu")
        self.assertIn("draft-mtp", modelos["UD-IQ3_XXS"].argumentos)

    def test_arquivo_pessoal_ruim_e_ignorado_com_aviso(self):
        ruins = (
            {"id": "../x", "local": "/a.gguf"},
            {"id": "sem-fonte", "arquivos": [ARQUIVO]},
            {"id": "http", "fontes": ["http://exemplo.org"], "arquivos": [ARQUIVO]},
            {"id": "sha", "fontes": ["https://exemplo.org"], "arquivos": [{**ARQUIVO, "sha256": "x"}]},
            {"id": "sobe", "fontes": ["https://exemplo.org"], "arquivos": [{**ARQUIVO, "caminho": "a/.."}]},
            {"id": "linha", "local": "/a.gguf", "argumentos": "a\nb"},
        )
        for ruim in ruins:
            self.gravar(ruim)
            modelos, aviso = self.carregar()
            self.assertNotIn(ruim["id"], modelos)
            self.assertIn("UD-IQ3_XXS", modelos)
            self.assertIn("ignorado", aviso)

    def test_adicionar_gguf_do_disco(self):
        gguf = self.dir / "Meu Modelo.gguf"
        gguf.write_bytes(b"GGUF" + b"\0" * 100)
        self.assertEqual(c.adicionar(str(gguf), seu=self.seu), "Meu-Modelo")
        c.adicionar(str(gguf), seu=self.seu)  # de novo: não duplica
        modelos, _ = self.carregar()
        self.assertEqual(modelos["Meu-Modelo"].principal(NADA), gguf)
        self.assertTrue(modelos["Meu-Modelo"].pronto(NADA))
        self.assertEqual(len(json.loads(self.seu.read_text())["modelos"]), 1)

    def test_adicionar_do_ollama(self):
        blob = self.dir / "sha256-abc"
        blob.write_bytes(b"GGUF....")
        with mock.patch.object(c, "_do_ollama", return_value=str(blob)):
            ident = c.adicionar("hf.co/unsloth/GLM-4.7-Flash-GGUF:Q4_K_M", seu=self.seu)
        self.assertEqual(ident, "unsloth-GLM-4.7-Flash-GGUF-Q4_K_M")

    def test_adicionar_recusa_o_que_nao_e_gguf(self):
        outro = self.dir / "a.gguf"
        outro.write_bytes(b"PK\3\4")
        with self.assertRaises(c.Erro):
            c.adicionar(str(outro), seu=self.seu)
        self.assertFalse(self.seu.exists())


if __name__ == "__main__":
    unittest.main()
