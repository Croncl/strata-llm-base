import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "exemplos"))
from cliente import LLM, ErroLLM, citacao_existe

CHAVE = "segredo-de-teste"
ESTADO: dict = {"resposta": ("ok", "stop"), "pedido": {}}


class Falso(BaseHTTPRequestHandler):
    def _enviar(self, codigo, corpo):
        self.send_response(codigo)
        self.end_headers()
        self.wfile.write(json.dumps(corpo).encode())

    def _autorizado(self):
        if self.headers.get("Authorization") == f"Bearer {CHAVE}":
            return True
        self._enviar(401, {})
        return False

    def do_GET(self):
        if self._autorizado():
            self._enviar(200, {"data": [{"id": "qwen"}]})

    def do_POST(self):
        ESTADO["pedido"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self._autorizado():
            texto, motivo = ESTADO["resposta"]
            self._enviar(200, {"choices": [{"message": {"content": texto}, "finish_reason": motivo}]})

    def log_message(self, *args):
        pass


class Cliente(unittest.TestCase):
    def setUp(self):
        self.servidor = HTTPServer(("127.0.0.1", 0), Falso)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.chave = Path(tmp.name) / "chave"
        self.chave.write_text(CHAVE + "\n")
        self.llm = LLM(f"http://127.0.0.1:{self.servidor.server_port}/v1", str(self.chave), "qwen", espera=5)

    def test_pergunta_e_descobre_o_modelo(self):
        ESTADO["resposta"] = (" oi ", "stop")
        self.llm._modelo = None
        self.assertEqual(self.llm.perguntar("Diga oi"), "oi")
        pedido = ESTADO["pedido"]
        self.assertEqual((pedido["model"], pedido["reasoning_effort"]), ("qwen", "low"))

    def test_resposta_cortada_ou_vazia_e_erro(self):
        for resposta in (("", "length"), ("pela met", "length"), ("", "stop")):
            ESTADO["resposta"] = resposta
            with self.assertRaises(ErroLLM):
                self.llm.perguntar("x")

    def test_json(self):
        ESTADO["resposta"] = ('{"nome": "Ana"}', "stop")
        self.assertEqual(self.llm.json("x", {"type": "object"}), {"nome": "Ana"})
        ESTADO["resposta"] = ("não é json", "stop")
        with self.assertRaises(ErroLLM):
            self.llm.json("x", {"type": "object"})

    def test_chave_errada_e_servidor_parado(self):
        self.chave.write_text("outra")
        with self.assertRaisesRegex(ErroLLM, "recusou a chave"):
            self.llm.perguntar("x")
        with self.assertRaisesRegex(ErroLLM, "não está rodando"):
            LLM("http://127.0.0.1:9/v1", str(self.chave), "qwen", espera=2).perguntar("x")

    def test_citacao(self):
        self.assertTrue(citacao_existe("prazo de  30 DIAS", "O prazo de 30 dias\ncorridos"))
        self.assertFalse(citacao_existe("prazo de 60 dias", "O prazo de 30 dias"))
        self.assertFalse(citacao_existe(" ", "qualquer"))


if __name__ == "__main__":
    unittest.main()
