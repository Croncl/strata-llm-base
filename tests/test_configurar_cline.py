import json
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
from configurar_cline import PROVEDOR, Erro, configurar

URL = "http://127.0.0.1:8080/v1"


class ConfigurarCline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name) / "settings"

    def ler(self, nome):
        return json.loads((self.pasta / nome).read_text())

    def test_pasta_nova(self):
        self.assertTrue(configurar(self.pasta, URL, "segredo", "qwen", 32768))
        p = self.ler("providers.json")
        self.assertEqual(p["lastUsedProvider"], PROVEDOR)
        self.assertEqual(p["providers"][PROVEDOR]["settings"]["baseUrl"], URL)
        modelos = self.ler("models.json")["providers"][PROVEDOR]["models"]
        self.assertEqual(modelos["qwen"]["contextWindow"], 32768)
        self.assertEqual(stat.S_IMODE((self.pasta / "providers.json").stat().st_mode), 0o600)

    def test_preserva_outro_provedor_e_guarda_copia(self):
        self.pasta.mkdir()
        gemini = {"settings": {"apiKey": "g"}}
        antes = {"version": 1, "lastUsedProvider": "gemini", "modes": {}, "providers": {"gemini": gemini}}
        (self.pasta / "providers.json").write_text(json.dumps(antes))
        self.assertFalse(configurar(self.pasta, URL, "s", "qwen", 32768))
        p = self.ler("providers.json")
        self.assertEqual(p["lastUsedProvider"], "gemini")
        self.assertEqual(p["providers"]["gemini"], antes["providers"]["gemini"])
        copias = list(self.pasta.glob("providers.json.bak-*"))
        self.assertEqual(json.loads(copias[0].read_text()), antes)

    def test_nao_troca_outro_servidor_sem_pedir(self):
        configurar(self.pasta, "http://127.0.0.1:1234/v1", "s", "outro", 8192)
        with self.assertRaises(Erro):
            configurar(self.pasta, URL, "s", "qwen", 32768)
        self.assertEqual(self.ler("providers.json")["providers"][PROVEDOR]["settings"]["model"], "outro")
        self.assertTrue(configurar(self.pasta, URL, "s", "qwen", 32768, substituir=True))

    def test_json_invalido_nao_e_alterado(self):
        self.pasta.mkdir()
        (self.pasta / "providers.json").write_text("{quebrado")
        with self.assertRaises(Erro):
            configurar(self.pasta, URL, "s", "qwen", 32768)
        self.assertEqual((self.pasta / "providers.json").read_text(), "{quebrado")

    def test_nome_na_lista_do_cline(self):
        configurar(self.pasta, URL, "s", "qwen", 32768)
        self.assertEqual(self.ler("models.json")["providers"][PROVEDOR]["provider"]["name"], "IA local")

    def test_corrige_a_segunda_copia_da_chave(self):
        # A extensão guarda outra cópia em secrets.json, ao lado da pasta settings
        self.pasta.mkdir()
        segredos = self.pasta.parent / "secrets.json"
        segredos.write_text(json.dumps({"openAiApiKey": "errada", "geminiApiKey": "g"}))
        configurar(self.pasta, URL, "certa", "qwen", 32768)
        self.assertEqual(json.loads(segredos.read_text()), {"openAiApiKey": "certa", "geminiApiKey": "g"})
        self.assertEqual(stat.S_IMODE(segredos.stat().st_mode), 0o600)
        self.assertEqual(len(list(self.pasta.parent.glob("secrets.json.bak-*"))), 1)

    def test_nao_cria_nem_mexe_em_segredos_de_outros(self):
        configurar(self.pasta, URL, "s", "qwen", 32768)
        segredos = self.pasta.parent / "secrets.json"
        self.assertFalse(segredos.exists())
        segredos.write_text('{"geminiApiKey": "g"}')
        configurar(self.pasta, URL, "s", "qwen", 32768)
        self.assertEqual(segredos.read_text(), '{"geminiApiKey": "g"}')


if __name__ == "__main__":
    unittest.main()
