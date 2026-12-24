"""Testa ferramentas/medir.py contra um servidor falso (sem GPU, sem rede externa)."""

import csv
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ferramentas"))
import medir  # precisa do sys.path acima

CHAVE = "segredo-de-teste"


class Falso(BaseHTTPRequestHandler):
    com_uso = True
    ultimo_corpo: ClassVar[dict] = {}

    def log_message(self, *args):
        pass

    def _autorizado(self) -> bool:
        if self.headers.get("Authorization") != f"Bearer {CHAVE}":
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"error":"sem chave"}')
            return False
        return True

    def do_GET(self):
        if not self._autorizado():
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"data": [{"id": "qwen-falso"}]}).encode())

    def do_POST(self):
        if not self._autorizado():
            return
        Falso.ultimo_corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        eventos = [
            {"choices": [{"delta": {"role": "assistant"}}]},
            {"choices": [{"delta": {"reasoning_content": "pensando"}}]},
            {"choices": [{"delta": {"content": "Olá"}}]},
            {"choices": [{"delta": {"content": ", mundo"}}]},
        ]
        if Falso.com_uso:
            eventos.append({"choices": [], "usage": {"prompt_tokens": 12, "completion_tokens": 7}})
        for e in eventos:
            self.wfile.write(f"data: {json.dumps(e)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


class TestMedir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Falso)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        Falso.com_uso = True

    def test_descobre_modelo(self):
        self.assertEqual(medir.descobrir_modelo(self.base, CHAVE), "qwen-falso")

    def test_mede_com_uso_exato(self):
        m = medir.medir(self.base, CHAVE, "qwen-falso", "oi", reasoning_effort="none")
        self.assertEqual(m.texto, "Olá, mundo")
        self.assertEqual(m.tokens_saida, 7)
        self.assertEqual(m.tokens_prompt, 12)
        self.assertTrue(m.tokens_exatos)
        self.assertLessEqual(m.ttft_s, m.total_s)
        self.assertEqual(Falso.ultimo_corpo["reasoning_effort"], "none")
        self.assertTrue(Falso.ultimo_corpo["stream"])

    def test_sem_uso_conta_pedacos(self):
        Falso.com_uso = False
        m = medir.medir(self.base, CHAVE, "qwen-falso", "oi")
        self.assertFalse(m.tokens_exatos)
        self.assertEqual(m.tokens_saida, 3)  # raciocínio + 2 pedaços de texto
        self.assertIsNone(m.tokens_prompt)
        self.assertNotIn("reasoning_effort", Falso.ultimo_corpo)

    def test_sem_chave_falha(self):
        self.assertEqual(medir.main(["--url", self.base, "--model", "x"]), 2)

    def test_main_grava_csv(self):
        with tempfile.TemporaryDirectory() as d:
            chave = Path(d, "chave")
            chave.write_text(CHAVE + "\n")
            saida = Path(d, "sub", "m.csv")
            args = ["--url", self.base, "--key-file", str(chave), "--runs", "2", "--csv", str(saida)]
            self.assertEqual(medir.main([*args, "--label", "T3"]), 0)
            with saida.open(encoding="utf-8") as f:
                linhas = list(csv.DictReader(f))
            self.assertEqual(len(linhas), 2)
            self.assertEqual(linhas[0]["rotulo"], "T3")
            self.assertNotIn("texto", linhas[0])

    def test_servidor_fora_do_ar(self):
        self.assertEqual(medir.main(["--url", "http://127.0.0.1:9/v1", "--model", "x"]), 2)


if __name__ == "__main__":
    unittest.main()
